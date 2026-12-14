"""Technical guide DRAFT: Entra ID app consent governance: user consent settings, admin consent workflow, permission classifications and reviewing existing grants.
Procedures were checked against Microsoft Learn (user consent settings, admin consent workflow, permission classifications, risk-based step-up consent, reviewing app permissions, detecting and remediating illicit consent grants) on 14 December 2026, linked per step; nothing was lab-tested.
Security content describes what is exposed and how to protect it; it never describes how to exploit anything.
Text in backticks renders as <code>. 'rec' = recipe ids, 'tools' = /tools/ ids, 'guides' = other guide slugs."""

SLUG = "entra-app-consent-governance"
TIER = "technical"
PUBLISHED = "2026-12-14"  # draft date; set real publish date on approval
VERIFIED = "2026-12-14"
TITLE = "App consent in Entra ID: stop consent phishing with user consent settings and an admin consent workflow"
SHORT = "Entra app consent governance"
DESC = ("Limit what users can grant to third-party apps in Microsoft Entra ID: choose a user consent setting (verified publishers and low-impact permissions, or off), "
        "classify low-impact permissions, turn on the admin consent workflow so people can ask instead of being blocked, "
        "then inventory and clean up the consent grants that already exist and review them regularly. Documentation verified; not lab-tested.")
BADGE = "documentation verified against Microsoft Learn; not lab-tested"
SRC_LABEL = "Primary sources"
TAGS = ("entra", "enterprise-apps", "oauth", "consent", "identity-security")
RELATED = ("conditional-access-baseline-report-only-to-enforced", "entra-pim-admin-roles-just-in-time", "secure-copilot-rollout")
HASHTAGS = ("EntraID", "OAuth", "IdentitySecurity")
TIME_NOTE = ("Time estimates are our planning figures, not Microsoft numbers. The settings take an hour; reviewing existing grants with app owners takes most of the time.")
CTA_FIRST = "Start with the current grants →"

NOTICE = {"title": "What is not verified",
          "text": ("Nothing on this page has been lab-tested by Tenant Recipes; procedures were checked against the linked Microsoft Learn pages on 14 December 2026. "
                   "Which user consent option fits your organisation is a judgement call: Microsoft recommends allowing user consent only for apps from verified publishers; turning user consent off completely is a stricter choice we describe, not a Microsoft requirement. "
                   "Which permissions you classify as low impact is your decision; Learn only names openid, profile, email and offline_access as the minimum for basic sign-in. "
                   "The review cadence for existing grants is ours; Learn's illicit-consent article calls weekly review of consent grants best practice for organisations with many apps and users. "
                   "Defender for Cloud Apps app governance is not covered.")}

INTRO = [
    "Consent phishing does not need a password. A user is asked to sign in to a legitimate Microsoft page and approve an app that wants to read their mail or files. If they click Accept, the app gets access to their data. Learn notes that resetting passwords or requiring MFA does not remove that access, because the app is external to the organisation; the grant itself has to be revoked.",
    "Learn says that by default all users can consent to applications for permissions that don't require admin consent, for example letting an app access their own mailbox. Microsoft recommends allowing user consent only for apps from verified publishers. Risk-based step-up consent is on by default and turns risky requests into admin consent requests, but it only matters while user consent is enabled.",
    "This guide tightens consent, gives users a way to ask for apps through the admin consent workflow, and cleans up what was granted before the change.",
]

NAMING = ("Scope: delegated and application permissions granted to enterprise applications (service principals) in one Microsoft Entra tenant. "
          "Tenant Recipes is not affiliated with Microsoft.")


def S(*keys):
    return [L[k] for k in keys]


