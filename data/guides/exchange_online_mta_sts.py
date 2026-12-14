"""Technical guide DRAFT: MTA-STS, TLS-RPT and BIMI for domains whose mail is hosted in Exchange Online.
Policy syntax and Exchange Online behaviour were checked against Microsoft Learn, RFC 8461, RFC 8460 and the BIMI Group FAQ linked per step (14 December 2026); nothing was lab-tested.
Security content describes what is exposed and how to protect it; it never describes how to exploit anything.
Text in backticks renders as <code>. 'rec' = recipe ids, 'tools' = /tools/ ids, 'guides' = other guide slugs."""

SLUG = "exchange-online-mta-sts-tls-rpt-bimi"
TIER = "technical"
PUBLISHED = "2026-12-14"  # draft date; set real publish date on approval
VERIFIED = "2026-12-14"
TITLE = "MTA-STS, TLS-RPT and BIMI for Exchange Online domains"
SHORT = "MTA-STS, TLS-RPT and BIMI"
DESC = ("Protect inbound mail to Exchange Online against TLS downgrade with MTA-STS: publish the _mta-sts TXT record and an HTTPS policy for *.mail.protection.outlook.com, "
        "start in testing mode with TLS-RPT reports, then enforce. Covers policy hosting, id and max_age handling, the interaction with DNSSEC MX records, "
        "rollback by switching to testing, and what BIMI needs (DMARC enforcement, SVG Tiny PS, often a VMC or CMC) and does not promise. Documentation verified; not lab-tested.")
BADGE = "documentation verified against Microsoft Learn, RFC 8461, RFC 8460 and the BIMI Group FAQ; not lab-tested"
SRC_LABEL = "Primary sources"
TAGS = ("email", "mta-sts", "tls", "exchange-online", "dns", "bimi")
RELATED = ("m365-email-authentication-spf-dkim-dmarc", "dnssec-caa-microsoft-365-domains", "secure-your-website")
HASHTAGS = ("MTASTS", "ExchangeOnline", "EmailSecurity")
TIME_NOTE = ("Time estimates are our planning figures, not Microsoft numbers. The waiting time is set by your own max_age: senders cache the policy for up to that many seconds.")
CTA_FIRST = "Start with the prerequisites →"

NOTICE = {"title": "What is not verified",
          "text": ("Nothing on this page has been lab-tested by Tenant Recipes; the records and policy values were checked against Microsoft Learn, RFC 8461, RFC 8460 and the BIMI Group FAQ on 14 December 2026. "
                   "BIMI display is decided by each mailbox provider. We found no Microsoft Learn documentation saying that Outlook or Outlook.com displays BIMI logos, so do not plan a BIMI project around Outlook users; treat that as unverified. "
                   "The max_age of 604800 seconds (one week) is the value Microsoft's own policy and Learn example use, not a requirement.")}

INTRO = [
    "SMTP between mail servers normally uses opportunistic TLS: if something in the path strips the STARTTLS offer or redirects the connection, many senders quietly fall back to plain text. MTA-STS lets a receiving domain say 'always use TLS to these MX hosts, with a valid certificate, or do not deliver'.",
    "For Exchange Online there are two sides. Outbound, Exchange Online already validates the MTA-STS policies of recipient domains and you have nothing to configure. Inbound, protecting mail sent to your domains needs a DNS TXT record and a policy file on an HTTPS site you host; Exchange Online cannot host it for you.",
    "TLS-RPT is the reporting companion: one TXT record asks sending servers, including Exchange Online, to send you daily JSON reports about TLS successes and failures. BIMI is different again: a logo record on top of DMARC enforcement that some mailbox providers display. This guide covers all three and keeps them in the order that avoids breaking mail.",
]

NAMING = ("Scope: custom domains whose MX record points directly to Exchange Online. If your MX points to a third-party gateway, Learn says to check that provider's MTA-STS support and follow its instructions instead. "
          "Tenant Recipes is not affiliated with Microsoft or the BIMI Group. Replace <contoso.com> with your domain.")


