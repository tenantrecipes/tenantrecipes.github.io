"""Technical guide DRAFT: Microsoft Purview DLP for Exchange Online and Microsoft Teams, from simulation mode to blocking.
Procedures were checked against Microsoft Learn (Learn about DLP, create and deploy a DLP policy, simulation mode, DLP for Microsoft Teams, DLP policy reference, policy tips reference, DLP alerts) on 14 December 2026, linked per step; nothing was lab-tested.
Security content describes what is exposed and how to protect it; it never describes how to exploit anything.
Text in backticks renders as <code>. 'rec' = recipe ids, 'tools' = /tools/ ids, 'guides' = other guide slugs."""

SLUG = "purview-dlp-exchange-teams-simulation-to-block"
TIER = "technical"
PUBLISHED = "2026-12-14"  # draft date; set real publish date on approval
VERIFIED = "2026-12-14"
TITLE = "Purview DLP for Exchange and Teams: from simulation mode to blocking without breaking work"
SHORT = "Purview DLP: simulate to block"
DESC = ("Roll out Microsoft Purview data loss prevention for Exchange Online email and Microsoft Teams chats and channels the way Microsoft describes: licensing and roles, "
        "a narrow first policy, simulation mode, policy tips for a pilot group, then blocking with or without user override, alerts and a tuning loop. Documentation verified; not lab-tested.")
BADGE = "documentation verified against Microsoft Learn; not lab-tested"
SRC_LABEL = "Primary sources"
TAGS = ("purview", "dlp", "exchange-online", "teams", "data-protection", "compliance")
RELATED = ("secure-copilot-rollout", "microsoft-365-audit-log-incident-ready", "entra-guest-access-cross-tenant-settings")
HASHTAGS = ("MicrosoftPurview", "DLP", "MicrosoftTeams")
TIME_NOTE = ("Time estimates are our planning figures, not Microsoft numbers. Simulation runs up to 15 days; plan at least one full simulation and a pilot before blocking.")
CTA_FIRST = "Start with prerequisites →"

NOTICE = {"title": "What is not verified",
          "text": ("Nothing on this page has been lab-tested by Tenant Recipes; procedures were checked against the linked Microsoft Learn pages on 14 December 2026. "
                   "Which sensitive information types, instance counts and confidence levels to use is your decision; the examples here are ours. "
                   "Licensing for Teams DLP and aggregated alerts is quoted from Learn and changes over time; check Microsoft's licensing guidance before planning. "
                   "The read-only PowerShell listing shows policy properties as we expect them in Security & Compliance PowerShell; we have not run it in a tenant. "
                   "Endpoint DLP, SharePoint and OneDrive policies and Copilot DLP are out of scope.")}

INTRO = [
    "DLP policies that block on day one generate angry tickets and are quietly switched off. DLP policies that only audit forever protect nothing. Microsoft's own deployment process sits in between: keep the policy off for review, run it in simulation mode, show policy tips to a pilot, then turn it on.",
    "Simulation mode runs a policy as if it were enforced, without enforcing it, and reports matches and alerts in a separate dashboard. Learn says simulations run for up to 15 days, and for Exchange and Teams only items that are new during the simulation are evaluated.",
    "This guide applies that process to the two places where most accidental sharing happens day to day: email and Teams messages.",
]

NAMING = ("Scope: Microsoft Purview DLP policies for the Exchange Online and Microsoft Teams locations. "
          "Tenant Recipes is not affiliated with Microsoft.")


def S(*keys):
    return [L[k] for k in keys]


P = "https://learn.microsoft.com/en-us/purview/"
L = {
    "about": ("Learn about data loss prevention", P + "dlp-learn-about-dlp"),
    "deploy": ("Create and deploy a data loss prevention policy", P + "dlp-create-deploy-policy"),
    "sim": ("Learn about DLP simulation mode", P + "dlp-simulation-mode-learn"),
    "teams": ("Data loss prevention and Microsoft Teams", P + "dlp-microsoft-teams"),
    "ref": ("Data loss prevention policy reference", P + "dlp-policy-reference"),
    "tips": ("DLP policy tips reference", P + "dlp-policy-tips-reference"),
    "alerts": ("Get started with DLP alerts", P + "dlp-alerts-get-started"),
}

