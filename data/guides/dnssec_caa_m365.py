"""Technical guide DRAFT: DNSSEC and CAA for Microsoft 365 domains, including inbound SMTP DANE with DNSSEC in Exchange Online.
Procedures and record syntax were checked against Microsoft Learn (Exchange Online DANE, Azure DNS DNSSEC, App Service and Front Door certificates) and RFC 8659, linked per step (14 December 2026); nothing was lab-tested.
Security content describes what is exposed and how to protect it; it never describes how to exploit anything.
Text in backticks renders as <code>. 'rec' = recipe ids, 'tools' = /tools/ ids, 'guides' = other guide slugs."""

SLUG = "dnssec-caa-microsoft-365-domains"
TIER = "technical"
PUBLISHED = "2026-12-14"  # draft date; set real publish date on approval
VERIFIED = "2026-12-14"
TITLE = "DNSSEC and CAA for Microsoft 365 domains, with inbound SMTP DANE for Exchange Online"
SHORT = "DNSSEC, CAA and SMTP DANE"
DESC = ("Sign your public DNS zone with DNSSEC without breaking it (DS record at the registrar, safe unsigning order), move an Exchange Online domain to the DNSSEC MX host "
        "under mx.microsoft and turn on inbound SMTP DANE with Enable-DnssecForVerifiedDomain and Enable-SmtpDaneInbound, keep MTA-STS in step, "
        "and publish CAA records that allow only the certificate authorities you use, including DigiCert for Azure-managed certificates. Documentation verified; not lab-tested.")
BADGE = "documentation verified against Microsoft Learn and RFC 8659; not lab-tested"
SRC_LABEL = "Primary sources"
TAGS = ("dns", "dnssec", "dane", "caa", "exchange-online", "certificates")
RELATED = ("exchange-online-mta-sts-tls-rpt-bimi", "microsoft-365-dns-records-autodiscover-intune-teams", "secure-your-website")
HASHTAGS = ("DNSSEC", "ExchangeOnline", "DNS")
TIME_NOTE = ("Time estimates are our planning figures, not Microsoft numbers. Most waiting is TTL-driven: the old MX TTL, the MTA-STS max_age and the DS record TTL each have to expire before the next step.")
CTA_FIRST = "Start with the prerequisites →"

NOTICE = {"title": "What is not verified",
          "text": ("Nothing on this page has been lab-tested by Tenant Recipes; procedures were checked against the linked Microsoft Learn pages and RFC 8659 on 14 December 2026. "
                   "Learn's DANE page contains a contradictory sentence about fully delegated domains (domains where Microsoft's name servers are authoritative): it says they are supported and, in the same paragraph, that Microsoft intends to support them with no ETA. Treat inbound SMTP DANE for Microsoft-hosted DNS zones as unconfirmed and check the current page. "
                   "How you sign a zone and publish the DS record depends on your DNS host and registrar; we only describe Azure DNS from Learn. "
                   "The CAA values for other certificate authorities come from each CA's own documentation, which we have not reviewed here.")}

INTRO = [
    "DNS answers are not authenticated by default. DNSSEC signs your zone so resolvers that validate can detect forged or altered answers. On its own it changes little for most Microsoft 365 services, but it is the foundation for SMTP DANE, which lets sending mail servers verify the TLS certificate of your MX host from DNS instead of trusting any CA.",
    "Exchange Online supports both directions. Outbound SMTP DANE with DNSSEC is on by default: Exchange Online uses it whenever a recipient domain advertises DANE. Inbound protection for your own domains needs a new MX host under mx.microsoft, two PowerShell cmdlets and careful TTL handling, all described on one Learn page.",
    "CAA is the simpler half: a DNS record that tells certificate authorities which of them may issue certificates for your domain. It reduces the risk of a certificate being issued by a CA you never use, and it has one common Microsoft 365 trap: Azure-managed certificates need DigiCert to be allowed.",
]

NAMING = ("Scope: public DNS zones for Microsoft 365 custom domains, hosted at a DNS provider that supports DNSSEC signing. "
          "Tenant Recipes is not affiliated with Microsoft. Replace <contoso.com> with your domain and test on a low-traffic domain first.")


def S(*keys):
    return [L[k] for k in keys]


ML = "https://learn.microsoft.com/en-us/"
L = {
    "dane": ("How SMTP DANE works in Exchange Online (inbound setup, troubleshooting, outbound)", ML + "purview/how-smtp-dane-works"),
    "azdnssec": ("Azure DNS: DNSSEC overview (chain of trust, DS records)", ML + "azure/dns/dnssec"),
    "unsign": ("Azure DNS: How to unsign your public DNS zone (remove DS first)", ML + "azure/dns/dnssec-unsign"),
    "mtasts": ("Enhance mail flow with MTA-STS", ML + "purview/enhancing-mail-flow-with-mta-sts"),
    "appsvc": ("App Service: add and manage TLS/SSL certificates (managed certificate, CAA for DigiCert)", ML + "azure/app-service/configure-ssl-certificate"),
    "afd": ("Azure Front Door: domains and managed certificates (CAA for DigiCert)", ML + "azure/frontdoor/domain"),
    "rfc8659": ("RFC 8659: DNS Certification Authority Authorization (CAA) Resource Record", "https://www.rfc-editor.org/rfc/rfc8659"),
    "rca": ("Microsoft Remote Connectivity Analyzer", "https://testconnectivity.microsoft.com/"),
}

