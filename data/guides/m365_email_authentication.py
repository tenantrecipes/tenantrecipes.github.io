"""Technical guide DRAFT: SPF, DKIM and DMARC for Microsoft 365 domains, from p=none to p=reject.
Record syntax, defaults, cmdlets, portal paths and Microsoft 365 behaviour were checked against the Microsoft Learn (Defender for Office 365) pages linked per step (14 December 2026); nothing was lab-tested.
Security content describes what is exposed and how to protect it; it never describes how to exploit anything.
Text in backticks renders as <code>. 'rec' = recipe ids, 'tools' = /tools/ ids, 'guides' = other guide slugs."""

SLUG = "m365-email-authentication-spf-dkim-dmarc"
TIER = "technical"
PUBLISHED = "2026-12-14"  # draft date; set real publish date on approval
VERIFIED = "2026-12-14"
TITLE = "SPF, DKIM and DMARC for Microsoft 365 domains: from p=none to p=reject"
SHORT = "SPF, DKIM and DMARC for Microsoft 365"
DESC = ("Authenticate every Microsoft 365 mail domain: inventory domains and senders, publish one SPF record with -all and fewer than 10 DNS lookups, "
        "turn on DKIM with the right CNAME format and rotate keys, add DMARC for the onmicrosoft.com domain, move custom domains from p=none to p=reject, "
        "lock down parked domains, and handle inbound DMARC with Honor DMARC record policy and trusted ARC sealers. Documentation verified against Microsoft Learn; not lab-tested.")
BADGE = "documentation verified against Microsoft Learn (Defender for Office 365 email authentication docs); not lab-tested"
SRC_LABEL = "Official sources"
TAGS = ("email", "dmarc", "dkim", "spf", "exchange-online", "defender-for-office")
RELATED = ("smtp-auth-basic-retirement", "secure-your-website", "external-attack-surface-osint")
HASHTAGS = ("DMARC", "ExchangeOnline", "EmailSecurity")
TIME_NOTE = ("Time estimates are our planning figures for a tenant with a handful of domains and a few third-party senders, not Microsoft numbers. "
             "Microsoft gives no fixed duration for each DMARC stage; most of the calendar time goes to reading aggregate reports and fixing third-party senders.")
CTA_FIRST = "Start with the domain inventory →"

NOTICE = {"title": "What is not verified",
          "text": ("Nothing on this page has been lab-tested by Tenant Recipes; record syntax, defaults and cmdlets were checked against the linked Microsoft Learn pages on 14 December 2026. "
                   "Learn describes the gradual DMARC rollout but gives no duration per stage; the durations here are our own. "
                   "Using 2048-bit DKIM keys is our recommendation (step 3.1): Learn documents both 1024 and 2048 and says 1024 is the default for New-DkimSigningConfig, but does not state a recommendation on that page. "
                   "Third-party senders publish their own SPF and DKIM instructions; check each vendor's documentation, which we have not reviewed here.")}

INTRO = [
    "SPF, DKIM and DMARC decide whether the rest of the internet believes mail that claims to come from your domain. Without them, anyone can send convincing mail as your CEO or your invoicing address, and your own legitimate mail is more likely to land in junk folders.",
    "Microsoft 365 handles part of this for you: the *.onmicrosoft.com domain already has SPF and DKIM. Every custom domain needs work, and so do the domains you own but never send from. Microsoft Learn's stated goal is p=reject for all custom domains and subdomains, reached gradually so legitimate mail is not rejected along the way.",
    "This guide covers outbound authentication for domains that send from Exchange Online, parked domains, and how Microsoft 365 treats inbound mail that fails DMARC. It does not cover on-premises Exchange relay design; for printers and apps that send through Microsoft 365, see the SMTP AUTH guide.",
]

NAMING = ("Scope: Microsoft 365 / Exchange Online organisations with cloud mailboxes and custom domains. Commands use Exchange Online PowerShell and the Windows DnsClient module. "
          "Tenant Recipes is not affiliated with Microsoft. Use your own domain names in place of the placeholders.")


def S(*keys):
    return [L[k] for k in keys]


