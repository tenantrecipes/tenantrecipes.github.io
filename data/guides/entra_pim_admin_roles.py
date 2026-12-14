"""Technical guide DRAFT: Microsoft Entra Privileged Identity Management (PIM) for admin roles, from standing access to just-in-time.
Procedures were checked against Microsoft Learn (PIM overview, role settings, assignment, activation, deployment plan, security alerts, licensing, emergency access) on 14 December 2026, linked per step; nothing was lab-tested.
Security content describes what is exposed and how to protect it; it never describes how to exploit anything.
Text in backticks renders as <code>. 'rec' = recipe ids, 'tools' = /tools/ ids, 'guides' = other guide slugs."""

SLUG = "entra-pim-admin-roles-just-in-time"
TIER = "technical"
PUBLISHED = "2026-12-14"  # draft date; set real publish date on approval
VERIFIED = "2026-12-14"
TITLE = "Entra PIM for admin roles: from standing Global Admins to just-in-time access"
SHORT = "Entra PIM for admin roles"
DESC = ("Move Microsoft Entra admin roles from permanent assignments to eligible, time-limited activation with Privileged Identity Management: licensing, which roles first, "
        "role settings (activation duration, MFA or authentication context, justification, approval), converting assignments without locking yourself out, "
        "and the alerts, audit history and access reviews that keep it working. Documentation verified; not lab-tested.")
BADGE = "documentation verified against Microsoft Learn; not lab-tested"
SRC_LABEL = "Primary sources"
TAGS = ("entra", "pim", "privileged-access", "admin-roles", "zero-trust")
RELATED = ("conditional-access-baseline-report-only-to-enforced", "entra-phishing-resistant-mfa-passkeys", "tiered-windows-ad-hardening")
HASHTAGS = ("EntraID", "PIM", "ZeroTrust")
TIME_NOTE = ("Time estimates are our planning figures, not Microsoft numbers. Most of the time goes to agreeing settings per role and moving admins over in small groups.")
CTA_FIRST = "Start with preparation →"

NOTICE = {"title": "What is not verified",
          "text": ("Nothing on this page has been lab-tested by Tenant Recipes; procedures were checked against the linked Microsoft Learn pages on 14 December 2026. "
                   "Licensing: Learn's licensing table lists PIM under Microsoft Entra ID P2, Microsoft Entra ID Governance, Microsoft Entra Suite and Microsoft 365 E7. Exactly which users need a license (eligible users, approvers, reviewers) is described on Microsoft's licensing pages and can change; check them before you buy. "
                   "The per-role settings in the example table are Microsoft's example from the PIM deployment plan, not a requirement. The order in which we move roles (after Global Administrator and Security Administrator) is our recommendation. "
                   "Preview capabilities in PIM (agent access, privileged sessions) are not covered.")}

INTRO = [
    "A permanent Global Administrator assignment is permission that exists every hour of every day, whether the person needs it or not. If that account is phished, the attacker gets the role immediately. Privileged Identity Management (PIM) changes the default: admins are eligible for a role and activate it when they need it, for a limited time, after the checks you choose.",
    "Learn describes PIM as time-based and approval-based role activation: just-in-time access, time-bound assignments, approval, MFA on activation, justification, notifications, access reviews and audit history. It also prevents removal of the last active Global Administrator and Privileged Role Administrator assignments.",
    "This guide covers Microsoft Entra roles. The same ideas apply to Azure resource roles and PIM for Groups, which we mention where they matter. Emergency access accounts are the one deliberate exception: Microsoft says they keep Global Administrator as a permanent active assignment.",
]

NAMING = ("Scope: Microsoft Entra built-in and custom directory roles in one tenant. "
          "Tenant Recipes is not affiliated with Microsoft. Test with test users before you move real admins.")


def S(*keys):
    return [L[k] for k in keys]


