"""Technical guide DRAFT: a Conditional Access baseline from report-only to enforced, with emergency access accounts first.
Policy list, licence requirements, report-only result types, portal paths and roles were checked against the Microsoft Learn pages linked per step (14 December 2026); nothing was lab-tested.
Security content describes what is exposed and how to protect it; it never describes how to exploit anything.
Text in backticks renders as <code>. 'rec' = recipe ids, 'tools' = /tools/ ids, 'guides' = other guide slugs."""

SLUG = "conditional-access-baseline-report-only-to-enforced"
TIER = "technical"
PUBLISHED = "2026-12-14"  # draft date; set real publish date on approval
VERIFIED = "2026-12-28"
UPDATED = "2026-12-28"
HISTORY = [
    ("2026-12-28", "Updated mobile app protection step to reflect the 30 June 2026 read-only retirement of 'Require approved client app' in favour of 'Require app protection policy', and added Microsoft Learn migration source."),
]
TITLE = "Conditional Access baseline: from report-only to enforced without locking yourself out"
SHORT = "Conditional Access baseline"
DESC = ("A staged Conditional Access baseline for Microsoft Entra ID, following Microsoft's own three-phase plan: emergency access accounts and exclusions first, "
        "then block legacy authentication, protect security info registration, phishing-resistant MFA for admins, MFA for all users and guests, app protection on mobile, "
        "and risk, device code flow and token protection last. Each policy runs in report-only, is measured with the sign-in logs, policy impact and What If, "
        "then enforced with a rollback plan. Documentation verified against Microsoft Learn; not lab-tested.")
BADGE = "documentation verified against Microsoft Learn (Conditional Access and Entra ID docs); not lab-tested"
SRC_LABEL = "Official sources"
TAGS = ("conditional-access", "entra", "mfa", "break-glass", "zero-trust")
RELATED = ("secure-copilot-rollout", "mdca-session-control-unmanaged-devices", "entra-private-access-vpn-replacement")
HASHTAGS = ("ConditionalAccess", "EntraID", "ZeroTrust")
TIME_NOTE = ("The week numbers in phases 2 to 4 are Microsoft's own suggested timeline from 'Plan a Conditional Access deployment'; the other estimates are our planning figures. "
             "Microsoft says to keep each policy in report-only for at least one week; in practice most time goes to cleaning up legacy clients and exclusions.")
CTA_FIRST = "Start with emergency access →"

NOTICE = {"title": "What is not verified",
          "text": ("Nothing on this page has been lab-tested by Tenant Recipes; policy names, licence requirements and portal paths were checked against the linked Microsoft Learn pages on 28 December 2026. "
                   "Microsoft's plan names policies by intent (for example 'Authentication transfer is blocked'); the exact template names in your admin center may differ, and some views (policy impact) are in preview. "
                   "Steps marked Practical insight are our recommendations, not Microsoft guidance. "
                   "Microsoft renames portal menus often; the paths are the ones Learn showed on the date above.")}

INTRO = [
    "Most Conditional Access incidents are not attacks. They are an admin who enforced a block policy on All users and All resources on a Friday, a service account that stopped syncing, or a break-glass account that was never excluded. This guide builds a baseline in the order Microsoft recommends and puts the safety net in place before any policy is switched on.",
    "The order follows Microsoft Learn's 'Plan a Conditional Access deployment': phase 1 foundation (legacy authentication, security info registration, phishing-resistant methods for privileged roles), phase 2 core authentication (MFA for all users and guests, app protection on mobile, MFA for device registration), and phase 3 advanced protection (risk, token protection, device code flow, authentication transfer, PAW). Every policy starts in report-only, which is also the default for policies created from templates.",
    "Conditional Access needs Microsoft Entra ID P1 (or a trial). Risk-based policies need Entra ID P2. Security defaults and Conditional Access are not meant to be combined: creating Conditional Access policies prevents you from enabling security defaults. If you are on Entra ID Free, security defaults are the baseline and this guide is not for you yet.",
]

NAMING = ("Scope: Microsoft Entra ID workforce tenants with Entra ID P1 or P2. Workload identities (service principals) are not covered by user-scoped policies and need Conditional Access for workload identities, which is out of scope here. "
          "Tenant Recipes is not affiliated with Microsoft. Policy settings are shown for review; create them in report-only first.")


