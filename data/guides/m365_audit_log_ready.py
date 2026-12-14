"""Technical guide DRAFT: make Microsoft 365 audit logging incident-ready: unified audit log on, mailbox auditing intact, retention matched to need, and logs exported.
Procedures were checked against Microsoft Learn (Purview Audit overview, turn auditing on or off, mailbox auditing, audit log retention policies, audit search, Search-UnifiedAuditLog script, Entra log retention, Entra diagnostic settings) on 14 December 2026, linked per step; nothing was lab-tested.
Security content describes what is exposed and how to protect it; it never describes how to exploit anything.
Text in backticks renders as <code>. 'rec' = recipe ids, 'tools' = /tools/ ids, 'guides' = other guide slugs."""

SLUG = "microsoft-365-audit-log-incident-ready"
TIER = "technical"
PUBLISHED = "2026-12-14"  # draft date; set real publish date on approval
VERIFIED = "2026-12-14"
TITLE = "Microsoft 365 audit logging that is ready for an incident: unified audit log, mailbox auditing and retention"
SHORT = "Incident-ready M365 audit logging"
DESC = ("Check that the unified audit log is on and stays on, that mailbox auditing has not been bypassed, that retention covers how far back an investigation needs to look "
        "(180 days in Audit Standard, one year or more with Audit Premium), that Entra sign-in and audit logs are exported beyond their 30-day retention, "
        "and that someone can actually search and export the records. Documentation verified; not lab-tested.")
BADGE = "documentation verified against Microsoft Learn; not lab-tested"
SRC_LABEL = "Primary sources"
TAGS = ("purview", "audit", "exchange-online", "entra", "incident-response", "logging")
RELATED = ("defender-office-365-preset-policies-safe-links-attachments", "entra-app-consent-governance", "conditional-access-baseline-report-only-to-enforced")
HASHTAGS = ("MicrosoftPurview", "IncidentResponse", "Microsoft365")
TIME_NOTE = ("Time estimates are our planning figures, not Microsoft numbers. The checks take an hour; deciding retention and setting up the export takes longer.")
CTA_FIRST = "Start with the checks →"

NOTICE = {"title": "What is not verified",
          "text": ("Nothing on this page has been lab-tested by Tenant Recipes; procedures were checked against the linked Microsoft Learn pages on 14 December 2026. "
                   "Licensing for audit retention and for individual mailbox actions (for example MailItemsAccessed) is set per user and changes over time; Learn's mailbox auditing table marks MailItemsAccessed as logged by default, but check the current licensing notes for your plans. "
                   "How long you need to keep logs is a business, legal and regulatory decision; the retention suggestions here are our planning advice, not legal advice. "
                   "The alert on Set-AdminAuditLogConfig is our recommendation built on Learn's statement that changes to auditing status are logged.")}

INTRO = [
    "The first question in almost every Microsoft 365 incident is 'what did the attacker do, and since when?'. The answer lives in the unified audit log, in mailbox audit records and in Entra sign-in and audit logs. If one of those was off, bypassed or already expired, the investigation stops there.",
    "Learn says Audit (Standard) is on by default and keeps records for 180 days. Audit (Premium) keeps Exchange, SharePoint, OneDrive and Entra records for one year for licensed users, with a 10-year add-on. Entra's own sign-in and audit logs are kept 30 days with P1 or P2 and seven days on Free.",
    "This guide is a set of checks you can run today, then decisions about retention and export so the logs exist when you need them.",
]

NAMING = ("Scope: Microsoft 365 tenants with Exchange Online and Microsoft Entra ID; Purview Audit (Standard) and Audit (Premium). "
          "Tenant Recipes is not affiliated with Microsoft.")


def S(*keys):
    return [L[k] for k in keys]