PHASES = [
 {"id": "dnssec", "title": "Sign the zone with DNSSEC", "time": "1 day plus DS propagation", "deep": False,
  "goal": "The public zone is signed, the parent zone has a matching DS record, validation succeeds, and the team knows the safe order for unsigning.",
  "steps": [
   {"t": "Sign the zone and publish the DS record",
    "check": "The DNS host shows the zone as signed, the registrar shows a DS record that matches the zone's key, and a validating resolver returns authenticated answers for the domain",
    "do": ["Protects against: forged DNS answers for your domain at validating resolvers, and it is the prerequisite for SMTP DANE.",
           "Sign the zone at your DNS host. Learn's Azure DNS overview explains that signing adds RRSIG, DNSKEY and NSEC records, which Azure manages for you, and that validation needs an unbroken chain of trust: the parent zone must hold a DS record for your zone that matches its DNSKEY.",
           "Publish the DS record at the registrar (for .com, .net, .org and similar this is done through the registrar). If the DS record is missing or does not match, the chain of trust breaks and validation fails.",
           "Rollback: see the next step. Never just turn signing off."],
    "pit": ["A DS record that does not match the zone (for example after moving DNS hosts) makes the whole domain fail at validating resolvers, including mail and sign-in. Move DNS hosts only after removing DNSSEC or with a planned key handover.",
            "Lower TTLs before you start so mistakes clear quickly."],
    "code": [("Check DNSSEC records from Windows (read-only)", r"""$d = '<contoso.com>'
Resolve-DnsName -Name $d -Type DNSKEY -DnssecOk | Select-Object Name, Type, Flags, Algorithm
Resolve-DnsName -Name $d -Type DS -DnssecOk | Select-Object Name, KeyTag, Algorithm, DigestType""")],
    "rec": [], "src": S("azdnssec"), "marker": "official"},
   {"t": "Know the safe way back: remove DS first, then unsign",
    "check": "The runbook says: remove the DS record at the registrar, wait for the DS TTL to expire, confirm the host shows 'signed but not delegated', then unsign",
    "do": ["Learn's Azure DNS procedure: removing DNSSEC requires that you first remove the DS record from the parent zone and wait for its TTL to expire. Only then unsign the zone. In Azure DNS the status shows 'Signed but not delegated' when it is safe.",
           "Unsigning first while the DS record still exists leaves validating resolvers expecting signatures that are gone, so the domain fails to resolve for them."],
    "pit": ["DS TTLs at some top-level domains are long. Plan the wait into the change window."],
    "rec": [], "src": S("unsign"), "marker": "official"},
  ]},

 {"id": "dane", "title": "Inbound SMTP DANE for Exchange Online", "time": "1–2 days per domain", "deep": False,
  "goal": "The domain receives mail through its DNSSEC MX host under mx.microsoft, TLSA records are published, and MTA-STS was kept in step throughout.",
  "steps": [
   {"t": "Move the domain to the DNSSEC MX host",
    "check": "Enable-DnssecForVerifiedDomain returned Success with a DnssecMxValue, the new MX under mx.microsoft is the only MX at priority 0 with TTL 3600, and the Remote Connectivity Analyzer DNSSEC test passes",
    "do": ["Prerequisites from Learn: the domain is an accepted domain with Healthy status in the Microsoft 365 admin center, its MX is at priority 0 or 10 with no fallback MX (work closely with your Exchange admin if you have one), DNSSEC is enabled for the domain, and you can run Exchange Online PowerShell.",
           "Learn's order: lower the existing MX TTL to the lowest possible (not below 30 seconds) and wait for the old TTL to expire. If you use MTA-STS, set the policy to testing, update the id and wait for max_age to expire. Then run `Enable-DnssecForVerifiedDomain -DomainName <contoso.com>`; it returns a DnssecMxValue such as `contoso-com.o-v1.mx.microsoft`.",
           "Add the new MX at priority 20 with a low TTL. With MTA-STS, replace the old mx line in the policy with the new host and update the id. Test with the Remote Connectivity Analyzer Inbound SMTP Email test, then set the legacy mail.protection.outlook.com MX to priority 30 and the new one to 0, delete the legacy MX and set the new MX TTL to 3600.",
           "Third-party gateway in front of Exchange Online: Learn says to point the gateway's smart host at the new value and validate with the DNSSEC test instead of changing the public MX.",
           "Rollback: Learn's mitigation restores a mail.protection.outlook.com MX (from the admin center's Check health value) at priority 0, confirms mail flow, runs Disable-DnssecForVerifiedDomain and deletes the mx.microsoft MX."],
    "pit": ["Skipping the TTL waits is the usual cause of mail going to an MX that is not ready yet.",
            "An MTA-STS policy in enforce mode without the new mx line makes MTA-STS-aware senders refuse mail. Learn's troubleshooting lists this as error ES001."],
    "code": [("Enable DNSSEC MX for a domain (Exchange Online PowerShell)", r"""Connect-ExchangeOnline
Enable-DnssecForVerifiedDomain -DomainName '<contoso.com>'
# Result: Success, DnssecMxValue = <contoso-com>.<x>-v1.mx.microsoft  -> add as MX priority 20 first
Get-DnssecStatusForVerifiedDomain -DomainName '<contoso.com>'""")],
    "rec": [], "guides": ["exchange-online-mta-sts-tls-rpt-bimi"], "src": S("dane", "mtasts", "rca"), "marker": "official"},
   {"t": "Turn on inbound SMTP DANE and verify the TLSA records",
    "check": "Enable-SmtpDaneInbound returned Success, TLSA records for the mx.microsoft host are visible (Learn: 15–30 minutes), the Remote Connectivity Analyzer DANE validation passes, and MTA-STS is back in enforce with a new id",
    "do": ["Run `Enable-SmtpDaneInbound -DomainName <contoso.com>` after DNSSEC enablement is complete. Learn says TLSA propagation can take 15 to 30 minutes, and that it is expected that some TLSA records fail validation; as long as one passes, DANE is configured correctly.",
           "After validating mail flow, set MTA-STS back to enforce and update its id.",
           "Outbound needs nothing: Learn states outbound SMTP DANE with DNSSEC is on by default for all Exchange Online customers and is used when the destination advertises DANE. Ask partners to deploy DNSSEC and DANE to benefit.",
           "Rollback: `Disable-SmtpDaneInbound -DomainName <contoso.com>` is Learn's mitigation when DANE validation fails."],
    "pit": ["Fully delegated domains (Microsoft's name servers are authoritative through NS delegation): Learn's DANE page says both that they are supported and that Microsoft intends to support them with an unknown ETA. Do not plan on inbound SMTP DANE for such a domain until the page is unambiguous, and re-read the page before you start.",
            "TLS-RPT reports are the easiest way to see DANE failures that senders observe. Publish the TLS-RPT record before you start (see the MTA-STS guide).",
            "Do not enable DANE on several domains in one change. Do one, watch the reports, then continue."],
    "rec": [], "src": S("dane", "rca"), "marker": "official"},
  ]},

 {"id": "caa", "title": "CAA: allow only the certificate authorities you use", "time": "half a day", "deep": False,
  "goal": "Each domain has CAA records that name only the CAs you use, including DigiCert where Azure-managed certificates are issued, with an iodef contact if you want violation reports.",
  "steps": [
   {"t": "Inventory issuers and publish CAA records",
    "check": "Every certificate in use for the domain and its subdomains maps to a CA named in a CAA issue (or issuewild) record, and Azure-managed certificates still renew",
    "do": ["Protects against: certificates for your domain issued by a CA you never use, for example after a weak domain validation at that CA.",
           "RFC 8659: an issue record such as `<contoso.com>  CAA  0 issue \"<ca-domain>\"` restricts issuance to the named CAs; several issue records allow several CAs. issuewild controls wildcard certificates and takes precedence over issue for them. `0 issue \";\"` means no CA may issue. A record set with only iodef records does not restrict issuance.",
           "Azure-managed certificates: Learn says App Service free managed certificates and Azure Front Door managed certificates are issued by DigiCert, and for some domains you must allow DigiCert with `0 issue \"digicert.com\"`.",
           "List the certificates actually in use first (certificate transparency search, your load balancers, Azure, CDN and SaaS custom domains), then publish CAA at the apex. CAs check the closest name upwards, so a subdomain with its own CAA record overrides the parent.",
           "Rollback: remove or extend the CAA record set; it only affects new issuance and renewals, not certificates already issued."],
    "pit": ["The first renewal after publishing CAA is where it breaks: a SaaS vendor that issues certificates for your custom domain through a CA you did not list will fail to renew. Inventory before you publish.",
            "Setting the critical flag (128) on a property a CA does not understand stops that CA from issuing. Use flag 0 unless you have a specific reason."],
    "code": [("Read current CAA records (Windows DnsClient; type 257)", r"""Resolve-DnsName -Name '<contoso.com>' -Type CAA -ErrorAction SilentlyContinue"""),
             ("Example CAA set (adjust to the CAs you actually use)", r"""<contoso.com>.  CAA  0 issue "digicert.com"
<contoso.com>.  CAA  0 issue "<your-other-ca-domain>"
<contoso.com>.  CAA  0 issuewild ";"
<contoso.com>.  CAA  0 iodef "mailto:<security-team@contoso.com>" """)],
    "rec": [], "tools": ["crt-sh"], "src": S("rfc8659", "appsvc", "afd"), "marker": "official"},
  ]},
]