def S(*keys):
    return [L[k] for k in keys]


ML = "https://learn.microsoft.com/en-us/"
L = {
    "plan": ("Plan a Conditional Access deployment (phases, licences, exclusions, roll back)", ML + "entra/identity/conditional-access/plan-conditional-access"),
    "ro": ("Conditional Access report-only mode and policy impact (result types)", ML + "entra/identity/conditional-access/concept-conditional-access-report-only"),
    "emerg": ("Manage emergency access accounts in Microsoft Entra ID", ML + "entra/identity/role-based-access-control/security-emergency-access"),
    "tmpl": ("Conditional Access policy templates (report-only by default, exclusions)", ML + "entra/identity/conditional-access/concept-conditional-access-policy-common"),
    "whatif": ("Conditional Access What If tool (limitations)", ML + "entra/identity/conditional-access/what-if-tool"),
    "insights": ("Conditional Access insights and reporting workbook", ML + "entra/identity/conditional-access/howto-conditional-access-insights-reporting"),
    "legacy": ("Block legacy authentication with Conditional Access", ML + "entra/identity/conditional-access/policy-block-legacy-authentication"),
    "mfa_all": ("Require MFA strength for all users (authentication strength)", ML + "entra/identity/conditional-access/policy-all-users-mfa-strength"),
    "tokprot": ("Token protection in Conditional Access (platforms, resources)", ML + "entra/identity/conditional-access/concept-token-protection"),
    "devreg": ("Require MFA for device registration (user action and device setting)", ML + "entra/identity/conditional-access/policy-all-users-device-registration"),
    "secinfo": ("Secure security info registration (trusted networks, Temporary Access Pass)", ML + "entra/identity/conditional-access/policy-all-users-security-info-registration"),
    "users": ("Conditional Access users and groups (directory roles)", ML + "entra/identity/conditional-access/concept-conditional-access-users-groups"),
    "admin_prmfa": ("Require phishing-resistant MFA for administrators", ML + "entra/identity/conditional-access/policy-admin-phish-resistant-mfa"),
    "secdef": ("Security defaults in Microsoft Entra ID", ML + "entra/fundamentals/security-defaults"),
    "getca": ("Get-MgIdentityConditionalAccessPolicy (Policy.Read.All)", ML + "powershell/module/microsoft.graph.identity.signins/get-mgidentityconditionalaccesspolicy?view=graph-powershell-1.0"),
    "mig_app": ("Migrate approved client app to application protection policy in Conditional Access", ML + "entra/identity/conditional-access/migrate-approved-client-app"),
}