MD = "https://learn.microsoft.com/en-us/defender-office-365/"
L = {
    "about": ("Email authentication in Microsoft 365 (SPF, DKIM, DMARC, ARC)", MD + "email-authentication-about"),
    "spf": ("Set up SPF to identify valid email sources for your custom cloud domains", MD + "email-authentication-spf-configure"),
    "dkim": ("Set up DKIM to sign mail from your cloud domain (CNAME format, rotation)", MD + "email-authentication-dkim-configure"),
    "dmarc": ("Set up DMARC to validate the From address domain for cloud senders", MD + "email-authentication-dmarc-configure"),
    "arc": ("Configure trusted ARC sealers", MD + "email-authentication-arc-configure"),
    "antiphish": ("Anti-phishing policies: spoof protection and sender DMARC policies", MD + "anti-phishing-policies-about"),
    "getdkim": ("Get-DkimSigningConfig", "https://learn.microsoft.com/en-us/powershell/module/exchangepowershell/get-dkimsigningconfig"),
    "rotdkim": ("Rotate-DkimSigningConfig", "https://learn.microsoft.com/en-us/powershell/module/exchangepowershell/rotate-dkimsigningconfig"),
    "accdom": ("Get-AcceptedDomain", "https://learn.microsoft.com/en-us/powershell/module/exchangepowershell/get-accepteddomain"),
    "resolve": ("Resolve-DnsName", "https://learn.microsoft.com/en-us/powershell/module/dnsclient/resolve-dnsname"),
}

