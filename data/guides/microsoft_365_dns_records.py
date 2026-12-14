"""Technical guide DRAFT: the public DNS records a Microsoft 365 tenant needs (verification, MX, Autodiscover, SPF, DKIM, Intune enrollment and Entra registration, Teams federation), and the stale ones to remove.
Record names, targets and TTL rules were checked against the Microsoft Learn pages linked per step (14 December 2026); nothing was lab-tested.
Security content describes what is exposed and how to protect it; it never describes how to exploit anything.
Text in backticks renders as <code>. 'rec' = recipe ids, 'tools' = /tools/ ids, 'guides' = other guide slugs."""

SLUG = "microsoft-365-dns-records-autodiscover-intune-teams"
TIER = "technical"
PUBLISHED = "2026-12-14"  # draft date; set real publish date on approval
VERIFIED = "2026-12-14"
TITLE = "DNS for Microsoft 365: Autodiscover, Intune enrollment, Entra registration and Teams records"
SHORT = "DNS records for Microsoft 365"
DESC = ("Audit and fix the public DNS records a Microsoft 365 tenant depends on, per custom domain: domain verification TXT, MX and Autodiscover for Exchange Online, "
        "EnterpriseEnrollment and EnterpriseRegistration CNAMEs for Intune and Microsoft Entra device registration, the Teams federation SRV record, "
        "and the stale records to remove (the 21Vianet-only msoid CNAME, old MX hosts, dangling CNAMEs). Includes a read-only PowerShell audit. Documentation verified against Microsoft Learn; not lab-tested.")
BADGE = "documentation verified against Microsoft Learn (Microsoft 365, Intune and Azure DNS docs); not lab-tested"
SRC_LABEL = "Official sources"
TAGS = ("dns", "microsoft-365", "intune", "exchange-online", "teams", "domains")
RELATED = ("m365-email-authentication-spf-dkim-dmarc", "exchange-online-mta-sts-tls-rpt-bimi", "external-attack-surface-osint")
HASHTAGS = ("Microsoft365", "Intune", "DNS")
TIME_NOTE = ("Time estimates are our planning figures for a tenant with a few custom domains, not Microsoft numbers. "
             "Intune's documentation says DNS changes can take up to 72 hours to propagate before the CNAME validation succeeds.")
CTA_FIRST = "Start with the domain list →"

NOTICE = {"title": "What is not verified",
          "text": ("Nothing on this page has been lab-tested by Tenant Recipes; record names and targets were checked against the linked Microsoft Learn pages on 14 December 2026. "
                   "Always copy tenant-specific values (MX host, DKIM selectors, verification TXT) from the Microsoft 365 admin center rather than from this page. "
                   "Learn's current list for Teams-only tenants contains only the federation SRV record. Older Skype for Business records such as sip, lyncdiscover and _sip._tls are not on that list; whether you can remove them depends on hybrid or third-party dependencies we cannot see, so step 4.1 marks that as our recommendation, not Microsoft guidance.")}

INTRO = [
    "Most Microsoft 365 DNS problems are small and expensive: an Autodiscover record still pointing at an old Exchange server, a missing EnterpriseRegistration CNAME that makes device registration harder, an msoid CNAME copied from a 21Vianet guide that stops users activating Office, or a forgotten CNAME to a deleted cloud resource that someone else can claim.",
    "This guide is a per-domain audit. For each custom domain it lists the records Microsoft Learn says Microsoft 365 needs, what each one does, how to check it from PowerShell, and which records to remove. Email authentication (SPF, DKIM, DMARC) and transport security (MTA-STS) have their own guides; here they appear only as items in the audit.",
    "The Microsoft 365 admin center is the source of truth for tenant-specific values: Setup > Domains > select the domain > Check health shows the records Microsoft expects and which ones are wrong.",
]