def S(*keys):
    return [L[k] for k in keys]


L = {
    "mtasts": ("Microsoft Learn: Enhance mail flow with MTA-STS (inbound, outbound, Azure hosting, testing mode)", "https://learn.microsoft.com/en-us/purview/enhancing-mail-flow-with-mta-sts"),
    "dane": ("Microsoft Learn: How SMTP DNS-based Authentication of Named Entities (DANE) works (TLS-RPT, DNSSEC MX and MTA-STS)", "https://learn.microsoft.com/en-us/purview/how-smtp-dane-works"),
    "rfc8461": ("RFC 8461: SMTP MTA Strict Transport Security (MTA-STS)", "https://www.rfc-editor.org/rfc/rfc8461"),
    "rfc8460": ("RFC 8460: SMTP TLS Reporting", "https://www.rfc-editor.org/rfc/rfc8460"),
    "dmarc": ("Microsoft Learn: Set up DMARC to validate the From address domain", "https://learn.microsoft.com/en-us/defender-office-365/email-authentication-dmarc-configure"),
    "bimi": ("BIMI Group: FAQs for senders and ESPs", "https://bimigroup.org/faqs-for-senders-esps/"),
    "msmtasts": ("Microsoft's own published MTA-STS policy", "https://mta-sts.microsoft.com/.well-known/mta-sts.txt"),
    "rca": ("Microsoft Remote Connectivity Analyzer", "https://testconnectivity.microsoft.com/"),
}

