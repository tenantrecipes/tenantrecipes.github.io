"""Technical guide DRAFT: Exchange Online outbound spam policy and external auto-forwarding control, so a compromised mailbox is contained quickly.
Procedures were checked against Microsoft Learn (outbound spam protection, configure outbound spam policies, control automatic external email forwarding, restricted users, remote domains, alert policies, responding to a compromised email account) on 14 December 2026, linked per step; nothing was lab-tested.
Security content describes what is exposed and how to protect it; it never describes how to exploit anything.
Text in backticks renders as <code>. 'rec' = recipe ids, 'tools' = /tools/ ids, 'guides' = other guide slugs."""

SLUG = "exchange-online-outbound-spam-auto-forwarding"
TIER = "technical"
PUBLISHED = "2026-12-14"  # draft date; set real publish date on approval
VERIFIED = "2026-12-14"
TITLE = "Exchange Online outbound spam and external forwarding: contain a compromised mailbox fast"
SHORT = "Outbound spam and auto-forwarding"
DESC = ("Set the outbound spam policy so it does what you expect: turn off automatic external forwarding explicitly instead of 'Automatic - System-controlled', allow exceptions only for named mailboxes, "
        "set sending limits and the restriction action, route the 'User restricted from sending email' alert to people who act on it, find existing forwarding, and know the response steps for a restricted user. "
        "Documentation verified; not lab-tested.")
BADGE = "documentation verified against Microsoft Learn; not lab-tested"
SRC_LABEL = "Primary sources"
TAGS = ("exchange-online", "email-security", "outbound-spam", "forwarding", "incident-response")
RELATED = ("defender-office-365-preset-policies-safe-links-attachments", "microsoft-365-audit-log-incident-ready", "smtp-auth-basic-retirement")
HASHTAGS = ("ExchangeOnline", "EmailSecurity", "IncidentResponse")
TIME_NOTE = ("Time estimates are our planning figures, not Microsoft numbers. Finding and approving legitimate forwarding is the slow part.")
CTA_FIRST = "Start with the current policy →"

NOTICE = {"title": "What is not verified",
          "text": ("Nothing on this page has been lab-tested by Tenant Recipes; procedures were checked against the linked Microsoft Learn pages on 14 December 2026. "
                   "The PowerShell property AutoForwardingMode (values Automatic, On, Off) was checked against the Set-HostedOutboundSpamFilterPolicy cmdlet reference on 14 December 2026; the configure page describes the same setting only by its portal name, Automatic forwarding rules. "
                   "Sending limit values are your choice; Learn documents the range (0 to 10000, 0 = service defaults) but not recommended numbers. "
                   "Microsoft's own thresholds for blocking accounts that send too much spam are undisclosed according to Learn.")}

INTRO = [
    "Two things often happen after a mailbox is compromised: an inbox rule quietly forwards mail outside the organization, and the account starts sending phishing to everyone in its address book. The outbound spam policy in Exchange Online controls both, but its defaults are less clear than they look.",
    "Learn explains that the automatic forwarding default, 'Automatic - System-controlled', has meant Off for new organizations since 2021 but can still mean On for older tenants that were using it, and recommends choosing On or Off explicitly. Sending limits and the action when a user hits them decide whether a compromised account is stopped for a day or until an admin looks at it.",
]

NAMING = ("Scope: Exchange Online outbound spam filter policies, remote domains and the related alert policies. Inbound protection is covered in our Defender for Office 365 guide. "
          "Tenant Recipes is not affiliated with Microsoft.")


def S(*keys):
    return [L[k] for k in keys]


M = "https://learn.microsoft.com/en-us/defender-office-365/"
L = {
    "about": ("Outbound spam protection", M + "outbound-spam-protection-about"),
    "cfg": ("Configure outbound spam policies", M + "outbound-spam-policies-configure"),
    "fwd": ("Control automatic external email forwarding", M + "outbound-spam-policies-external-email-forwarding"),
    "restr": ("Remove blocked users from the Restricted entities page", M + "outbound-spam-restore-restricted-users"),
    "cmdlet": ("Set-HostedOutboundSpamFilterPolicy (Exchange Online PowerShell reference)", "https://learn.microsoft.com/en-us/powershell/module/exchange/set-hostedoutboundspamfilterpolicy"),
    "remote": ("Remote domains in Exchange Online", "https://learn.microsoft.com/en-us/exchange/mail-flow-best-practices/remote-domains/remote-domains"),
    "alerts": ("Alert policies in the Microsoft Defender portal", "https://learn.microsoft.com/en-us/defender-xdr/alert-policies"),
    "comp": ("Respond to a compromised email account", M + "responding-to-a-compromised-email-account"),
}