NAMING = ("Scope: Microsoft 365 commercial tenants with custom domains. Government and 21Vianet clouds use different targets; Learn lists them on the same pages. "
          "Tenant Recipes is not affiliated with Microsoft. Replace <contoso.com> with your domain.")


def S(*keys):
    return [L[k] for k in keys]


ML = "https://learn.microsoft.com/en-us/"
L = {
    "ext": ("External Domain Name System records for Microsoft 365", ML + "microsoft-365/enterprise/external-domain-name-system-records"),
    "anydns": ("Add DNS records to connect your domain (any DNS hosting provider)", ML + "microsoft-365/admin/get-help-with-domains/create-dns-records-at-any-dns-hosting-provider"),
    "health": ("Find and fix issues after adding your domain or DNS records (Check health)", ML + "microsoft-365/admin/get-help-with-domains/find-and-fix-issues"),
    "intune": ("Enable auto-discovery of the Intune enrollment server (CNAME records)", ML + "intune/intune-service/enrollment/windows-enrollment-create-cname"),
    "dangling": ("Prevent dangling DNS entries and avoid subdomain takeover", ML + "azure/security/fundamentals/subdomain-takeover"),
    "resolve": ("Resolve-DnsName", ML + "powershell/module/dnsclient/resolve-dnsname"),
    "spf": ("Set up SPF for your custom cloud domains", ML + "defender-office-365/email-authentication-spf-configure"),
}