PHASES = [
 {"id": "prep", "title": "Prerequisites and TLS-RPT first", "time": "half a day", "deep": False,
  "goal": "You know which domains receive mail directly in Exchange Online, and TLS-RPT reports are arriving before you publish any MTA-STS policy.",
  "steps": [
   {"t": "Confirm MX targets and publish a TLS-RPT record",
    "check": "Each domain in scope has its MX pointing to Exchange Online (mail.protection.outlook.com or a DNSSEC-enabled mx.microsoft host), and _smtp._tls.<domain> has one TXT record starting v=TLSRPTv1 with a rua= address you read",
    "do": ["Protects against: silent TLS downgrade and interception of inbound mail, and flying blind when you tighten the policy.",
           "List the MX records of each domain. Learn's inbound guidance applies when the MX points directly to Exchange Online; a third-party gateway in front means that provider's MTA-STS support decides.",
           "Publish TLS-RPT: a TXT record at `_smtp._tls.<contoso.com>` with `v=TLSRPTv1; rua=mailto:<tls-reports@contoso.com>` (RFC 8460 also allows an https: report URI). Learn states that Exchange Online sends TLS-RPT reports in JSON format to domains that publish this record.",
           "RFC 8460: if several _smtp._tls TXT records exist, those not starting with v=TLSRPTv1; are discarded, and if the number left is not exactly one, senders do not send reports. Keep exactly one.",
           "Rollback: delete the TXT record; it only controls reporting."],
    "pit": ["Reports are machine-readable JSON, often compressed. Route them to a mailbox or service that parses them, not to a person's inbox.",
            "TLS-RPT reports describe what senders saw. A sender that does not support TLS-RPT sends nothing, so no report is not proof of success."],
    "code": [("Check MX and TLS-RPT (Windows DnsClient, read-only)", r"""$d = '<contoso.com>'
Resolve-DnsName -Name $d -Type MX | Select-Object NameExchange, Preference
Resolve-DnsName -Name "_smtp._tls.$d" -Type TXT -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Strings""")],
    "rec": [], "src": S("mtasts", "dane", "rfc8460"), "marker": "official"},
  ]},

 {"id": "mtasts", "title": "Publish MTA-STS in testing mode", "time": "1 day plus one max_age of observation", "deep": False,
  "goal": "The policy file is served over HTTPS at mta-sts.<domain>, the _mta-sts TXT record announces it, and the policy runs in testing mode while TLS-RPT reports are reviewed.",
  "steps": [
   {"t": "Host the policy file at https://mta-sts.<domain>/.well-known/mta-sts.txt",
    "check": "An HTTPS GET to https://mta-sts.<domain>/.well-known/mta-sts.txt returns 200 without redirects, with a certificate valid for mta-sts.<domain>, and the body contains version, mode: testing, mx and max_age",
    "do": ["Learn's policy for a domain whose MX points directly to Exchange Online: `version: STSv1`, `mode: testing` (to start), `mx: *.mail.protection.outlook.com`, `max_age: 604800`. Learn explains the wildcard does not weaken security here because Exchange Online only lets one organisation receive mail for a given domain, and all customers share the same certificate.",
           "Host it on any web service you control. Learn's recommended Azure option is an Azure Static Web App, which provides a TLS certificate for the custom domain; Azure Functions works but needs your own certificate. Learn suggests checking that the response time is acceptable; the RFC guidance cited there is a 60-second timeout.",
           "RFC 8461 requirements: the certificate must be valid for the mta-sts host name and chain to a trusted root; the policy is valid only on HTTP 200; 3xx redirects must not be followed; max_age is in seconds with a maximum of 31557600. Each policy needs at least one mx line unless mode is none.",
           "Rollback: switch mode to testing (see phase 4); do not just delete the file, because senders that cached an enforce policy keep using it until max_age expires."],
    "pit": ["A site that redirects mta-sts.<domain> to www or to a login page breaks the policy fetch. Serve the file directly.",
            "If you later enable DNSSEC and inbound SMTP DANE in Exchange Online, the MX changes to a host under mx.microsoft and your policy needs that new mx line first. Learn's DANE procedure says to switch the policy to testing before the change; see the DNSSEC and CAA guide."],
    "code": [("Policy file mta-sts.txt (testing first)", r"""version: STSv1
mode: testing
mx: *.mail.protection.outlook.com
max_age: 604800"""),
             ("Check the policy is served correctly (read-only)", r"""$r = Invoke-WebRequest -Uri 'https://mta-sts.<contoso.com>/.well-known/mta-sts.txt' -MaximumRedirection 0 -UseBasicParsing
$r.StatusCode    # expect 200
$r.Content""")],
    "rec": [], "src": S("mtasts", "rfc8461", "msmtasts"), "marker": "official"},
   {"t": "Publish the _mta-sts TXT record with a unique id",
    "check": "_mta-sts.<domain> has one TXT record v=STSv1; id=<value>; and the id changes every time the policy file changes",
    "do": ["Record: `_mta-sts.<contoso.com>  TXT  v=STSv1; id=20261214080000Z;`. Learn suggests the UTC timestamp pattern for the id; RFC 8461 allows 1 to 32 letters and digits.",
           "The id tells senders to fetch the policy again. Learn warns that if you change the policy without changing the id, senders keep using the cached policy until max_age expires.",
           "Once the TXT record and the HTTPS policy are both in place, the domain is protected by MTA-STS in the mode you published.",
           "Rollback: change the policy file and the id together; removing the TXT record alone does not clear senders' caches."],
    "pit": ["Updating the file but forgetting the id is the most common mistake. Make them one change in your runbook."],
    "rec": [], "src": S("mtasts", "rfc8461"), "marker": "official"},
  ]},

 {"id": "enforce", "title": "Review reports and enforce", "time": "1–2 weeks", "deep": False,
  "goal": "TLS-RPT reports show no policy failures for legitimate senders, the policy is switched to enforce with a new id, and the team knows what enforcement means for senders.",
  "steps": [
   {"t": "Switch to enforce after a clean testing period",
    "check": "TLS-RPT reports for at least one full max_age period show no unexplained failures, the policy file says mode: enforce, and the TXT id was updated at the same time",
    "do": ["Learn recommends starting in testing and switching to enforce after validating that the policy works. In enforce mode, senders that support MTA-STS refuse to deliver when TLS is not offered or the certificate or MX does not match. Senders that do not support MTA-STS are unaffected, and mail is only blocked when both sides use MTA-STS and validation fails.",
           "Change mode: testing to mode: enforce, then update the id in the TXT record. Keep max_age at a value you can live with during an incident, because a cached enforce policy stays in effect at senders for that long.",
           "Outbound, Exchange Online already applies recipients' MTA-STS policies. If a recipient's policy fails, Learn lists NDR codes 5.4.8 (MX hosts failed MTA-STS validation) and 5.7.5 (remote certificate failed MTA-STS validation); these point to the recipient's configuration, not yours."],
    "pit": ["Learn notes that for outbound connectors that use a smart host, Exchange Online validates MTA-STS against the smart host domain, not the final recipient domain.",
            "Enforce plus a very long max_age turns a mistake into a long outage for MTA-STS-aware senders."],
    "rec": [], "src": S("mtasts", "rfc8461"), "marker": "official"},
   {"t": "Incident and rollback: back to testing",
    "check": "The runbook says how to switch to testing (file plus id), and someone has rehearsed it",
    "do": ["Learn describes switching the policy to testing as the way to pause enforcement during incidents while keeping the infrastructure in place: change the mode in the file and update the id.",
           "Then check the basics Learn lists: the policy file is reachable with correct fields and MX values, the TXT record is visible, the HTTPS certificate is valid, and TLS-RPT reports show what failed.",
           "Remote Connectivity Analyzer can also test inbound mail flow and, for DNSSEC-enabled domains, DANE and DNSSEC validation."],
    "pit": ["An expired certificate on mta-sts.<domain> does not stop mail by itself, but it prevents senders from fetching an updated policy. Monitor it like any other public certificate."],
    "rec": [], "src": S("mtasts", "dane", "rca"), "marker": "official"},
  ]},

 {"id": "bimi", "title": "BIMI: only after DMARC enforcement", "time": "weeks (certificate process)", "deep": False,
  "goal": "You know whether BIMI is worth doing for your recipients, and if so the domain meets DMARC enforcement and the logo and record follow the BIMI Group requirements.",
  "steps": [
   {"t": "Decide, then publish a BIMI record",
    "check": "The organisational domain has DMARC at p=quarantine or p=reject (not pct below 100), the logo is an SVG Tiny PS file on HTTPS, and default._bimi.<domain> has a v=BIMI1 record with l= and, if needed, a= pointing to a VMC or CMC",
    "do": ["BIMI does not change delivery; it is a display signal on top of authentication. The BIMI Group FAQ says most supporting providers require DMARC enforcement, meaning p=quarantine or p=reject and not p=none or pct below 100, on the organisational domain and any sending subdomains. Get there first with the SPF, DKIM and DMARC guide.",
           "The record lives at `default._bimi.<contoso.com>`: required `v=BIMI1` and `l=` (HTTPS URL of the SVG); optional `a=` (URL of a Verified Mark Certificate or Common Mark Certificate), which some providers require before they display a logo.",
           "The logo must be a square SVG Tiny PS file with no scripts or external resources, served with Content-Type image/svg+xml. A VMC or CMC is issued by a Mark Verifying Authority after checking your rights to the mark, for an annual fee.",
           "Each mailbox provider decides whether to show the logo. The FAQ notes some (for example Yahoo) accept self-asserted records without a certificate while others need one. See the box at the top on Outlook.",
           "Rollback: delete the BIMI TXT record."],
    "pit": ["BIMI on a domain still at p=none is ignored by most providers. It is a reward for DMARC enforcement, not a step towards it.",
            "A logo that is not SVG Tiny PS or is served with the wrong MIME type is a common reason logos do not appear."],
    "code": [("BIMI TXT record (example from the BIMI Group FAQ format)", r"""default._bimi.<contoso.com>  TXT  "v=BIMI1; l=https://<www.contoso.com>/bimi/logo.svg; a=https://<www.contoso.com>/bimi/vmc.pem" """)],
    "rec": [], "guides": ["m365-email-authentication-spf-dkim-dmarc"], "src": S("bimi", "dmarc"), "marker": "official"},
  ]},
]