ML = "https://learn.microsoft.com/en-us/"
EA = ML + "entra/identity/enterprise-apps/"
L = {
    "uc": ("Configure how users consent to applications", EA + "configure-user-consent"),
    "acw": ("Configure the admin consent workflow", EA + "configure-admin-consent-workflow"),
    "cls": ("Configure permission classifications", EA + "configure-permission-classifications"),
    "step": ("Configure risk-based step-up consent", EA + "configure-risk-based-step-up-consent"),
    "manage": ("Review and revoke permissions granted to an application", EA + "manage-application-permissions"),
    "illicit": ("Detect and remediate illicit consent grants", ML + "defender-office-365/detect-and-remediate-illicit-consent-grants"),
    "grant": ("Get-MgOauth2PermissionGrant (Microsoft Graph PowerShell)", ML + "powershell/module/microsoft.graph.identity.signins/get-mgoauth2permissiongrant"),
}

PHASES = [
 {"id": "inventory", "title": "See what has already been granted", "time": "half a day", "deep": False,
  "goal": "You have a list of delegated and application permission grants with the app, publisher and who consented, before you change any settings.",
  "steps": [
   {"t": "Export existing consent grants",
    "check": "A CSV lists every delegated permission grant with app name, consent type (all users or one user) and scopes, and the Enterprise apps list is filtered for apps with application permissions",
    "do": ["Protects against: apps that already hold access to mail, files or the directory from consent that nobody reviewed.",
           "Delegated grants are oAuth2PermissionGrant objects: ConsentType AllPrincipals means admin consent for everyone, Principal means one user consented. Export them with the read-only script.",
           "For each app, Learn's procedure is Entra ID > Enterprise apps > All applications > the app > Permissions, where the Admin consent tab shows organisation-wide permissions and the User consent tab shows per-user grants (at least Cloud Application Administrator).",
           "Look first at apps with broad scopes such as Mail.Read, Mail.ReadWrite, Files.Read.All, Files.ReadWrite.All, Directory.ReadWrite.All or offline access combined with mail or files, from publishers you don't recognise."],
    "pit": ["An app that was granted admin consent once keeps that access for all users until it is revoked. Old pilots and trials are common findings."],
    "code": [("Export delegated permission grants (read-only, Microsoft Graph PowerShell)", r"""Connect-MgGraph -Scopes 'Directory.Read.All'
$sp = @{}
Get-MgServicePrincipal -All -Property Id,DisplayName,AppOwnerOrganizationId,VerifiedPublisher | ForEach-Object { $sp[$_.Id] = $_ }
Get-MgOauth2PermissionGrant -All |
  Select-Object @{n='App';e={$sp[$_.ClientId].DisplayName}},
                @{n='Publisher';e={$sp[$_.ClientId].VerifiedPublisher.DisplayName}},
                ConsentType, PrincipalId, Scope |
  Sort-Object App | Export-Csv .\delegated-grants.csv -NoTypeInformation""")],
    "rec": [], "src": S("manage", "grant", "illicit"), "marker": "official"},
   {"t": "Check the audit log for recent consent activity",
    "check": "Audit search for 'Consent to application' over the retention period has been reviewed, and admin consents (IsAdminConsent True) are explained",
    "do": ["Learn's illicit-consent procedure: search the audit log in Microsoft Purview Audit (Defender portal > Audit) and sort by the activity 'Consent to application'. Check whether IsAdminConsent is True.",
           "Learn notes it can take from 30 minutes up to 24 hours for an audit entry to appear, and retention depends on your audit licence.",
           "If you find a grant you cannot explain, follow Learn's remediation: remove the app assignment for the user, revoke the OAuth grant (Remove-MgOauth2PermissionGrant) or app role assignment (Remove-MgServicePrincipalAppRoleAssignment), and consider disabling the affected account short-term."],
    "pit": ["Revoking consent does not undo what the app already read or copied. Treat a confirmed malicious grant as an incident."],
    "rec": [], "src": S("illicit"), "marker": "official"},
  ]},

 {"id": "settings", "title": "Tighten user consent and give users a way to ask", "time": "1–2 hours plus communication", "deep": False,
  "goal": "Users can consent only to low-impact permissions from verified publishers (or not at all), and everything else goes through the admin consent workflow to named reviewers.",
  "steps": [
   {"t": "Turn on the admin consent workflow first",
    "check": "Users can request admin consent, at least two reviewers are named, notifications and expiry reminders are on, and a test request arrived",
    "do": ["Entra ID > Enterprise apps > Consent and permissions > Admin consent settings > 'Users can request admin consent to apps they are unable to consent to' = Yes. Learn says a Global Administrator turns it on.",
           "Choose reviewers (users, groups or roles). Learn: reviewers can view, block or deny requests, but only Global Administrators can approve requests for Microsoft Graph app roles (application permissions).",
           "Turn on email notifications and expiry reminders and set how many days requests stay valid. Learn says it can take up to an hour for the workflow to become enabled.",
           "Do this before tightening user consent so people get a request button instead of a dead end."],
    "pit": ["If notifications are disabled, requesters also stop getting emails about their requests. Keep them on."],
    "rec": [], "src": S("acw"), "marker": "official"},
   {"t": "Classify low-impact permissions and choose the user consent setting",
    "check": "Permission classifications mark only basic sign-in permissions (and any you consciously add) as Low, and User consent settings is set to verified publishers with selected permissions, or to no user consent",
    "do": ["Permission classifications (Entra ID > Enterprise apps > Consent and permissions > Permission classifications, at least Cloud Application Administrator): Learn lists openid, profile, email and offline_access as the minimum delegated Microsoft Graph permissions for basic sign-in. Only delegated permissions that don't need admin consent can be classified.",
           "User consent settings (Entra ID > Enterprise apps > Consent and permissions > User consent settings): the built-in policy microsoft-user-default-low allows consent only for apps from verified publishers and apps registered in your tenant, and only for permissions you classified as low impact. microsoft-user-default-legacy allows users to consent to any permission that does not need admin consent, which is the old default.",
           "Stricter option: 'Do not allow user consent'. Everything then goes through the admin consent workflow.",
           "Learn: applications that require user assignment always need admin consent, even if your user consent policy would allow it."],
    "pit": ["When you set this with Graph PowerShell, Learn warns to keep any existing ManagePermissionGrantsForOwnedResource.* policies in permissionGrantPolicyIdsAssignedToDefaultUserRole, or you remove other consent settings by accident.",
            "Risk-based step-up consent is on by default; Learn says it changes behaviour only when user consent is enabled. Do not rely on it as your only control."],
    "code": [("Read the current user consent policy assignment (read-only, Microsoft Graph PowerShell)", r"""Connect-MgGraph -Scopes 'Policy.Read.All'
(Get-MgPolicyAuthorizationPolicy).DefaultUserRolePermissions.PermissionGrantPoliciesAssigned""")],
    "rec": [], "src": S("cls", "uc", "step"), "marker": "official"},
  ]},

 {"id": "operate", "title": "Review grants and requests regularly", "time": "1 hour per week or month", "deep": False,
  "goal": "Admin consent requests are answered on time, new grants are reviewed, and apps nobody owns lose their access.",
  "steps": [
   {"t": "Answer requests with a short checklist and review new grants",
    "check": "Each approved request records publisher, permissions, business owner and data affected, and new grants are compared with last period's export",
    "do": ["For each admin consent request: is the publisher verified, are the permissions the least the app needs, who owns the app in the business, and what data does it reach? Deny or block when there is no owner.",
           "Learn's illicit-consent article calls weekly review of consent grants best practice in organisations with many apps and users. Re-run the export from phase 1 and compare.",
           "Remove admin consent for apps that are no longer used (Enterprise apps > the app > Permissions, or the PowerShell from Learn's review-and-revoke article)."],
    "pit": ["Approving an app for 'all users' when one team needs it gives every user's data to it. Prefer assignment-required apps for limited audiences."],
    "rec": [], "src": S("illicit", "manage", "acw"), "marker": "practical"},
  ]},
]
