"""Technical guide DRAFT: Microsoft Defender for Office 365 with preset security policies, Safe Links and Safe Attachments.
Procedures were checked against Microsoft Learn (preset security policies, recommended settings, Safe Links, Safe Attachments, Safe Attachments for SharePoint/OneDrive/Teams, configuration analyzer, Defender for Office 365 overview) on 14 December 2026, linked per step; nothing was lab-tested.
Security content describes what is exposed and how to protect it; it never describes how to exploit anything.
Text in backticks renders as <code>. 'rec' = recipe ids, 'tools' = /tools/ ids, 'guides' = other guide slugs."""

SLUG = "defender-office-365-preset-policies-safe-links-attachments"
TIER = "technical"
PUBLISHED = "2026-12-14"  # draft date; set real publish date on approval
VERIFIED = "2026-12-14"
TITLE = "Defender for Office 365: preset security policies, Safe Links and Safe Attachments done right"
SHORT = "Defender for Office 365 presets"
DESC = ("Use Microsoft's Standard and Strict preset security policies instead of hand-built threat policies, understand what Built-in protection already gives you, "
        "close the gaps in Safe Links (internal mail, Teams, Office apps) and Safe Attachments (email, SharePoint, OneDrive and Teams), "
        "and keep the configuration from drifting with the configuration analyzer. Documentation verified; not lab-tested.")
BADGE = "documentation verified against Microsoft Learn; not lab-tested"
SRC_LABEL = "Primary sources"
TAGS = ("defender-for-office-365", "exchange-online", "email-security", "safe-links", "safe-attachments", "teams")
RELATED = ("m365-email-authentication-spf-dkim-dmarc", "exchange-online-mta-sts-tls-rpt-bimi", "smtp-auth-basic-retirement")
HASHTAGS = ("DefenderForOffice365", "ExchangeOnline", "EmailSecurity")
TIME_NOTE = ("Time estimates are our planning figures, not Microsoft numbers. The technical change is quick; the time goes to agreeing who is a priority user and watching quarantine for a week.")
CTA_FIRST = "Start with the current state →"

NOTICE = {"title": "What is not verified",
          "text": ("Nothing on this page has been lab-tested by Tenant Recipes; procedures were checked against the linked Microsoft Learn pages on 14 December 2026. "
                   "Applying Standard to all users and Strict to a priority group is our recommendation based on Microsoft's description of the two profiles; Microsoft does not require it. "
                   "Feature availability depends on your license (built-in protection, Defender for Office 365 Plan 1 or Plan 2); check the Defender for Office 365 overview for your plan. "
                   "Recommended values in Microsoft's settings tables change over time; the configuration analyzer shows the current Standard and Strict values for your tenant.")}

INTRO = [
    "Most tenants with Defender for Office 365 have threat policies that someone built by hand years ago, with exceptions nobody remembers. Microsoft's preset security policies replace that with two profiles, Standard and Strict, that use Microsoft's recommended settings. The threat policies inside them cannot be edited, so they do not drift the way hand-built policies do.",
    "Learn explains that Built-in protection is assigned to all recipients by default and gives Safe Links and Safe Attachments protection to everyone not covered by Standard, Strict or a custom policy. That is a floor, not a target: for example, Built-in protection does not apply Safe Links to mail sent inside the organization, while Standard and Strict do.",
    "This guide moves a tenant from 'whatever is configured' to Standard for everyone, Strict for the people attackers target most, Safe Attachments for SharePoint, OneDrive and Teams with infected downloads blocked, and a monthly drift check.",
]

NAMING = ("Scope: Exchange Online organizations with Microsoft Defender for Office 365 Plan 1 or Plan 2. Email authentication (SPF, DKIM, DMARC) is a separate guide. "
          "Tenant Recipes is not affiliated with Microsoft.")


def S(*keys):
    return [L[k] for k in keys]


ML = "https://learn.microsoft.com/en-us/defender-office-365/"
L = {
    "mdo": ("Microsoft Defender for Office 365 overview (Plan 1 vs Plan 2)", ML + "mdo-about"),
    "preset": ("Preset security policies in EOP and Microsoft Defender for Office 365", ML + "preset-security-policies"),
    "rec": ("Recommended settings for EOP and Microsoft Defender for Office 365 security", ML + "recommended-settings-for-eop-and-office365"),
    "sl": ("Safe Links in Microsoft Defender for Office 365", ML + "safe-links-about"),
    "sa": ("Safe Attachments in Microsoft Defender for Office 365", ML + "safe-attachments-about"),
    "saspo": ("Safe Attachments for SharePoint, OneDrive, and Microsoft Teams", ML + "safe-attachments-for-spo-odfb-teams-about"),
    "saconf": ("Turn on Safe Attachments for SharePoint, OneDrive, and Microsoft Teams", ML + "safe-attachments-for-spo-odfb-teams-configure"),
    "ca": ("Configuration analyzer for threat policies", ML + "configuration-analyzer-for-security-policies"),
}