ML = "https://learn.microsoft.com/en-us/"
PV = ML + "purview/"
L = {
    "ov": ("Learn about auditing solutions in Microsoft Purview (Standard vs Premium, retention)", PV + "audit-solutions-overview"),
    "en": ("Turn auditing on or off", PV + "audit-log-enable-disable"),
    "mbx": ("Manage mailbox auditing", PV + "audit-mailboxes"),
    "ret": ("Manage audit log retention policies", PV + "audit-log-retention-policies"),
    "search": ("Search the audit log", PV + "audit-search"),
    "sul": ("Use a PowerShell script to search the audit log", PV + "audit-log-search-script"),
    "entraret": ("Microsoft Entra data retention", ML + "entra/identity/monitoring-health/reference-reports-data-retention"),
    "diag": ("Integrate Microsoft Entra logs with Azure Monitor logs", ML + "entra/identity/monitoring-health/howto-integrate-activity-logs-with-azure-monitor-logs"),
}

PHASES = [
 {"id": "check", "title": "Check that logging is on and intact", "time": "1 hour", "deep": False,
  "goal": "The unified audit log is on, mailbox auditing on by default is on, no accounts bypass mailbox auditing without a documented reason, and the right people can search.",
  "steps": [
   {"t": "Unified audit log ingestion and mailbox auditing",
    "check": "UnifiedAuditLogIngestionEnabled is True in Exchange Online PowerShell, AuditDisabled is False in the organization config, and no mailbox audit bypass associations exist without a documented reason",
    "do": ["Protects against: discovering during an incident that the activity was never recorded.",
           "Learn: run Get-AdminAuditLogConfig in Exchange Online PowerShell. In Security & Compliance PowerShell the same property always shows False even when auditing is on, so use Exchange Online PowerShell.",
           "Mailbox auditing on by default: Get-OrganizationConfig shows AuditDisabled False when it is on. Learn says the organization setting overrides whether auditing is enabled on individual mailboxes, so setting AuditEnabled to False on one mailbox is ignored.",
           "The exception is Set-MailboxAuditBypassAssociation: Learn says it stops all mailbox actions by the specified users from being logged, including their delegate and admin actions on other mailboxes. List bypassed accounts with the script below.",
           "If auditing is off, turn it on in the Purview portal or with Set-AdminAuditLogConfig -UnifiedAuditLogIngestionEnabled $true. Learn says it can take up to 60 minutes to take effect and several hours before events are searchable."],
    "pit": ["Bypass is sometimes set for noisy service accounts and then forgotten. A bypassed account that is later compromised leaves no mailbox trail."],
    "code": [("Read-only checks (Exchange Online PowerShell)", r"""Connect-ExchangeOnline
Get-AdminAuditLogConfig | Format-List UnifiedAuditLogIngestionEnabled
Get-OrganizationConfig | Format-List AuditDisabled
Get-MailboxAuditBypassAssociation -ResultSize Unlimited |
  Where-Object { $_.AuditBypassEnabled } | Format-Table Name, AuditBypassEnabled""")],
    "rec": [], "src": S("en", "mbx"), "marker": "official"},
   {"t": "Make sure the right people can search, and that turning auditing off is noticed",
    "check": "The incident responders hold Audit Logs or View-Only Audit Logs, a test search returned results, and changes to the auditing setting raise an alert",
    "do": ["Learn: searching needs the Audit Logs or View-Only Audit Logs role in the Purview portal, and the same roles in the Exchange admin center for the audit cmdlets. Turning auditing on or off needs the Audit Logs role in Exchange Online (Compliance Management and Organization Management have it by default).",
           "Run a test search in Purview > Audit for a known recent action so you know the procedure before you need it.",
           "Learn says changes to the auditing status are themselves logged (operation Set-AdminAuditLogConfig, with the admin and IP address). Our recommendation: alert on that operation in Defender or your SIEM, because turning off the audit log is something an attacker with admin rights may try."],
    "pit": ["Give View-Only Audit Logs to investigators who do not administer Exchange. Audit Logs also allows turning auditing off."],
    "code": [("Find changes to the auditing setting (Exchange Online PowerShell, read-only)", r"""Search-UnifiedAuditLog -StartDate (Get-Date).AddDays(-90) -EndDate (Get-Date) -Operations Set-AdminAuditLogConfig |
  Select-Object CreationDate, UserIds, Operations""")],
    "rec": [], "src": S("search", "en"), "marker": "official"},
  ]},

 {"id": "retain", "title": "Match retention to how far back you need to look", "time": "half a day plus decisions", "deep": False,
  "goal": "You know how long each log type is kept for each group of users, and the gaps are closed with Audit Premium policies or an export.",
  "steps": [
   {"t": "Know the default retention and decide what you need",
    "check": "A short table lists retention for the unified audit log (Standard and Premium users) and Entra sign-in and audit logs, with the agreed target for each",
    "do": ["Audit (Standard): Learn says records are retained for 180 days (records generated before 17 October 2023 were kept 90 days).",
           "Audit (Premium): a default policy, which you cannot modify, keeps Exchange Online, SharePoint, OneDrive and Microsoft Entra records for one year for users with Office 365 or Microsoft 365 E5, Microsoft Purview Suite or the E5 eDiscovery and Audit add-on. Other records are kept 180 days unless a custom policy says otherwise.",
           "Entra ID's own logs: audit and sign-in logs are kept seven days on Free and 30 days with P1 or P2, according to Learn's retention table.",
           "Pick a target from your incident response and legal needs. Many attacks are discovered weeks or months after they start, so 30 days of sign-in logs is rarely enough on its own."],
    "pit": ["Retention follows the licence of the user who performed the activity, not of the admin who searches. A guest or unlicensed service account gets the shorter default."],
    "rec": [], "src": S("ov", "ret", "entraret"), "marker": "official"},
   {"t": "Create custom audit retention policies where it matters (Audit Premium)",
    "check": "Custom audit log retention policies exist for the record types and users that need more than the default, and their priorities are documented",
    "do": ["Learn: you need the Organization Configuration role in the Purview portal; an organization can have up to 50 audit log retention policies; custom policies take priority over the default policy.",
           "To keep audit logs longer than 180 days (up to one year), the user who generates the record must have an E5-level licence as listed by Learn. Ten-year retention needs a per-user add-on, and Learn says it is not retroactive.",
           "If the user lacks the licence for the chosen duration, Learn says data is kept according to the highest-priority policy that their licence allows."],
    "pit": ["A policy created today does not extend records that have already expired. Decide before the incident."],
    "rec": [], "src": S("ret", "ov"), "marker": "official"},
   {"t": "Export Entra sign-in and audit logs",
    "check": "An Entra diagnostic setting sends at least SignInLogs and AuditLogs to a Log Analytics workspace (or storage or a SIEM) with retention that meets your target",
    "do": ["Learn: Entra ID > Monitoring & health > Diagnostic settings > Add diagnostic setting, choose the log categories and send them to a Log Analytics workspace. You need at least the Security Administrator role, an Azure subscription and a workspace.",
           "Learn notes that integrating Entra logs with Azure Monitor also enables the Microsoft Entra data connector in Microsoft Sentinel.",
           "Learn's retention article mentions Audit (Premium) as an alternative way to keep Entra audit logs beyond the default for E5-licensed organisations."],
    "pit": ["Workspace retention and cost are set on the workspace, not in Entra. Check them, or the export keeps logs for the workspace default only."],
    "rec": [], "src": S("diag", "entraret"), "marker": "official"},
  ]},

 {"id": "use", "title": "Be able to pull the records during an incident", "time": "1 hour practice", "deep": False,
  "goal": "The team has practised a large export and knows the limits of the tools.",
  "steps": [
   {"t": "Practise a large export with Search-UnifiedAuditLog",
    "check": "Someone has run Microsoft's export script for a 30-day window and opened the CSV",
    "do": ["Learn provides a PowerShell script that uses Search-UnifiedAuditLog with SessionCommand ReturnLargeSet, retrieves up to 50,000 records each time the cmdlet runs and exports them to CSV. Use it for long date ranges in large organisations.",
           "The Purview Audit search in the portal is fine for targeted searches; practise both so nobody learns the limits during an incident.",
           "Store exports from a real incident in a protected location; the audit log itself does not keep them forever."],
    "pit": ["Audit search results are not instant after an event. Do not conclude that something did not happen because a search an hour later found nothing."],
    "rec": [], "src": S("sul", "search"), "marker": "official"},
  ]},
]