PHASES = [
 {"id": "list", "title": "List domains and read what is published today", "time": "2–4 hours", "deep": False,
  "goal": "For every custom domain you have the current public records and the admin center's view of what is missing or wrong.",
  "steps": [
   {"t": "Run Check health and a read-only DNS audit per domain",
    "check": "For each custom domain the admin center Check health result is saved, and a read-only audit lists MX, Autodiscover, SPF, EnterpriseEnrollment, EnterpriseRegistration, the Teams federation SRV and any msoid CNAME",
    "do": ["Protects against: outages and odd client behaviour caused by wrong records, and takeover of stale records that point to resources you no longer own.",
           "In the Microsoft 365 admin center go to Setup > Domains, select the domain's more actions (three dots) and choose Check health. The pane describes the issues and the exact values the records need. Learn notes new records are usually visible within minutes but can take a few hours.",
           "Run the audit below from any Windows machine. It only reads public DNS and changes nothing. Keep the output with the change record so you can roll back."],
    "pit": ["Internal (split-brain) DNS can answer differently from public DNS. Run the audit against a public resolver as well as your internal one.",
            "Subdomains used as UPN suffixes (for example us.contoso.com) need their own Intune CNAMEs. Include them in the list."],
    "code": [("Read-only Microsoft 365 DNS audit for one domain (Windows DnsClient)", r"""$d = '<contoso.com>'
$q = @(
  @{ Name = $d;                              Type = 'MX'    },
  @{ Name = $d;                              Type = 'TXT'   },
  @{ Name = "autodiscover.$d";               Type = 'CNAME' },
  @{ Name = "enterpriseenrollment.$d";       Type = 'CNAME' },
  @{ Name = "enterpriseregistration.$d";     Type = 'CNAME' },
  @{ Name = "_sipfederationtls._tcp.$d";     Type = 'SRV'   },
  @{ Name = "msoid.$d";                      Type = 'CNAME' }
)
foreach ($x in $q) {
  $r = Resolve-DnsName -Name $x.Name -Type $x.Type -DnsOnly -ErrorAction SilentlyContinue
  [pscustomobject]@{
    Record = "$($x.Type) $($x.Name)"
    Answer = if ($r) { ($r | ForEach-Object { $_.NameExchange, $_.NameHost, ($_.Strings -join ''), $_.NameTarget } | Where-Object { $_ }) -join ' | ' } else { '(none)' }
  }
}""")],
    "rec": [], "src": S("health", "resolve", "ext"), "marker": "official"},
  ]},

 {"id": "exchange", "title": "Exchange Online: verification, MX, Autodiscover and SPF", "time": "1–2 hours per domain", "deep": False,
  "goal": "Each mail domain has its verification TXT, one MX record to Exchange Online, the Autodiscover CNAME and exactly one SPF record.",
  "steps": [
   {"t": "Verification TXT, MX and Autodiscover",
    "check": "The domain verification TXT is present, the MX points to the tenant's mail.protection.outlook.com host (or the mx.microsoft host after DNSSEC enablement) with a TTL under 6 hours, and autodiscover.<domain> is a CNAME to autodiscover.outlook.com",
    "do": ["The verification TXT (host @) proves domain ownership to Microsoft 365 and, per Learn, affects nothing else. It is required for all customers.",
           "MX: the target is the tenant-specific host shown in the admin center (`<token>.mail.protection.outlook.com`). Learn says to give it a lower preference number than any other MX record, to remove MX records to your old system once mail flows to Exchange Online, and notes that Exchange Online only supports TTL values under 6 hours (21,600 seconds); 3600 is the suggested value.",
           "Autodiscover: CNAME `autodiscover` to `autodiscover.outlook.com`. Learn calls it optional but highly recommended; it lets Outlook find and configure the mailbox automatically.",
           "Exchange hybrid federation uses extra TXT records (the domain and exchangedelegation.<domain>) and a CNAME such as autodiscover.service.<domain>; keep them only if you run Exchange hybrid federation.",
           "Rollback: restore the previous record values from the audit output; with a 3600-second TTL most resolvers pick up the change within an hour."],
    "pit": ["An Autodiscover record that still points to an on-premises Exchange server after migration sends Outlook to the wrong place. It is one of the first things to check when Outlook profiles fail.",
            "Several MX records to different systems cause split delivery. Learn recommends a single MX record to one mail system."],
    "rec": [], "src": S("ext", "anydns"), "marker": "official"},
   {"t": "One SPF record per domain",
    "check": "Each mail domain has exactly one TXT record starting v=spf1, containing include:spf.protection.outlook.com",
    "do": ["Learn's basic record for Exchange Online-only mail is `v=spf1 include:spf.protection.outlook.com -all`. If an SPF record already exists, edit it; do not create a second one.",
           "Full SPF, DKIM and DMARC setup, including parked domains and the path to p=reject, is in the email authentication guide."],
    "pit": ["Two SPF records on one domain break SPF for that domain."],
    "rec": [], "guides": ["m365-email-authentication-spf-dkim-dmarc"], "src": S("ext", "spf"), "marker": "official"},
  ]},

 {"id": "intune", "title": "Intune enrollment and Microsoft Entra registration CNAMEs", "time": "1 hour per domain plus up to 72 hours propagation", "deep": False,
  "goal": "Every domain and UPN suffix users sign in with has EnterpriseEnrollment and EnterpriseRegistration CNAMEs, and CNAME validation in Intune succeeds.",
  "steps": [
   {"t": "Create and validate EnterpriseEnrollment and EnterpriseRegistration",
    "check": "enterpriseenrollment.<domain> is a CNAME to EnterpriseEnrollment-s.manage.microsoft.com, enterpriseregistration.<domain> is a CNAME to EnterpriseRegistration.windows.net, for every UPN suffix, and Intune CNAME Validation passes",
    "do": ["EnterpriseEnrollment: Learn recommends this CNAME if you do not rely on automatic enrollment, so users do not have to type the server address. Without it, users are prompted for the MDM server name enrollment.manage.microsoft.com. With Windows MDM automatic enrollment enabled, the CNAME is not needed for that path.",
           "Use the target `EnterpriseEnrollment-s.manage.microsoft.com`. Learn says EnterpriseEnrollment.manage.microsoft.com (without -s) and manage.microsoft.com also work but make users acknowledge a confirmation message. Proxy-based redirection of the discovery URL is not supported.",
           "EnterpriseRegistration: CNAME to `EnterpriseRegistration.windows.net`. Learn says Microsoft Entra ID uses it during device registration for iOS/iPadOS, Android and Windows, and that you should configure it for each domain if you plan to use Conditional Access with Intune.",
           "Create one pair per UPN suffix (for example contoso.com, us.contoso.com, eu.contoso.com). TTL: one hour in Learn's tables.",
           "Validate in the Intune admin center: Devices > Device onboarding > Enrollment > Windows > CNAME Validation, enter the domain and choose Test. Learn notes changes can take up to 72 hours to propagate."],
    "pit": ["US government and 21Vianet tenants use different targets (for example EnterpriseEnrollment-s.manage.microsoft.us). Use the table for your cloud.",
            "A CNAME for the main domain but not for a secondary UPN suffix leaves those users with a manual enrollment prompt."],
    "rec": ["autopilot-troubleshoot-enrollment"], "src": S("intune", "anydns"), "marker": "official"},
  ]},

 {"id": "teams", "title": "Teams, stale records and dangling CNAMEs", "time": "half a day", "deep": False,
  "goal": "Teams federation works through the one SRV record Learn lists, records for services you no longer use are removed, and no CNAME points to a deprovisioned resource.",
  "steps": [
   {"t": "Teams federation SRV, and records to remove",
    "check": "_sipfederationtls._tcp.<domain> is an SRV record to sipfed.online.lync.com port 5061 (priority 100, weight 1) for Teams-only tenants, no msoid CNAME exists outside 21Vianet, and old Skype for Business records have an owner or are removed",
    "do": ["For tenants in Teams-only mode, Learn lists one Teams record: SRV `_sipfederationtls._tcp` with target `sipfed.online.lync.com`, port 5061, priority 100, weight 1. It enables federation with external organisations. Hybrid tenants follow a separate Learn article on DNS implications for hybrid.",
           "msoid CNAME: Learn says the msoid CNAME (target clientconfig.partner.microsoftonline-p.net.cn) applies only to Microsoft 365 operated by 21Vianet. If present in a commercial tenant, users get a 'custom domain isn't in our system' error and cannot activate their Microsoft 365 licence. Remove it.",
           "Old Skype for Business records (sip, lyncdiscover, _sip._tls) are not on Learn's current Teams-only list. Our recommendation: confirm no hybrid deployment, SIP device or third-party service depends on them, then remove them through normal change control (Practical insight, not Microsoft guidance).",
           "Rollback: re-create the removed record from the audit output."],
    "pit": ["Some registrars want the SRV target as 'priority weight port target' in one field, sometimes with a trailing dot. Learn describes both formats.",
            "Copying records from an old guide or another tenant is how msoid ends up in commercial tenants. Only use values from your own admin center."],
    "rec": [], "src": S("ext", "anydns"), "marker": "official"},
   {"t": "Find and remove dangling CNAMEs",
    "check": "Every CNAME in the zone points to a resource that still exists and that you own, and removing DNS records is part of the deprovisioning checklist for cloud resources",
    "do": ["Learn describes dangling DNS: a record, especially a CNAME, that still points to a deprovisioned cloud resource. Another party can then create a resource with the same name and serve content on your subdomain.",
           "Export the zone, list every CNAME and check that each target resolves to a resource your organisation controls. Remove the record before or at the same time as you delete the resource.",
           "This also applies to old Microsoft 365 records for services you no longer use. A record that points to a Microsoft endpoint is not risky by itself, but a record nobody can explain should be removed."],
    "pit": ["Teams that delete cloud resources rarely own the DNS zone. Put DNS clean-up in the deprovisioning runbook, not in a yearly audit."],
    "rec": [], "tools": ["crt-sh"], "guides": ["external-attack-surface-osint"], "src": S("dangling"), "marker": "official"},
  ]},
]