PHASES = [
 {"id": "safety", "title": "Before any policy: emergency access, roles and a backup", "time": "1–2 days", "deep": False,
  "goal": "Two tested emergency access accounts exist and are excluded through one group, the people who edit policies have the right role, and you can restore the current policy set.",
  "steps": [
   {"t": "Create two emergency access accounts with phishing-resistant sign-in",
    "check": "At least two cloud-only *.onmicrosoft.com accounts hold Global Administrator, use a passkey (FIDO2) or certificate-based authentication, are in one exclusion group, and every sign-in raises an alert",
    "do": ["Protects against: locking every administrator out through a policy mistake, a federation outage or an MFA provider failure.",
           "Microsoft's guidance: create two or more emergency access accounts, cloud-only on the *.onmicrosoft.com domain, not federated or synchronised. Use a passkey (FIDO2), which Microsoft recommends, or certificate-based authentication if you already run a PKI; both satisfy mandatory MFA. Use a different method from your normal admin accounts so one failure does not take out both.",
           "Put the accounts in a dedicated group (for example EmergencyAccess) and exclude that group from every Conditional Access policy that blocks or restricts sign-in. Report-only policies do not block and do not need the exclusion, but adding it from the start avoids forgetting it when you switch to On.",
           "Store the credentials in separate secure locations, alert on every sign-in and audit event for these accounts, and test sign-in at least every 90 days (Microsoft suggests quarterly testing against your current policies).",
           "Rollback: none needed. Do not move to phase 2 until both accounts have signed in successfully."],
    "pit": ["Templates exclude only the admin who creates the policy. Every template-based policy must be edited to exclude the emergency group.",
            "If PIM is configured so that only Global Administrators approve activation and none are active, Microsoft notes tenant administration can be effectively locked. Keep the emergency accounts as permanent, active assignments."],
    "code": [("Alert on any emergency account sign-in (Log Analytics / Sentinel KQL, sign-in logs exported)", r"""SigninLogs
| where UserPrincipalName in~ ("<bg-account-1>@<tenant>.onmicrosoft.com", "<bg-account-2>@<tenant>.onmicrosoft.com")
| project TimeGenerated, UserPrincipalName, ResultType, AppDisplayName, IPAddress, ConditionalAccessStatus""")],
    "rec": ["ca-break-glass"], "src": S("emerg", "plan", "tmpl"), "marker": "official"},
   {"t": "Roles, naming standard and an export of today's policies",
    "check": "Policy editors use Conditional Access Administrator (ideally activated through PIM), reviewers use Security Reader, every policy follows a numbered naming standard, and a JSON export of all current policies is stored",
    "do": ["Learn lists Security Reader for reading policies and Conditional Access Administrator for creating, changing or restoring soft-deleted policies. Use PIM to activate the editing role just in time.",
           "Name each policy so its purpose is clear without opening it: a sequence number, the apps, the response and the users, for example 'CA01-AllApps-Block-LegacyAuth-AllUsers'. Microsoft suggests the sequence number so you can say 'open CA01' on a call. Policies have no owner attribute, so encode ownership in the name or description.",
           "Export the current set before you change anything. Get-MgIdentityConditionalAccessPolicy needs the Graph permission Policy.Read.All. A deleted policy can be restored within the 30-day soft-delete period, but an export also covers edits."],
    "pit": ["One policy per app quickly becomes unmanageable. Microsoft recommends consolidating policies and targeting All resources where you can.",
            "Combining Block access with All resources in one policy can lock out admins, and some endpoints such as Microsoft Graph cannot be excluded."],
    "code": [("Export all Conditional Access policies to JSON (read-only)", r"""Connect-MgGraph -Scopes 'Policy.Read.All'
Get-MgIdentityConditionalAccessPolicy -All |
  ConvertTo-Json -Depth 10 |
  Set-Content -Path ".\ca-policies-$(Get-Date -Format yyyyMMdd).json" """)],
    "rec": ["ca-production-lockout-mistakes"], "src": S("plan", "getca"), "marker": "official"},
  ]},

 {"id": "foundation", "title": "Phase 1 – Foundation (Microsoft's weeks 1–2)", "time": "1–2 weeks", "deep": False,
  "goal": "Legacy authentication, security info registration and privileged roles are covered by policies that ran in report-only for at least a week before enforcement.",
  "steps": [
   {"t": "Block legacy authentication",
    "check": "A policy for All users and All resources with Client apps = Exchange ActiveSync clients and Other clients and Grant = Block access ran in report-only, legacy sign-ins were traced to owners, then it was switched On",
    "do": ["Protects against: password spray and credential stuffing over protocols that cannot do MFA.",
           "Learn's policy: Users = All users, exclude the emergency group and any account that still must use legacy authentication; Target resources = All resources; Conditions > Client apps = Yes with only Exchange ActiveSync clients and Other clients checked; Grant = Block access; Enable policy = Report-only.",
           "Find legacy use in the sign-in logs (filter on Client app) before you enforce, and give each remaining client an owner and an end date. Licence: Entra ID P1."],
    "pit": ["Printers and scripts that send mail with SMTP AUTH show up here. See the SMTP AUTH guide for the alternatives before you block them.",
            "An exclusion for 'just one legacy account' tends to become permanent. Put an expiry date on it."],
    "rec": ["ca-block-legacy-auth", "ca-report-only-first"], "guides": ["smtp-auth-basic-retirement"], "src": S("legacy", "plan"), "marker": "official"},
   {"t": "Secure security info registration and require phishing-resistant MFA for privileged roles",
    "check": "Registering MFA methods is protected by a policy on the user action Register security information, and privileged Entra built-in roles must use the built-in phishing-resistant MFA strength",
    "do": ["Protects against: an attacker with a stolen password registering their own MFA method, and phishing of admins with methods that can be relayed.",
           "Microsoft's phase 1 lists both: 'Secure the MFA registration (My Security Info) page' for all users and 'Privileged Microsoft Entra built-in roles enforce phishing-resistant methods' for privileged users, both Entra ID P1.",
           "For the admin policy, target the privileged directory roles, Grant = Require authentication strength = Phishing-resistant MFA. Make sure every admin has registered a passkey, Windows Hello for Business or certificate-based authentication before you switch it On.",
           "Rollback: set the policy back to Report-only or Off; exclude a single admin only temporarily."],
    "pit": ["Learn's registration policy requires MFA outside trusted networks. New users need a way to satisfy it: Learn notes that a Temporary Access Pass satisfies the MFA requirement, but it does not work for guest users, so exclude guests as the template does.",
            "Learn describes directory-role targeting as covering users actively assigned the role, and it does not support administrative-unit-scoped or custom roles. Check how this applies to your PIM-eligible admins in the report-only week."],
    "rec": ["entra-sms-voice-retirement-passkeys"], "src": S("plan", "admin_prmfa", "secinfo", "users", "tmpl"), "marker": "official"},
  ]},

 {"id": "core", "title": "Phase 2 – Core authentication (Microsoft's weeks 2–3)", "time": "1–2 weeks", "deep": False,
  "goal": "All users and guests sign in with MFA through an authentication strength, mobile access to corporate data goes through app protection, and device join or registration needs MFA.",
  "steps": [
   {"t": "MFA for all users and guests with an authentication strength",
    "check": "A policy for All users, All resources without app exclusions, Grant = Require authentication strength = Multifactor authentication, ran in report-only for at least one week, then On; a separate policy covers guests",
    "do": ["Learn's policy: Users = All users, exclude the emergency group and, if you use Microsoft Entra Connect or Cloud Sync, the directory synchronisation account; Target resources = All resources with no app exclusions; Grant = Require authentication strength, built-in Multifactor authentication strength; Enable policy = Report-only.",
           "The three built-in strengths are Multifactor authentication strength (least restrictive), Passwordless MFA and Phishing-resistant MFA (most restrictive). Start with MFA for everyone and raise the bar per group later.",
           "Microsoft warns that external authentication methods are currently incompatible with authentication strength; if you use them, use the Require multifactor authentication grant instead."],
    "pit": ["Users who have not registered MFA hit 'User action required' in report-only. Run a registration campaign before enforcing.",
            "Exclude the sync account, not 'all service accounts'. Replace service accounts used in scripts with managed identities, as Learn recommends."],
    "rec": ["ca-require-mfa-copilot"], "src": S("mfa_all", "plan"), "marker": "official"},
   {"t": "App protection on mobile and MFA for device registration",
    "check": "Mobile access requires an Intune app protection policy (not the retired approved client app grant), and joining or registering a device requires MFA through the user action",
    "do": ["Microsoft's phase 2 protects mobile access with 'Require app protection policy' and adds 'Require multifactor authentication for device join and device registration using user action' for all users, both Entra ID P1. Note: the older 'Require approved client app' grant moved to read-only on 30 June 2026 — for new policies, use 'Require app protection policy' only.",
           "Deploy the Intune app protection policies first, then the Conditional Access policy in report-only, so users on unmanaged phones are not blocked before their apps are protected."],
    "pit": ["Learn warns that report-only policies that check device compliance can still prompt Mac, iOS and Android users for a device certificate. Exclude those platforms from report-only compliance policies.",
            "Learn warns that when you use the Register or join devices user action, the device setting Require Multifactor Authentication to register or join devices with Microsoft Entra must be set to No, otherwise the policy is not properly enforced."],
    "rec": ["intune-app-protection-copilot"], "src": S("plan", "devreg", "ro"), "marker": "official"},
  ]},

 {"id": "measure", "title": "Measure in report-only, then enforce", "time": "at least 1 week per policy", "deep": False,
  "goal": "Each policy's report-only result is understood per user group before it is switched On, and the combined effect of all policies has been tested with real test users.",
  "steps": [
   {"t": "Read report-only results, policy impact and What If correctly",
    "check": "For each policy you reviewed Report-only: Success, Failure, User action required and Not applied counts in the sign-in logs or policy impact, and tested exclusions with real test users",
    "do": ["Report-only results in a sign-in event: Success (conditions met and controls satisfied), Failure (conditions met but non-interactive controls not satisfied, for example a block), User action required (the user would be prompted, for example for MFA) and Not applied (conditions not met).",
           "Policy impact (preview) shows the potential impact over 24 hours, 7 days or 1 month for admins with at least Security Reader. The Conditional Access insights and reporting workbook shows the combined impact but needs Entra ID P1 and a Log Analytics workspace receiving sign-in logs.",
           "What If simulates a sign-in for a user, app, platform and client app. Learn notes it does not test Conditional Access service dependencies and only evaluates enabled or report-only policies. It is a check, not a replacement for test users.",
           "Microsoft recommends testing that excluded users really are not prompted, because other policies can still require MFA for them."],
    "pit": ["A report-only 'Failure' on a block policy is the expected result for the traffic you meant to block. Read it per user group, not as a total.",
            "Report-only cannot show what users will do when prompted. Pilot the switch to On with a small group first."],
    "rec": ["ca-report-only-first"], "tools": ["maester"], "src": S("ro", "whatif", "insights", "plan"), "marker": "official"},
   {"t": "Switch to On in rings, with a rollback plan per policy",
    "check": "Each policy went On for a pilot group, then all users, after communication; the rollback (Off or a temporary exclusion) is documented per policy and the emergency accounts were tested after the change",
    "do": ["Microsoft's plan: after policy impact or report-only confirms the settings, move Enable policy from Report-only to On, and communicate the change to users with support resources ready.",
           "Roll back by disabling the policy or excluding a user or group. Learn cautions to use exclusions sparingly and add users back as soon as possible. A deleted policy can be restored within 30 days.",
           "When users report a block, collect user principal name, time, app, client type and the correlation ID from 'More details', then check the sign-in log and What If."],
    "pit": ["Enforcing several policies on the same day makes it hard to tell which one caused the ticket. One policy per change window.",
            "Test the emergency accounts after every enforcement change, not only quarterly."],
    "rec": ["ca-production-lockout-mistakes"], "src": S("plan", "emerg"), "marker": "official"},
  ]},

 {"id": "advanced", "title": "Phase 3 – Advanced protection (Microsoft's weeks 3–4)", "time": "2–4 weeks", "deep": False,
  "goal": "Risk-based policies (P2), device code flow and authentication transfer restrictions and token protection are in place where they fit, each after its own report-only period.",
  "steps": [
   {"t": "Risk-based policies, device code flow, authentication transfer and token protection",
    "check": "High-risk sign-in and high-risk user policies exist (if you have P2), device code flow and authentication transfer are restricted, and token protection is piloted on supported clients",
    "do": ["Microsoft's phase 3: 'Restrict high risk sign-ins' and 'Restrict access to high risk users' (Entra ID P2), 'User sign-in activity uses token protection', 'Restrict device code flow' and 'Authentication transfer is blocked' (Entra ID P1), and PAW policies once you have a PAW strategy.",
           "Device code flow is used by some shared and input-limited devices. Find who uses it in the sign-in logs during the report-only week and exclude only those device accounts, with an owner.",
           "Token protection is generally available for native applications on Windows, enforced for Exchange Online, SharePoint Online and Teams (plus Azure Virtual Desktop and Windows 365 on Windows); browser support is a limited preview. Pilot it with a small group on supported devices."],
    "pit": ["Risk policies without self-service remediation flood the help desk. Pair them with secure password change or a remediation path.",
            "PAW policies need provisioned secure devices first. Microsoft notes this needs significant infrastructure planning."],
    "rec": ["ca-managed-risk-remediation-policy", "ca-risk-based-ai"], "src": S("plan", "tokprot"), "marker": "official"},
   {"t": "Keep the baseline healthy",
    "check": "A quarterly review compares the policy export with the last one, re-checks exclusions and emergency account sign-ins, and records changes",
    "do": ["Export the policy set each quarter and diff it with the previous export. Every exclusion should still have an owner and a reason.",
           "Re-test the emergency accounts, review their sign-in alerts and confirm the exclusion group still contains only them.",
           "Consider an automated test suite (for example Maester) to check the baseline after every change."],
    "pit": ["Exclusion groups grow quietly. Review membership as part of the same quarterly check.",
            "New Microsoft templates and plan updates appear regularly. Re-read the plan page when you review."],
    "rec": [], "tools": ["maester"], "src": S("plan", "emerg", "getca"), "marker": "practical"},
  ]},
]
