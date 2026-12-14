"""Technical guide DRAFT: guest access and cross-tenant access settings in Microsoft Entra ID.
Procedures were checked against Microsoft Learn (external collaboration settings, restrict guest permissions, allow/block list, cross-tenant access overview and B2B collaboration settings, authentication and Conditional Access for external users, access reviews for guests, tenant restrictions v2) on 14 December 2026, linked per step; nothing was lab-tested.
Security content describes what is exposed and how to protect it; it never describes how to exploit anything.
Text in backticks renders as <code>. 'rec' = recipe ids, 'tools' = /tools/ ids, 'guides' = other guide slugs."""

SLUG = "entra-guest-access-cross-tenant-settings"
TIER = "technical"
PUBLISHED = "2026-12-14"  # draft date; set real publish date on approval
VERIFIED = "2026-12-14"
TITLE = "Guest access in Entra ID: external collaboration and cross-tenant access settings without surprises"
SHORT = "Guest and cross-tenant access"
DESC = ("Tighten the defaults for guests in Microsoft Entra ID: what guests can see, who can invite them, which domains are allowed, how cross-tenant access settings decide inbound and outbound B2B collaboration, "
        "when to trust MFA and device claims from partner tenants, and how to review and remove stale guests. Documentation verified; not lab-tested.")
BADGE = "documentation verified against Microsoft Learn; not lab-tested"
SRC_LABEL = "Primary sources"
TAGS = ("entra", "external-id", "b2b", "guests", "cross-tenant-access")
RELATED = ("conditional-access-baseline-report-only-to-enforced", "entra-app-consent-governance", "intune-windows-compliance-require-compliant-device")
HASHTAGS = ("EntraID", "B2B", "ZeroTrust")
TIME_NOTE = ("Time estimates are our planning figures, not Microsoft numbers. Changing settings is quick; agreeing who may invite and which partners to trust takes the time.")
CTA_FIRST = "Start with the current state →"

NOTICE = {"title": "What is not verified",
          "text": ("Nothing on this page has been lab-tested by Tenant Recipes; procedures were checked against the linked Microsoft Learn pages on 14 December 2026. "
                   "Which invite setting, guest permission level and domain list to choose are our suggestions; Learn documents the options and defaults. "
                   "The guest inventory script uses sign-in activity, which needs the right Entra licence and permissions; we have not tested it in a tenant. "
                   "Tenant restrictions v2 is only summarised; it has several deployment options and prerequisites described on its own Learn page. "
                   "SharePoint and OneDrive sharing settings are separate and not covered here.")}

INTRO = [
    "Guest access is on by default, and the defaults are generous. Learn says that by default all users, including guests, can invite external users, invitations can go to any domain, and every external Microsoft Entra organization is enabled for B2B collaboration with yours. Guests get limited directory access, not none.",
    "That is convenient for collaboration and hard to govern: guests accumulate, nobody knows who invited them, and Conditional Access treats partner MFA as untrusted unless you say otherwise, which pushes partners into extra prompts. This guide sets deliberate defaults, adds partner-specific cross-tenant settings where you actually collaborate, and puts a review in place.",
]

NAMING = ("Scope: B2B collaboration (guest users) in a Microsoft Entra workforce tenant, external collaboration settings and cross-tenant access settings. B2B direct connect and cross-tenant sync are mentioned only where they affect defaults. "
          "Tenant Recipes is not affiliated with Microsoft.")


def S(*keys):
    return [L[k] for k in keys]


E = "https://learn.microsoft.com/en-us/entra/"
L = {
    "ecs": ("Configure external collaboration settings", E + "external-id/external-collaboration-settings-configure"),
    "rgp": ("Restrict guest access permissions in Microsoft Entra ID", E + "identity/users/users-restrict-guest-permissions"),
    "allow": ("Allow or block invitations to B2B users from specific organizations", E + "external-id/allow-deny-list"),
    "xov": ("Cross-tenant access overview", E + "external-id/cross-tenant-access-overview"),
    "xb2b": ("Configure cross-tenant access settings for B2B collaboration", E + "external-id/cross-tenant-access-settings-b2b-collaboration"),
    "gca": ("Authentication and Conditional Access for external users", E + "external-id/authentication-conditional-access"),
    "ar": ("Manage guest access with access reviews", E + "id-governance/manage-guest-access-with-access-reviews"),
    "tr2": ("Tenant restrictions v2", E + "external-id/tenant-restrictions-v2"),
}