PHASES = [
 {"id": "baseline", "title": "Know what is already protecting you", "time": "half a day", "deep": False,
  "goal": "You know your license level, which preset policies are on, which custom policies exist, and how precedence decides which one a user actually gets.",
  "steps": [
   {"t": "Read the current state: license, presets and precedence",
    "check": "You can say for any user which policy applies: Strict, Standard, a custom policy or Built-in protection",
    "do": ["Learn's precedence when a recipient is in several policies: 1) Strict preset, 2) Standard preset, 3) Defender for Office 365 evaluation policies, 4) custom policies by priority, 5) Built-in protection for Safe Links and Safe Attachments and the default anti-malware, anti-spam and anti-phishing policies.",
           "So a user in Standard gets Standard's anti-spam settings even if a custom anti-spam policy also names them. Custom policies only matter for users outside the presets.",
           "Built-in protection is assigned to all recipients unless you configure exceptions. Standard and Strict are assigned to no one until you turn them on.",
           "Check your plan: Plan 1 adds impersonation protection, Safe Attachments, Safe Links and more; Plan 2 adds Threat Explorer, attack simulation training, priority account protection and automated investigation and response."],
    "pit": ["Exceptions to Built-in protection remove Safe Links and Safe Attachments from those users entirely unless another policy covers them."],
    "code": [("Show the state of the preset policy rules (read-only, Exchange Online PowerShell)", r"""Connect-ExchangeOnline
Get-EOPProtectionPolicyRule | Format-Table Name, State, Priority
Get-ATPProtectionPolicyRule | Format-Table Name, State, Priority
Get-SafeLinksPolicy | Format-Table Name, EnableSafeLinksForEmail, EnableForInternalSenders, EnableSafeLinksForTeams
Get-SafeAttachmentPolicy | Format-Table Name, Enable, Action""")],
    "rec": [], "src": S("preset", "mdo"), "marker": "official"},
   {"t": "Run the configuration analyzer before you change anything",
    "check": "You have a list of settings that are weaker than Standard or Strict, saved as the before-state",
    "do": ["The configuration analyzer in the Defender portal finds threat policies whose settings are less secure than the Standard and Strict profiles and lets you fix them.",
           "Save the Standard and Strict recommendation tabs as your before-state. You will use the same view as a monthly check later."],
    "pit": ["Learn notes that the drift analysis tab needs unified auditing to be enabled."],
    "rec": [], "src": S("ca"), "marker": "official"},
  ]},

 {"id": "presets", "title": "Standard for everyone, Strict for priority users", "time": "1 day plus a week of monitoring", "deep": False,
  "goal": "All recipients are in Standard or Strict, priority users are in Strict with impersonation protection, and nobody falls through to Built-in protection by accident.",
  "steps": [
   {"t": "Turn on Standard and Strict with unambiguous groups",
    "check": "Standard covers all recipients (or all accepted domains) except the Strict group, Strict covers a named group of priority users, and the assignments use groups that do not overlap",
    "do": ["Defender portal > Email & collaboration > Policies & rules > Threat policies > Preset security policies (direct link security.microsoft.com/presetSecurityPolicies). Turn on Standard and Strict and assign recipients.",
           "Learn describes Strict as a more aggressive profile for selected users (high value targets or priority users) and Standard as a baseline suitable for most users. Many settings are the same; Strict tends to quarantine more spam and bulk mail.",
           "Learn recommends unambiguous groups or recipient lists so each user is clearly in one policy. Because Strict wins over Standard, a user in both gets Strict.",
           "Permissions: Organization Management or Security Administrator role group in Exchange Online, or the Defender XDR unified RBAC Core Security settings (manage) permission."],
    "pit": ["You cannot modify the individual threat policies inside the presets. Learn warns not to create, modify or remove them in PowerShell; turn the preset on in the portal the first time. If a group needs different settings, keep it out of the presets and give it a custom policy.",
            "Watch quarantine and user reports for a week after the switch, especially for the Strict group."],
    "rec": [], "src": S("preset"), "marker": "official"},
   {"t": "Add impersonation protection for the people attackers pretend to be",
    "check": "The Standard or Strict preset lists the executives, finance contacts and key partners to protect from user impersonation, and your own domains are protected from domain impersonation",
    "do": ["In the preset's impersonation step, add internal and external senders to flag when impersonated. Learn: up to 350 users can be specified for user impersonation protection in Standard or Strict.",
           "All recipients automatically get impersonation protection from mailbox intelligence in the presets.",
           "Plan 2 also has priority account protection; tag the same people as priority accounts so they stand out in reports and investigations."],
    "pit": ["Learn: user impersonation protection does not work if the sender and recipient have previously communicated by email. It catches unknown look-alike senders, not compromised known contacts."],
    "rec": [], "src": S("preset", "mdo"), "marker": "official"},
  ]},

 {"id": "links-files", "title": "Safe Links and Safe Attachments: close the gaps", "time": "half a day", "deep": False,
  "goal": "Links in internal mail, Teams and Office apps are checked at click time, malicious attachments are blocked, and malicious files in SharePoint, OneDrive and Teams cannot be downloaded.",
  "steps": [
   {"t": "Know what Safe Links and Safe Attachments do in each profile",
    "check": "Everyone is covered by Safe Links for email (including internal senders), Teams and Office apps, and by Safe Attachments with the Block action",
    "do": ["Microsoft's recommended settings table: Built-in protection does not apply Safe Links to email sent within the organization (EnableForInternalSenders false); Standard and Strict do. This is one reason to move users from Built-in protection to Standard.",
           "Safe Links in Teams checks URLs at time of click in chats, group chats, channels and tabs when the user is in an active Safe Links policy with Teams protection on. Built-in, Standard and Strict all turn it on.",
           "Safe Attachments: Built-in protection, Standard and Strict all use Block, which quarantines detected messages so that only admins can review or release them by default (quarantine policy AdminOnlyAccessPolicy).",
           "Entries in a policy's 'Do not rewrite the following URLs' list are not scanned or wrapped during mail flow, though they might still be blocked at click time. Keep the list short and reviewed."],
    "pit": ["A new custom Safe Attachments policy has the unknown malware response off by default (Enable false) according to Microsoft's table. If you must use custom policies, set it explicitly.",
            "The 'Do not rewrite' default differs between portal and PowerShell for new custom Safe Links policies, per Microsoft's table. Check new policies after creating them."],
    "rec": [], "src": S("rec", "sl", "sa"), "marker": "official"},
   {"t": "Protect files in SharePoint, OneDrive and Teams",
    "check": "Get-AtpPolicyForO365 shows EnableATPForSPOTeamsODB True, Get-SPOTenant shows DisallowInfectedFileDownload True, and an alert policy notifies admins about detected files",
    "do": ["Safe Attachments for SharePoint, OneDrive and Microsoft Teams detonates files in a virtual environment and locks malicious ones so people cannot open, copy, move or share them. Built-in protection turns it on (EnableATPForSPOTeamsODB); before Built-in protection the default was off.",
           "By default people can still download a blocked file. Learn's recommended step 2 blocks that with SharePoint Online PowerShell; the setting affects users and admins, and people can still delete the file.",
           "Learn's recommended step 3: create an alert policy in the Defender portal so admins are notified when files are detected."],
    "pit": ["Learn: Defender for Office 365 does not scan every file in SharePoint, OneDrive or Teams by design. It scans asynchronously based on sharing, guest activity and threat signals. It is one layer, not a full file scan.",
            "Blocked-file indicators show only in the modern SharePoint experience."],
    "code": [("Turn on and verify (Exchange Online and SharePoint Online PowerShell)", r"""# Exchange Online PowerShell
Set-AtpPolicyForO365 -EnableATPForSPOTeamsODB $true
Get-AtpPolicyForO365 | Format-List EnableATPForSPOTeamsODB
# SharePoint Online PowerShell
Set-SPOTenant -DisallowInfectedFileDownload $true
Get-SPOTenant | Format-List DisallowInfectedFileDownload""")],
    "rec": [], "src": S("saspo", "saconf", "rec"), "marker": "official"},
  ]},

 {"id": "keep", "title": "Keep it from drifting", "time": "1 hour per month", "deep": False,
  "goal": "Changes to threat policies are visible, weaker-than-recommended settings are fixed, and custom exceptions have owners.",
  "steps": [
   {"t": "Monthly configuration analyzer and drift review",
    "check": "Once a month someone reviews the configuration analyzer and its drift history, fixes or documents each deviation, and re-checks the Do not rewrite lists and Built-in protection exceptions",
    "do": ["The configuration analyzer's drift tab shows when a threat policy changed, who changed it, the setting and how it compares with Standard or Strict.",
           "Compare against the before-state you saved in phase 1. Every remaining custom policy and exception should have an owner and a reason.",
           "Re-check the presets' impersonation lists after organisational changes."],
    "pit": ["This review is our recommendation, not a Microsoft requirement. The tooling is official; the cadence is ours."],
    "rec": [], "src": S("ca"), "marker": "practical"},
  ]},
]