ML = "https://learn.microsoft.com/en-us/"
PIM = ML + "entra/id-governance/privileged-identity-management/"
L = {
    "overview": ("What is Microsoft Entra Privileged Identity Management?", PIM + "pim-configure"),
    "plan": ("Plan a Privileged Identity Management deployment", PIM + "pim-deployment-plan"),
    "settings": ("Configure Microsoft Entra role settings in PIM", PIM + "pim-how-to-change-default-settings"),
    "assign": ("Assign Microsoft Entra roles in PIM", PIM + "pim-how-to-add-role-to-user"),
    "activate": ("Activate a Microsoft Entra role in PIM", PIM + "pim-how-to-activate-role"),
    "alerts": ("Configure security alerts for Microsoft Entra roles in PIM", PIM + "pim-how-to-configure-security-alerts"),
    "review": ("Create an access review of Azure resource and Microsoft Entra roles in PIM", PIM + "pim-create-roles-and-resource-roles-review"),
    "groups": ("Privileged Identity Management for Groups", PIM + "concept-pim-for-groups"),
    "lic": ("Microsoft Entra ID Governance licensing fundamentals", ML + "entra/id-governance/licensing-fundamentals"),
    "best": ("Best practices for Microsoft Entra roles", ML + "entra/identity/role-based-access-control/best-practices"),
    "emerg": ("Manage emergency access accounts in Microsoft Entra ID", ML + "entra/identity/role-based-access-control/security-emergency-access"),
    "graphps": ("Get-MgRoleManagementDirectoryRoleAssignmentScheduleInstance (Microsoft Graph PowerShell)", ML + "powershell/module/microsoft.graph.identity.governance/get-mgrolemanagementdirectoryroleassignmentscheduleinstance"),
}