PHASES = [
 {"id": "forwarding", "title": "External forwarding: explicit Off, named exceptions", "time": "1–2 days", "deep": False,
  "goal": "Automatic external forwarding is Off in the default outbound policy, legitimate forwarding is allowed only for named mailboxes, and you know who forwards today.",
  "steps": [
   {"t": "Find who forwards today",
    "check": "The Auto forwarded messages report and a mailbox forwarding export show every mailbox that forwards externally, each with an owner who has confirmed it is needed",
    "do": ["Protects against: mail silently leaving through inbox rules or mailbox forwarding set by an attacker.",
           "Learn: the Auto forwarded messages report shows cloud users forwarding to external recipients. On-premises users forwarding through Microsoft 365 need a mail flow rule to track them.",
           "Learn lists the two kinds of automatic forwarding: inbox rules (by users, or by an attacker) and mailbox (SMTP) forwarding set by admins."],
    "pit": ["Forwarding to a personal address is common and often 'approved' informally. Decide the policy before you contact users."],
    "code": [("Read the outbound policy and list mailbox forwarding (read-only, Exchange Online PowerShell)", r"""Connect-ExchangeOnline
Get-HostedOutboundSpamFilterPolicy | Format-Table Name, AutoForwardingMode, RecipientLimitExternalPerHour, RecipientLimitInternalPerHour, RecipientLimitPerDay, ActionWhenThresholdReached
Get-Mailbox -ResultSize Unlimited -Filter 'ForwardingSmtpAddress -ne $null -or ForwardingAddress -ne $null' |
  Select-Object UserPrincipalName, ForwardingSmtpAddress, ForwardingAddress, DeliverToMailboxAndForward""")],
    "rec": [], "src": S("fwd", "cmdlet"), "marker": "official"},
   {"t": "Set automatic forwarding to Off, with a custom policy for exceptions",
    "check": "The default outbound spam policy has Automatic forwarding rules = Off - Forwarding is disabled, and a higher-priority custom policy with On applies only to the approved mailboxes",
    "do": ["Learn's three values: Automatic - System-controlled (default, behaviour differs by organization), On - Forwarding is enabled, Off - Forwarding is disabled. Learn recommends configuring On or Off instead of Automatic.",
           "With Off, Learn says inbox rules and mailbox forwarding that redirect to external addresses are disabled, and senders get a non-delivery report. Internal forwarding is not affected.",
           "Learn: when one control allows forwarding and another blocks it (outbound spam policy, remote domains, mail flow rules), the block typically wins. Keep the outbound spam policy as the main control and avoid contradicting settings in remote domains."],
    "pit": ["Turning forwarding Off breaks legitimate forwarding the same minute. Create the exception policy first, then change the default."],
    "rec": [], "src": S("fwd", "cfg", "remote"), "marker": "official"},
  ]},

 {"id": "limits", "title": "Sending limits, restriction and alerts", "time": "half a day", "deep": False,
  "goal": "Sending limits fit normal use, a user who exceeds them is blocked until an admin reviews, and the alerts reach a monitored mailbox.",
  "steps": [
   {"t": "Choose limits and the restriction action",
    "check": "External, internal and daily recipient limits are set deliberately (or left at service defaults by decision), and 'Restriction placed on users who reach the message limit' is set to the agreed action",
    "do": ["Learn's settings: external message limit (recipients per hour), internal message limit (per hour) and daily message limit; valid values 0 to 10000, where 0 means the service defaults.",
           "Restriction actions: 'Restrict the user from sending mail until the following day' (default, based on UTC), 'Restrict the user from sending mail' (user goes to Restricted entities until an admin removes them) or 'No action, alert only'.",
           "Our suggestion: use 'Restrict the user from sending mail' so a compromised account stays blocked until someone has checked it, if your team can respond within business hours.",
           "Microsoft also blocks accounts that send too much spam at an undisclosed limit, and sends spam through a separate high-risk delivery pool, according to Learn."],
    "pit": ["Shared mailboxes for newsletters or notifications may hit limits. Learn's outbound protection page has recommendations for mass mailings; use a dedicated service instead of a user mailbox."],
    "rec": [], "src": S("cfg", "about"), "marker": "official"},
   {"t": "Route the default alerts to people who act",
    "check": "The alert policies 'User restricted from sending email', 'Email sending limit exceeded' and 'Suspicious email sending patterns detected' notify the SOC or a monitored shared mailbox, not only Global Administrators",
    "do": ["Learn: these default alert policies email the TenantAdmins group (Global Administrators) by default. Add the recipients who handle incidents.",
           "The outbound policy's own 'notify these users' setting is described by Learn as now redundant with the alert policy."],
    "pit": ["If Global Administrators are few and use PIM, alert emails to them may not be read quickly. Route alerts to an operational mailbox."],
    "rec": [], "guides": ["entra-pim-admin-roles-just-in-time"], "src": S("about", "alerts", "cfg"), "marker": "official"},
  ]},

 {"id": "respond", "title": "When a user is restricted", "time": "per incident", "deep": False,
  "goal": "The team treats a restricted user as a likely compromise and follows Microsoft's response steps before releasing the account.",
  "steps": [
   {"t": "Investigate, then release",
    "check": "Before removing a user from Restricted entities, the account was secured following Microsoft's compromised-account steps and inbox rules and forwarders were reviewed",
    "do": ["Learn: a restricted user can still receive mail; sending returns an NDR with error 5.1.8; the user appears on the Restricted entities page in the Defender portal.",
           "Follow Learn's response steps for a compromised account: disable the account (preferred) or reset the password, revoke user access, review registered MFA methods, review app consents, review admin roles and review mail forwarders.",
           "Only then remove the user from Restricted entities. Learn notes that a user removed by an admin is not restricted again the same day."],
    "pit": ["Releasing a user because 'they need to send' before checking inbox rules lets the attacker continue. Treat release as the last step."],
    "rec": [], "guides": ["entra-app-consent-governance", "microsoft-365-audit-log-incident-ready"], "src": S("restr", "comp", "cfg"), "marker": "official"},
  ]},
]