PHASES = [
 {"id": "inventory", "title": "Inventory domains and every system that sends as them", "time": "1–3 days", "deep": False,
  "goal": "You have a list of every domain and subdomain you own, whether it sends mail, and which services send as it.",
  "steps": [
   {"t": "List domains, subdomains, parked domains and third-party senders",
    "check": "A table lists every accepted domain, every other registered domain, the MOERA (*.onmicrosoft.com) domain, and for each one: sends mail yes/no, the services that send as it, and the current SPF, DKIM and DMARC records",
    "do": ["Protects against: direct-domain spoofing of your brand and silent delivery failures when you tighten records later.",
           "Start with the accepted domains in Exchange Online, then add domains registered elsewhere (marketing, old brands, typo domains). Learn calls domains that are not used for email 'parked domains' and they get their own records in phases 2 to 4.",
           "Find third-party senders: marketing platforms, ticketing, HR and invoicing systems. Learn recommends sending bulk mail from a subdomain (for example marketing.contoso.com) so its reputation does not affect the main domain. Each sending subdomain needs its own SPF record.",
           "Read the current records before changing anything, and keep the output with the change record."],
    "pit": ["The onmicrosoft.com domain is easy to forget. Learn says it still needs a DMARC record, even though Microsoft manages its SPF and DKIM.",
            "Undefined subdomains are not covered by SPF, but they inherit DMARC from the parent domain unless overridden."],
    "code": [("Accepted domains and current records (read-only)", r"""# Exchange Online PowerShell
Connect-ExchangeOnline
Get-AcceptedDomain | Select-Object DomainName, DomainType, Default

# DNS (Windows DnsClient module); repeat per domain
$d = '<contoso.com>'
Resolve-DnsName -Name $d -Type TXT | Where-Object { $_.Strings -match '^v=spf1' } | Select-Object -ExpandProperty Strings
Resolve-DnsName -Name "_dmarc.$d" -Type TXT -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Strings
Resolve-DnsName -Name "selector1._domainkey.$d" -Type CNAME -ErrorAction SilentlyContinue | Select-Object Name, NameHost""")],
    "rec": [], "tools": ["mxtoolbox"], "src": S("spf", "dmarc", "accdom", "resolve"), "marker": "official"},
  ]},

 {"id": "spf", "title": "SPF: one record per domain, -all, fewer than 10 lookups", "time": "1 day plus DNS propagation", "deep": False,
  "goal": "Every sending domain and subdomain has exactly one SPF record that lists Microsoft 365 and every legitimate sender and ends in -all; parked domains say no one may send.",
  "steps": [
   {"t": "Publish or fix the SPF record for each sending domain",
    "check": "Each sending domain has one TXT record starting v=spf1, containing include:spf.protection.outlook.com and the other senders, ending in -all, needing fewer than 10 DNS lookups, with a TTL of at least 3600 seconds",
    "do": ["Most Microsoft 365 organisations need `include:spf.protection.outlook.com`. Add IP addresses or include: values for other legitimate sources, for example `v=spf1 ip4:<PublicIP> include:spf.protection.outlook.com -all`.",
           "Learn recommends -all (hard fail). It notes that DMARC treats -all and ~all both as SPF failures, but that the DMARC policy is effectively ignored for ~all failures when the message also has no DKIM signature. ?all is for testing only.",
           "Only one SPF record is allowed per domain or subdomain. Destination systems fail SPF if evaluating the record needs too many DNS lookups: fewer than 10 include: statements does not guarantee fewer than 10 lookups, because includes can be nested.",
           "Learn recommends a TTL of at least 3600 seconds (one hour). Government and 21Vianet clouds use different include values; use the one Learn lists for your cloud.",
           "Rollback: restore the previous TXT value you saved in phase 1."],
    "pit": ["Two SPF records on one domain is a permanent error. Merge them into one.",
            "Every vendor asking for 'just one more include' moves you closer to the lookup limit. Move bulk senders to their own subdomain instead."],
    "rec": [], "src": S("spf"), "marker": "official"},
   {"t": "Parked domains: v=spf1 -all",
    "check": "Every registered domain that never sends mail has the SPF record v=spf1 -all",
    "do": ["For a domain that should never send mail, Learn's record is `v=spf1 -all`. The DKIM and DMARC parts for parked domains follow in phases 3 and 4.",
           "Rollback: remove the record if the domain starts sending, and replace it with a real SPF record first."],
    "pit": ["A parked domain that later gets a marketing tool will fail SPF immediately. Make the parked list part of the change process for new senders."],
    "rec": [], "src": S("spf"), "marker": "official"},
  ]},

 {"id": "dkim", "title": "DKIM: CNAMEs, enable signing and rotate keys", "time": "1–2 days per domain", "deep": False,
  "goal": "Every custom sending domain signs outbound mail with its own DKIM key, the key size is a deliberate choice, and rotation is a routine.",
  "steps": [
   {"t": "Get the exact CNAME values and enable DKIM signing",
    "check": "For each custom domain, Get-DkimSigningConfig shows Enabled True and Status Valid, and the Defender portal shows Signing DKIM signatures for this domain",
    "do": ["Microsoft 365 generates two key pairs per domain; only one selector is active at a time. You publish two CNAME records, `selector1._domainkey` and `selector2._domainkey`, that point to Microsoft-hosted public keys.",
           "Do not build the CNAME targets by hand. Learn says the values in its examples are for illustration only. New custom domains added since May 2025 use a format ending in `dkim.mail.microsoft` with a dynamically assigned character; existing custom domains keep the older `<domain>._domainkey.<tenant>.onmicrosoft.com` format. Read the real values with Get-DkimSigningConfig or the Defender portal.",
           "Portal: Microsoft Defender portal > Email & collaboration > Policies & rules > Threat policies > Email authentication settings > DKIM, select the domain and copy the Publish CNAMEs values. Create the CNAMEs at your DNS host, wait for detection, then enable signing.",
           "PowerShell: if the domain has no DKIM configuration yet, create it with New-DkimSigningConfig (KeySize 1024 is the default, 2048 is the alternative), publish the CNAMEs, then run Set-DkimSigningConfig -Enabled $true.",
           "Rollback: Set-DkimSigningConfig -Identity <domain> -Enabled $false stops signing for that domain."],
    "pit": ["Choosing 2048-bit keys is our recommendation, not a statement on the Learn page. Because Microsoft 365 uses CNAME records that point to Microsoft-hosted keys, the key size does not change the records you publish.",
            "Parked domains should not get DKIM records. Learn explains that the lack of a public key prevents DKIM validation of forged mail."],
    "code": [("Read the required CNAME values, then enable signing (Exchange Online PowerShell)", r"""Get-DkimSigningConfig -Identity '<contoso.com>' |
  Format-List Name, Enabled, Status, Selector1CNAME, Selector2CNAME, Selector1KeySize, Selector2KeySize

# Only if the domain is not listed yet:
New-DkimSigningConfig -DomainName '<contoso.com>' -Enabled $false -KeySize 2048

# After both CNAMEs are published and detected:
Set-DkimSigningConfig -Identity '<contoso.com>' -Enabled $true""")],
    "rec": [], "src": S("dkim", "getdkim"), "marker": "official"},
   {"t": "Rotate DKIM keys on a schedule",
    "check": "Key rotation is a recorded routine with a date per domain, and the last rotation completed (RotateOnDate in the past, signing with the expected selector)",
    "do": ["Learn compares DKIM key rotation to changing passwords and notes there is currently no automatic rotation. Run Rotate-DkimSigningConfig; add -KeySize 2048 to move a 1024-bit domain to 2048 bits during rotation. Learn's note: the new bit depth applies only to the next active selector at the first rotation; the other selector becomes 2048-bit when you rotate again, so plan two rotations to finish the move.",
           "Rotation is not immediate: the new key starts signing after four days (96 hours), and you cannot start another rotation while one is in progress. Check KeyCreationTime, RotateOnDate and the selector values with Get-DkimSigningConfig.",
           "You can rotate only when the domain is Enabled and its status is Valid or CnameMissing."],
    "pit": ["Deleting one of the two CNAME records breaks the next rotation. Keep both records for the life of the domain."],
    "code": [("Rotate and check (Exchange Online PowerShell)", r"""Rotate-DkimSigningConfig -Identity '<contoso.com>' -KeySize 2048
Get-DkimSigningConfig -Identity '<contoso.com>' |
  Format-List KeyCreationTime, RotateOnDate, SelectorBeforeRotateOnDate, SelectorAfterRotateOnDate""")],
    "rec": [], "src": S("dkim", "rotdkim"), "marker": "official"},
  ]},

 {"id": "dmarc", "title": "DMARC: from p=none to p=reject", "time": "several weeks per domain (our estimate)", "deep": False,
  "goal": "Every domain, including onmicrosoft.com and parked domains, has a DMARC record, and every sending domain has reached p=reject after monitoring aggregate reports.",
  "steps": [
   {"t": "Publish DMARC for onmicrosoft.com and for parked domains",
    "check": "The *.onmicrosoft.com domain has a DMARC record added in the Microsoft 365 admin center, and every parked domain has v=DMARC1; p=reject;",
    "do": ["The onmicrosoft.com domain is managed by Microsoft, so you add its DMARC record in the Microsoft 365 admin center: Settings > Domains > select the *.onmicrosoft.com domain > DNS records > add a custom TXT record with name `_dmarc` and value `v=DMARC1; p=reject` (optionally with rua=). Learn says this is needed even if you only use that domain, and also if you do not use it for mail at all.",
           "Parked domains: `_dmarc` TXT `v=DMARC1; p=reject;`. Learn notes pct= is not needed because the default is 100, and report addresses are arguably unnecessary because no valid mail should come from the domain.",
           "Rollback: change the TXT value; the onmicrosoft.com record is edited in the same admin center page."],
    "pit": ["If you send from onmicrosoft.com addresses (for example from a test tenant or an old app), confirm they pass SPF and DKIM before you set p=reject on it."],
    "rec": [], "src": S("dmarc"), "marker": "official"},
   {"t": "Move each sending domain through p=none, p=quarantine and p=reject",
    "check": "Each sending domain has a _dmarc record with rua= pointing to a mailbox or reporting service you read, and has moved from p=none to p=quarantine to p=reject only after the reports showed all legitimate sources passing",
    "do": ["Configure SPF and DKIM for every domain and subdomain first. Learn recommends starting with a low-volume domain or one with few senders.",
           "Stage 1: `v=DMARC1; p=none; pct=100; rua=mailto:<reports@contoso.com>`. Read the aggregate reports to find every source that sends as the domain and whether it passes. A message passes DMARC if SPF or DKIM passes and aligns with the From domain.",
           "Stage 2: p=quarantine, optionally with a pct value below 100 for testing (pct defaults to 100). Stage 3: p=reject. Learn's stated goal is p=reject for all custom domains and subdomains.",
           "Aggregate reports are large. Learn suggests automation (PowerShell or Power BI) or a DMARC reporting service, and points to the Microsoft Intelligent Security Association (MISA) catalog for vendors.",
           "Learn notes that outbound mail from Microsoft 365 that fails DMARC at the destination is routed through the high-risk delivery pool when your domain has p=reject or p=quarantine, with no override."],
    "pit": ["Microsoft 365 does not send DMARC forensic (failure) reports, even if a ruf= address is published, so do not wait for them from Microsoft 365 receivers.",
            "Subdomains inherit the parent domain's DMARC policy unless they have their own record. A sending subdomain with its own vendor must pass before the parent reaches p=reject, or it needs its own record."],
    "rec": [], "src": S("dmarc", "about"), "marker": "official"},
  ]},

 {"id": "inbound", "title": "Inbound DMARC, troubleshooting and rollback", "time": "half a day, then ongoing", "deep": False,
  "goal": "Microsoft 365 acts on other domains' DMARC policies the way you intend, forwarded mail from known intermediaries is not broken, and failures can be diagnosed from headers.",
  "steps": [
   {"t": "Honor DMARC record policy and trusted ARC sealers",
    "check": "The anti-phishing policies have Honor DMARC record policy when the message is detected as spoof turned on (Learn recommends On) with chosen actions, and intermediaries that modify mail are configured as trusted ARC sealers",
    "do": ["How Microsoft 365 handles inbound mail that fails DMARC depends on spoof intelligence and the Honor DMARC record policy setting in the anti-phishing policy that checked the message, plus the actions you choose for p=quarantine and p=reject. Check the default values in the anti-phishing settings table on Learn rather than assuming them.",
           "Services that modify messages in transit (mailing lists, some security gateways) can break SPF and DKIM. Learn's preferred fix for legitimate senders that fail DMARC is to configure the intermediary as a trusted ARC sealer; mail flow rules scoped to sender IP and domain, or temporary Tenant Allow/Block List entries (which expire in 30 days), are the alternatives.",
           "Rollback: switch Honor DMARC record policy off in the affected anti-phishing policy, and remove a trusted ARC sealer if it was added in error."],
    "pit": ["A broad allow entry for a whole domain to 'fix' a DMARC failure also lets spoofed mail through. Scope it and give it an expiry.",
            "Forwarding breaks SPF alignment and body changes break DKIM. Expect DMARC failures for forwarded mail unless the forwarder seals with ARC."],
    "rec": [], "src": S("dmarc", "arc", "antiphish"), "marker": "official"},
   {"t": "Diagnose failures from the headers and roll back safely",
    "check": "The help desk knows where to read Authentication-Results and compauth in a message header, and each domain's DMARC change has a documented step back",
    "do": ["Read the Authentication-Results header: spf=, dkim= and dmarc= results, plus action=oreject or action=oquarantine when Microsoft 365 applied the sender's DMARC policy. Learn's troubleshooting table explains common cases, for example dmarc=fail action=oreject but delivered (Honor DMARC off, or an allow entry or override).",
           "For your own domains, a sudden rise in DMARC failures in aggregate reports after a change usually means a new sender that is not in SPF or not signing with DKIM. Fix the sender rather than loosening the policy.",
           "Rollback for outbound DMARC is one DNS change: step back from p=reject to p=quarantine, or from p=quarantine to p=none, while you fix the sender. Keep rua= in place so you can see when it is safe to return."],
    "pit": ["DNS TTL means a rollback is not instant. Keep TTLs moderate during the rollout and raise them afterwards.",
            "A domain without a DMARC record gets an inferred result. Learn's troubleshooting advice is to publish an explicit DMARC record."],
    "rec": [], "src": S("dmarc", "about"), "marker": "official"},
  ]},
]