PHASES = [
 {"id": "prepare", "title": "Prepare: licences, roles and the first policy", "time": "1–2 days", "deep": False,
  "goal": "You know which locations your licences cover, who may manage DLP, what the default policies already do, and what the first policy must protect.",
  "steps": [
   {"t": "Check licences, roles and existing policies",
    "check": "Licences for Exchange and (if wanted) Teams chat DLP are confirmed, DLP admins are in an appropriate role group, and existing and default DLP policies are listed",
    "do": ["Learn: Office 365 and Microsoft 365 E3 include DLP for SharePoint, OneDrive and Exchange, including files shared through Teams (they live in SharePoint and OneDrive). DLP for Teams chat and channel messages requires an E5-level licence (for example Office 365 E5 or Microsoft 365 E5, or the E5 Compliance or Information Protection and Governance add-ons).",
           "Role groups that can create and deploy policies include Compliance administrator, Compliance data administrator, Information Protection, Information Protection Admin and Security administrator. Use the granular DLP Compliance Management role where possible.",
           "Default policies: Learn describes a default Office 365 DLP policy that detects credit card numbers in externally shared documents and emails, and a default Teams policy that tracks credit card numbers shared internally and externally. Know what they do before you add your own."],
    "pit": ["When an item matches several rules or policies, Learn says the most restrictive action applies, and 'no override' wins over 'allow override'. A forgotten old policy can block what your new policy only warns about."],
    "code": [("List DLP policies and their locations (read-only, Security & Compliance PowerShell)", r"""Connect-IPPSSession
Get-DlpCompliancePolicy | Format-Table Name, Mode, Enabled, Priority
Get-DlpCompliancePolicy | Select-Object Name, ExchangeLocation, TeamsLocation""")],
    "rec": [], "src": S("teams", "deploy", "ref"), "marker": "official"},
   {"t": "Design a narrow first policy",
    "check": "The first policy targets one clear business risk (for example national ID or card numbers sent outside the organization) with defined sensitive information types, instance count and actions",
    "do": ["Learn's policy model: conditions (for example content contains sensitive information types, content is shared with people outside the organization), actions (restrict or encrypt), user notifications (policy tips), user overrides, incident reports and alerts.",
           "Start with external sharing, where the business case is clearest. Learn's recommended structure for external access in Teams: content contains selected sensitive information types and is shared with people outside the organization; action 'Block only people outside your organization'; notify users with a policy tip.",
           "Teams scope matters: Learn's table shows that a policy scoped to individual user accounts protects 1:1 and group chats but not channel messages; scope to groups to cover standard, private and shared channels."],
    "pit": ["Low instance counts on common information types generate noise. Learn notes that duplicate information across attachments in one email counts once toward the unique instance count."],
    "rec": [], "src": S("ref", "teams"), "marker": "official"},
  ]},

 {"id": "simulate", "title": "Simulate, tune and pilot with policy tips", "time": "2–4 weeks", "deep": False,
  "goal": "The policy has run a full simulation, false positives are tuned out, and a pilot group has seen policy tips without blocking.",
  "steps": [
   {"t": "Run the policy in simulation mode and tune it",
    "check": "A simulation has completed, the Items for review tab has been read, and the policy was adjusted to remove the main false positives",
    "do": ["Learn's deployment steps: create the policy with state 'Keep it off' and review with stakeholders, then switch to 'Run the policy in simulation mode'.",
           "Learn: simulations run for up to 15 days; for Exchange and Teams only items new during the simulation are evaluated; simulation data is kept for 30 days.",
           "The simulation has three views: Simulation overview, Items for review (matched items with metadata) and Alerts. Simulation alerts appear only there, not in the DLP alerts console or the Defender portal.",
           "To change a policy already in production, Learn suggests copying it (v2), running the copy in simulation, and switching only when the results are right."],
    "pit": ["Because simulation alerts do not reach the Defender portal, your SOC will not see them. Tell them when simulation ends and real alerts begin."],
    "rec": [], "src": S("sim", "deploy"), "marker": "official"},
   {"t": "Show policy tips to a pilot group",
    "check": "The policy runs in 'simulation mode and show policy tips' for a pilot group, users understand the tips, and feedback has been handled",
    "do": ["Learn's step 4: change the state to 'Run the policy in simulation mode and show policy tips' and narrow the scope to a pilot group with includes and excludes.",
           "Policy tips appear in Outlook clients and in Teams; Learn's policy tips reference lists which conditions each Outlook client supports. Check that your users' Outlook versions show tips for your conditions.",
           "Learn notes that Teams DLP does not send notification emails to users the way Exchange, SharePoint and OneDrive DLP do; users see message flags instead. Write the tip text accordingly.",
           "Learn recommends building a group of super users during the pilot to help others later."],
    "pit": ["A tip that only says 'blocked by policy' generates tickets. Say what was detected and what the user should do instead."],
    "rec": [], "src": S("deploy", "tips", "teams"), "marker": "official"},
  ]},

 {"id": "enforce", "title": "Enforce, alert and keep tuning", "time": "ongoing", "deep": False,
  "goal": "The policy blocks what it should, alerts reach the people who handle them, and changes go through simulation first.",
  "steps": [
   {"t": "Turn the policy on, with or without override",
    "check": "The policy state is 'Turn it on right away', the restrict action and override choice are documented per rule, and alerts are configured",
    "do": ["Learn's final step: change the state to 'Turn it on right away', then monitor DLP alerts and activity explorer.",
           "Decide per rule whether users may override a block (with justification) or not. Use override where false positives are still possible and business impact is high; Learn's precedence means a stricter rule without override still wins.",
           "In Teams, Learn describes that a blocked message shows 'Your message has been blocked' to the sender and hides the preview for recipients.",
           "Alerts: single-event alerts are available to all organizations with a DLP subscription; aggregated (threshold) alerts need E5/A5/G5 or specific add-ons according to Learn."],
    "pit": ["Incident report emails for Teams come from no-reply@teams.mail.microsoft.com per Learn. Make sure your mail flow lets them through."],
    "rec": [], "src": S("deploy", "ref", "teams", "alerts"), "marker": "official"},
   {"t": "Keep a tuning loop",
    "check": "Each month someone reviews DLP alerts, overrides and false-positive reports, and every policy change is tested in simulation before production",
    "do": ["Review overrides and their justifications: frequent overrides on one rule mean the rule is wrong or the business process needs a sanctioned channel.",
           "Use simulation mode for every change, as Learn recommends for tuning at any time.",
           "Add the next risk (another information type or label) only after the first policy is stable."],
    "pit": ["This monthly cadence is our recommendation, not Microsoft's."],
    "rec": [], "src": S("sim", "alerts"), "marker": "practical"},
  ]},
]