PHASES = [
 {"id": "prepare", "title": "Prepare: licenses, emergency access and an inventory", "time": "1–2 days", "deep": False,
  "goal": "Licensing is confirmed, two emergency access accounts are in place, and you have a list of every privileged role assignment with an owner.",
  "steps": [
   {"t": "Confirm licensing and keep emergency access permanent",
    "check": "The tenant has a license that includes PIM, and two cloud-only emergency access accounts hold Global Administrator as permanent active assignments",
    "do": ["Protects against: locking every admin out when you switch roles to eligible-only and something in the activation chain fails.",
           "Learn's licensing table lists Privileged Identity Management under Microsoft Entra ID P2, Microsoft Entra ID Governance, Microsoft Entra Suite and Microsoft 365 E7. Check the licensing fundamentals page for who needs a license.",
           "Emergency access: Microsoft's PIM deployment plan recommends two cloud-only emergency access accounts permanently assigned Global Administrator, and the emergency access article says to make that assignment active permanent rather than eligible. Creating and excluding them is covered in our Conditional Access baseline guide."],
    "pit": ["Learn warns that you are locked out of the tenant if all Privileged Role Administrators and Global Administrators have eligible but no active assignments, approval is required for activation, and no approvers are configured. Permanent emergency accounts prevent this."],
    "rec": [], "guides": ["conditional-access-baseline-report-only-to-enforced"], "src": S("lic", "plan", "emerg", "settings"), "marker": "official"},
   {"t": "Inventory privileged assignments and pick the first roles",
    "check": "A list shows every active and eligible directory role assignment, permanent or time-bound, and Global Administrator plus Security Administrator are marked as the first roles to move",
    "do": ["Learn's deployment plan: first make sure all Global Administrator and Security Administrator roles are managed with PIM, then consider other roles. Roles with the Privileged label in the Microsoft Entra admin center are the next candidates.",
           "Best practice from Learn: assign Global Administrator to fewer than five people. Use least-privileged roles (for example Exchange Administrator, User Administrator) for daily work.",
           "Export the current assignments with the read-only script below. An empty end date means permanent."],
    "pit": ["Assignments made directly in the roles blade, by scripts or through role-assignable groups all count. Include groups in the inventory."],
    "code": [("List active directory role assignments with role names (read-only, Microsoft Graph PowerShell)", r"""Connect-MgGraph -Scopes 'RoleManagement.Read.Directory'
$roles = @{}
Get-MgRoleManagementDirectoryRoleDefinition -All | ForEach-Object { $roles[$_.Id] = $_.DisplayName }
Get-MgRoleManagementDirectoryRoleAssignmentScheduleInstance -All |
  Select-Object @{n='Role';e={$roles[$_.RoleDefinitionId]}}, PrincipalId, AssignmentType, MemberType, StartDateTime, EndDateTime |
  Sort-Object Role | Export-Csv .\active-role-assignments.csv -NoTypeInformation
# Eligible assignments: Get-MgRoleManagementDirectoryRoleEligibilityScheduleInstance -All""")],
    "rec": [], "src": S("plan", "best", "graphps"), "marker": "official"},
  ]},

 {"id": "settings", "title": "Role settings: how activation works per role", "time": "1 day", "deep": False,
  "goal": "Each privileged role has agreed settings for activation duration, authentication, justification, approval, assignment expiry and notifications.",
  "steps": [
   {"t": "Set activation duration, authentication and justification",
    "check": "For Global Administrator and Security Administrator: short activation duration, MFA or a Conditional Access authentication context on activation, and justification required",
    "do": ["Role settings are per role, and every assignment of that role follows them. You need at least Privileged Role Administrator to change them.",
           "Activation maximum duration: 1 to 24 hours. Microsoft's example table uses one hour for Global Administrator, two hours for Exchange Administrator and eight hours for Helpdesk Administrator.",
           "Authentication: 'On activation, require multifactor authentication' or, better when users already signed in with a strong method, 'On activation, require Microsoft Entra Conditional Access authentication context'. Learn explains that the authentication context lets you combine authentication strengths, compliant devices and terms of use at activation time.",
           "For the authentication context, Learn says to scope the Conditional Access policy to the authentication context and all or eligible users, not to the directory role, because during activation the user does not have the role yet.",
           "Require justification, and ticket information if your change process uses tickets."],
    "pit": ["Learn notes that plain MFA on activation may not prompt again if the user already did MFA earlier in the session. Use the authentication context with an authentication strength when you want a fresh, specific method at activation.",
            "A Conditional Access policy scoped both to the authentication context and to the directory role never applies at activation. Keep them separate."],
    "rec": [], "guides": ["entra-phishing-resistant-mfa-passkeys"], "src": S("settings", "plan"), "marker": "official"},
   {"t": "Decide approval, assignment expiry and notifications",
    "check": "Approval is on only where agreed, with at least two approvers, eligible assignments expire, and activation notifications reach a monitored mailbox",
    "do": ["Require approval to activate: the approver needs no role. Learn recommends at least two approvers. If none are chosen, active Privileged Role Administrators and Global Administrators become the default approvers.",
           "Assignment duration: choose 'Expire eligible assignment after' instead of permanent eligible assignments so eligibility is re-decided, and avoid permanent active assignments except for emergency access.",
           "Notifications: send activation alerts for the most privileged roles to a shared, monitored mailbox in addition to the defaults.",
           "Microsoft's example: Global Administrator requires MFA, Conditional Access, notification, ticket and approval by another Global Administrator; Exchange Administrator requires MFA, Conditional Access and notification without approval; Helpdesk Administrator requires a ticket only."],
    "pit": ["Approval on everyday roles creates a queue and pushes admins to ask for permanent assignments. Keep approval for the few roles where it matters."],
    "rec": [], "src": S("settings", "plan"), "marker": "official"},
  ]},

 {"id": "convert", "title": "Convert assignments to eligible without locking yourself out", "time": "1–2 weeks in rings", "deep": False,
  "goal": "Admins hold eligible assignments, have activated them successfully at least once, and permanent active assignments remain only for emergency access.",
  "steps": [
   {"t": "Test with test users, then move admins in small groups",
    "check": "Test users activated each role and got the expected prompts, approvals and expiry, then real admins were moved group by group",
    "do": ["Learn's deployment plan: create test users to verify PIM settings before you affect real users, and build a test plan that compares expected and actual behaviour (MFA, approval, Conditional Access context, notification, expiry).",
           "Make each admin eligible (ID Governance > Privileged Identity Management > Microsoft Entra roles > Roles > Add assignments, type Eligible), ask them to activate once from My roles, and only then remove their permanent active assignment.",
           "Learn notes that an assignment cannot be shorter than five minutes and cannot be removed within five minutes of being created.",
           "Rollback: add a time-bound active assignment for the affected admin while you fix the setting."],
    "pit": ["Learn: an active time-bound Global Administrator assignment is not removed at expiry if there is no other active Global Administrator assignment. Do not rely on expiry as your only control for that role.",
            "Activation can be done in the Azure mobile app as well; tell admins so they are not blocked away from a desk."],
    "rec": [], "src": S("plan", "assign", "activate"), "marker": "official"},
   {"t": "Use role-assignable groups and PIM for Groups carefully",
    "check": "Any group that grants a role is role-assignable, has few owners, and its membership or ownership is managed through PIM for Groups where you need just-in-time",
    "do": ["PIM for Groups lets members or owners of a group activate their membership or ownership just-in-time, which is useful when one group grants several roles or app permissions.",
           "Learn: you need at least the Privileged Authentication Administrator role to change the credentials of members and owners of a role-assignable group.",
           "Learn also describes an ownership edge case: Microsoft Entra ID does not allow removing the last active owner, so PIM may fail to deactivate an eligible owner's activation if the other active owner was removed. Keep at least two active owners on such groups or avoid eligible ownership."],
    "pit": ["Group owners can add members. An unmanaged owner of a role-assignable group is effectively a role administrator."],
    "rec": [], "src": S("groups"), "marker": "official"},
  ]},

 {"id": "operate", "title": "Operate: alerts, audit history and access reviews", "time": "ongoing", "deep": False,
  "goal": "PIM alerts are on and acted on, someone reads activation history weekly, and role eligibility is reviewed on a schedule.",
  "steps": [
   {"t": "Turn on PIM security alerts and read the audit history",
    "check": "The alerts 'Roles are being assigned outside of Privileged Identity Management', 'There are too many Global Administrators' and 'Roles don't require multifactor authentication for activation' are enabled, and an admin reviews the audit history weekly",
    "do": ["Learn lists security alerts for Microsoft Entra roles including administrators not using their privileged roles, roles not requiring MFA for activation, potential stale accounts in a privileged role, roles assigned outside PIM, too many Global Administrators and roles activated too frequently.",
           "'Roles are being assigned outside of Privileged Identity Management' has severity High; Learn says such assignments are not properly monitored and might indicate an active attack.",
           "Audit history in PIM shows assignments and activations for the past 30 days. Learn's deployment plan recommends that at least one administrator reads all audit events weekly and exports them monthly. Send the Entra audit log to a Log Analytics workspace or SIEM if you need longer retention."],
    "pit": ["Alert emails go to the role administrators by default. Make sure someone owns them."],
    "rec": [], "src": S("alerts", "plan"), "marker": "official"},
   {"t": "Review eligibility with access reviews",
    "check": "A recurring access review covers Global Administrator and the other privileged roles, with reviewers who can judge the need",
    "do": ["Create an access review for Microsoft Entra roles in PIM (Learn: requires at least the Privileged Role Administrator role and a license that includes access reviews).",
           "Review at least the roles moved in this guide. Remove eligibility that nobody has activated for a long time; the alert 'Administrators aren't using their privileged roles' helps find them.",
           "Re-check after every reorganisation, and remove eligibility as part of offboarding."],
    "pit": ["Reviews where the reviewer approves their own access add little. Use a manager or a second admin as reviewer for the most privileged roles."],
    "rec": [], "src": S("review", "alerts", "lic"), "marker": "official"},
  ]},
]