PHASES = [
 {"id": "defaults", "title": "Set deliberate defaults for guests", "time": "half a day", "deep": False,
  "goal": "Guests see only what they need, only the right people can invite, and invitations go only to domains you accept.",
  "steps": [
   {"t": "Read the current guest settings and inventory guests",
    "check": "You know the guest permission level, the invite setting, the domain policy and the cross-tenant defaults, and you have a list of guests with creation date and last sign-in",
    "do": ["Entra ID > External Identities > External collaboration settings shows guest user access, guest invite settings and collaboration restrictions. Cross-tenant access settings shows the default and organizational settings.",
           "Learn's defaults: guests have limited access (they can see membership of all non-hidden groups); all users including guests can invite; invitations can go to any domain; all external Microsoft Entra organizations are enabled for B2B collaboration; MFA and device claims from other tenants are not trusted; B2B direct connect is blocked."],
    "pit": ["Guests invited years ago through Teams or SharePoint often never signed in again. Expect a long tail."],
    "code": [("Read guest settings and list guests (read-only, Microsoft Graph PowerShell)", r"""Connect-MgGraph -Scopes 'Policy.Read.All','User.Read.All','AuditLog.Read.All'
Get-MgPolicyAuthorizationPolicy | Select-Object AllowInvitesFrom, GuestUserRoleId
Get-MgPolicyCrossTenantAccessPolicyDefault | Format-List
Get-MgUser -All -Filter "userType eq 'Guest'" -Property DisplayName,Mail,CreatedDateTime,ExternalUserState,SignInActivity |
  Select-Object DisplayName, Mail, CreatedDateTime, ExternalUserState, @{n='LastSignIn';e={$_.SignInActivity.LastSignInDateTime}} |
  Export-Csv .\guests.csv -NoTypeInformation""")],
    "rec": [], "src": S("ecs", "xov", "rgp"), "marker": "official"},
   {"t": "Restrict what guests see and who can invite",
    "check": "Guest user access is 'restricted to properties and memberships of their own directory objects' (or a documented reason for limited), and invites are limited to members and specific admin roles or to admins and Guest Inviters",
    "do": ["Guest user access levels in Learn: same as members (most inclusive), limited (default), restricted to their own directory objects (most restrictive, guests see only their own profile). Learn lists the Microsoft 365 services that support the restricted level on the restrict-guest-permissions page; check it for the apps your guests use.",
           "Guest invite settings: anyone including guests (most inclusive), members and specific admin roles, only specific admin roles (User Administrator or Guest Inviter), or no one. Assign the Guest Inviter role to the people who should invite if you choose the admin-only option.",
           "Our suggestion for most tenants: restricted guest access and 'member users and users assigned to specific admin roles', so guests cannot invite other guests."],
    "pit": ["The restricted level can affect apps that expect guests to see group members. Test with Teams and the main SharePoint sites first."],
    "rec": [], "src": S("ecs", "rgp"), "marker": "official"},
   {"t": "Limit which domains can be invited",
    "check": "Collaboration restrictions use a block list (or an allow list for strict environments), and the team knows it does not affect guests who already redeemed",
    "do": ["Learn: you can have either an allow list or a block list, not both, and one policy per organization (max 25 KB). The default allows invitations to any domain.",
           "The list does not apply to external users who already redeemed their invitation; pending invitations to a blocked domain fail at redemption.",
           "Learn: both the allow/block list and cross-tenant access settings are checked at invitation time. The list is independent of SharePoint and OneDrive domain restrictions, which you set separately."],
    "pit": ["An allow list blocks every new partner until someone adds the domain. Use it only with a fast process to add domains."],
    "rec": [], "src": S("allow"), "marker": "official"},
  ]},

 {"id": "cross", "title": "Cross-tenant access: inbound, outbound and trust", "time": "1 day", "deep": False,
  "goal": "Default cross-tenant settings reflect your policy, key partners have organization-specific settings, and MFA trust is enabled only for partners you have assessed.",
  "steps": [
   {"t": "Decide the defaults and add organizational settings for partners",
    "check": "Default inbound and outbound B2B collaboration settings are documented, and each important partner tenant has an entry under Organizational settings with the access you agreed",
    "do": ["Cross-tenant access settings control inbound access (external users to your resources) and outbound access (your users to other tenants). Default settings apply to every external Microsoft Entra organization without its own entry.",
           "Add a partner under Organizational settings and customize inbound or outbound B2B collaboration: allow or block users and groups, and applications (at least Security Administrator).",
           "Learn warns that if you block inbound access for all external users and groups, you also need to block access to all your internal applications in that setting.",
           "If you use SharePoint and OneDrive sharing with B2B integration, Learn says the external domains must also be in the external collaboration settings or invitations can fail even when the tenant is in cross-tenant settings."],
    "pit": ["Blocking outbound collaboration by default stops your users from accepting invitations from customers. Agree it with the business first."],
    "rec": [], "src": S("xov", "xb2b"), "marker": "official"},
   {"t": "Trust MFA and device claims only from assessed partners",
    "check": "Inbound trust settings accept MFA (and device compliance or hybrid join if needed) only for named partner tenants, and Conditional Access policies target external user types deliberately",
    "do": ["Learn's flow: Entra ID checks your inbound trust settings; if you trust MFA from the partner, a completed MFA in the partner tenant satisfies your MFA requirement, and trusted device claims can satisfy compliant or hybrid-joined device requirements.",
           "Without trust, guests must register and perform MFA in your tenant. Trusting a partner with weaker MFA lowers your bar to theirs, so assess before you trust.",
           "Conditional Access lets you target external user types (for example B2B collaboration guests) separately. Learn notes custom controls are not supported for cross-tenant trusts."],
    "pit": ["A compliant-device requirement for All users blocks guests unless you trust the partner's device claims or exclude guests in that policy."],
    "rec": [], "guides": ["intune-windows-compliance-require-compliant-device"], "src": S("gca", "xb2b"), "marker": "official"},
   {"t": "Consider tenant restrictions v2 for outbound data protection",
    "check": "A decision is recorded on whether to use tenant restrictions v2 to stop corporate devices from signing in to unknown tenants",
    "do": ["Cross-tenant settings control accounts from your tenant. Tenant restrictions v2 addresses a different risk: users signing in to other tenants (or consumer accounts) from your devices and network. Learn describes three ways to apply it: universal tenant restrictions with Global Secure Access, a corporate proxy, or enforcement on corporate Windows devices.",
           "Read the Learn page for prerequisites and supported scenarios before planning."],
    "pit": ["Tenant restrictions v2 is a project on its own. This guide only flags it."],
    "rec": [], "src": S("tr2"), "marker": "official"},
  ]},

 {"id": "review", "title": "Review and remove stale guests", "time": "ongoing", "deep": False,
  "goal": "Guests are reviewed on a schedule and those who no longer need access are removed.",
  "steps": [
   {"t": "Set up access reviews for guests",
    "check": "A recurring access review covers guests in Microsoft 365 groups and important applications, with removal of denied guests",
    "do": ["Learn's scenarios: ask guests to review their own membership or access, or ask an authorized user (owner or manager) to review guests in a group or application.",
           "Prerequisites per Learn: Microsoft Entra ID P2 or Microsoft Entra ID Governance, and at least User Administrator (or, in preview, the group owner).",
           "Without those licences, use the inventory export from phase 1 and remove guests with no sign-in for an agreed period after checking with their sponsor."],
    "pit": ["Self-review by guests is convenient but weak; for sensitive groups let the owner decide."],
    "rec": [], "src": S("ar"), "marker": "official"},
  ]},
]
