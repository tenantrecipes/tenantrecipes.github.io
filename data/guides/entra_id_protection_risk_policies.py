"""Technical guide DRAFT: Microsoft Entra ID Protection — configuring user risk and sign-in risk Conditional Access policies without breaking normal work.
Licensing, separate policy requirement, 'Require risk remediation', mandatory sign-in frequency, hybrid password writeback and investigation workflows were checked against the linked Microsoft Learn pages on 28 December 2026; nothing was lab-tested.
Security content describes defensive configuration only.
Text in backticks renders as <code>. 'rec' = recipe ids, 'tools' = /tools/ ids, 'guides' = other guide slugs, 'apps' = interactive Tenant Recipes tools."""

SLUG = "entra-id-protection-risk-policies"
TIER = "technical"
PUBLISHED = "2026-12-28"
VERIFIED = "2026-12-28"
UPDATED = "2026-12-28"
TITLE = "Microsoft Entra ID Protection: configure user risk and sign-in risk Conditional Access policies"
SHORT = "Entra ID Protection risk policies"
DESC = (
    "Turn Microsoft Entra ID Protection detections into automated self-remediation with Conditional Access. "
    "Configure separate sign-in risk (Medium and above -> MFA) and user risk (High -> Require risk remediation) policies, "
    "set up trusted locations and hybrid password writeback, roll out via report-only mode, and audit your CA policies without locking users out. "
    "Verified against Microsoft Learn; not lab-tested."
)
BADGE = "documentation verified against Microsoft Learn (Entra ID Protection & Conditional Access docs); not lab-tested"
SRC_LABEL = "Official sources"
TAGS = ("entra", "id-protection", "conditional-access", "risk-policies", "zero-trust", "mfa")
RELATED = ("conditional-access-baseline-report-only-to-enforced", "entra-phishing-resistant-mfa-passkeys", "entra-pim-admin-roles-just-in-time")
HASHTAGS = ("EntraID", "IDProtection", "ConditionalAccess", "ZeroTrust")
TIME_NOTE = (
    "Time estimates are Tenant Recipes planning figures for a mid-size tenant with Entra ID P2. "
    "Plan at least 1–2 weeks in report-only mode to tune trusted network locations and catch VPN or travel false positives before enforcing."
)
CTA_FIRST = "Start with prerequisites and trusted locations →"

NOTICE = {
    "title": "What is not verified",
    "text": (
        "Nothing on this page has been lab-tested by Tenant Recipes; licensing requirements, risk policy settings, "
        "'Require risk remediation' behaviour, mandatory sign-in frequency and Graph PowerShell cmdlets were checked against "
        "the linked Microsoft Learn pages on 28 December 2026. Steps marked Practical insight are our operational recommendations, "
        "not Microsoft guidance. Portal menus in entra.microsoft.com evolve frequently; prefer the linked Microsoft Learn articles if a label differs."
    ),
}

INTRO = [
    "Stolen session tokens, leaked credentials and anonymous-IP sign-ins happen faster than any SOC analyst can manually click 'Revoke sessions'. Microsoft Entra ID Protection scores both individual sign-ins (sign-in risk) and accounts over time (user risk), but detections alone only generate reports unless you wire them into Conditional Access.",
    "Well-designed risk-based Conditional Access policies let legitimate users self-remediate — completing MFA for an unusual sign-in or performing a secure password change / session reauthentication when user risk hits High — while automatically stopping attackers who lack the second factor.",
    "This guide walks through Microsoft's current Conditional Access risk policy pattern: prerequisites (Entra ID P2, MFA registration, hybrid password writeback and trusted locations), two strictly separate policies (sign-in risk and user risk), report-only validation, and SOC investigation and unblocking workflows.",
]

NAMING = (
    "Scope: Microsoft Entra ID workforce tenants with Microsoft Entra ID P2 or Microsoft Entra Suite (required for full ID Protection risk-based Conditional Access policies). "
    "Workload identity risk policies are licensed separately and out of scope here. Tenant Recipes is not affiliated with Microsoft. "
    "Always exclude emergency access accounts and run new policies in report-only mode first."
)

HISTORY = [
    ("2026-12-28", "Published technical guide: Microsoft Entra ID Protection user risk and sign-in risk Conditional Access policies, self-remediation prerequisites, report-only rollout and SOC investigation workflow."),
]


def S(*keys):
    return [L[k] for k in keys]


ML = "https://learn.microsoft.com/en-us/"
L = {
    "idp_ov": ("What is Microsoft Entra ID Protection? (detections and licences)", ML + "entra/id-protection/overview-identity-protection"),
    "idp_cfg": ("Configure and enable risk policies in Microsoft Entra ID Protection", ML + "entra/id-protection/howto-identity-protection-configure-risk-policies"),
    "ca_signin": ("Conditional Access: Require multifactor authentication for elevated sign-in risk", ML + "entra/identity/conditional-access/policy-risk-based-sign-in"),
    "ca_user": ("Conditional Access: Require remediation for risky users", ML + "entra/identity/conditional-access/policy-risk-based-user"),
    "remediate": ("Remediate risks and unblock users in Microsoft Entra ID Protection", ML + "entra/id-protection/howto-identity-protection-remediate-unblock"),
    "investigate": ("How to investigate risk with Microsoft Entra ID Protection", ML + "entra/id-protection/howto-identity-protection-investigate-risk"),
    "ca_ro": ("Conditional Access report-only mode and policy impact", ML + "entra/identity/conditional-access/concept-conditional-access-report-only"),
    "emerg": ("Manage emergency access accounts in Microsoft Entra ID", ML + "entra/identity/role-based-access-control/security-emergency-access"),
    "get_risky": ("Get-MgRiskyUser (Microsoft.Graph.Identity.SignIns)", ML + "powershell/module/microsoft.graph.identity.signins/get-mgriskyuser?view=graph-powershell-1.0"),
    "tr_ca_tool": ("Tenant Recipes interactive tool: Conditional Access Policy Reviewer & Baseline Gap Check", "https://tenantrecipes.com/tools/conditional-access-check/"),
    "tr_assess": ("Tenant Recipes interactive tool: Microsoft 365 Security Self-Assessment", "https://tenantrecipes.com/tools/m365-self-assessment/"),
}

PHASES = [
    {
        "id": "prereqs",
        "title": "Prerequisites: licensing, self-remediation and trusted locations",
        "time": "1–2 days",
        "deep": False,
        "goal": "Ensure users can actually self-remediate before any risk policy is enforced, and configure trusted network locations to cut false positives.",
        "steps": [
            {
                "t": "Verify Entra ID P2 licensing, MFA registration and hybrid password writeback",
                "check": "Covered users hold Entra ID P2 / Entra Suite, are registered for MFA, and hybrid synced tenants have SSPR password writeback enabled",
                "do": [
                    "Confirm that users in scope hold a `Microsoft Entra ID P2` or `Microsoft Entra Suite` licence (required for full Microsoft Entra ID Protection features and risk-based Conditional Access policies).",
                    "Verify that users are already registered for Microsoft Entra multifactor authentication before enabling risk policies. Microsoft Learn notes that sign-in risk policies prevent users from registering MFA during a risky session — unregistered users are blocked and need administrator help.",
                    "If your tenant syncs users from on-premises Active Directory (Entra Connect Sync or Cloud Sync), confirm that self-service password reset (SSPR) with `Password writeback` is enabled and tested so hybrid users can complete a secure password change during user-risk remediation.",
                    "Confirm your emergency access (break-glass) exclusion group is populated and tested before creating any Conditional Access policy.",
                ],
                "pit": [
                    "Enforcing a user risk policy in a hybrid AD tenant without password writeback leaves flagged hybrid users unable to self-remediate, flooding the helpdesk.",
                    "Remember that a normal 'I know my password' password change outside the risky-user remediation flow does NOT clear user risk — the user must complete the secure password change prompted by the risk policy (or an admin must remediate/dismiss the risk).",
                ],
                "rec": ["ca-break-glass"],
                "guides": ["conditional-access-baseline-report-only-to-enforced"],
                "src": S("idp_ov", "idp_cfg", "ca_signin", "emerg"),
                "marker": "official",
            },
            {
                "t": "Configure named trusted network locations to reduce false positives",
                "check": "Corporate office and VPN egress public IP ranges are defined as trusted Named Locations in Conditional Access",
                "do": [
                    "In the Microsoft Entra admin center (`entra.microsoft.com`), open `Entra ID` > `Conditional Access` > `Named locations`.",
                    "Add your static corporate office and VPN egress IPv4/IPv6 ranges as `IP ranges location` and mark them as `Trusted location`.",
                    "Microsoft Entra ID Protection uses configured trusted network locations in selected risk detections to reduce false positives from shared corporate NAT gateways.",
                    "Review existing `Risk detections` (`Entra ID` > `ID Protection` > `Risk detections`) over the past 30 days to spot noisy proxy/VPN IPs before deploying policies.",
                ],
                "pit": [
                    "Never mark dynamic residential IP ranges or broad third-party cloud IP blocks as trusted locations — only static egress IPs you control.",
                ],
                "rec": [],
                "src": S("idp_cfg", "investigate"),
                "marker": "official",
            },
        ],
    },
    {
        "id": "signin-risk",
        "title": "Build the Sign-in risk Conditional Access policy",
        "time": "1–2 hours + 1 week report-only",
        "deep": True,
        "goal": "Challenge Medium and High risk sign-ins with MFA and mandatory per-session reauthentication, strictly separate from user risk.",
        "steps": [
            {
                "t": "Create a dedicated Sign-in risk policy (do not combine with User risk)",
                "check": "A standalone Conditional Access policy targets All users (excluding break-glass), All resources, Sign-in risk Medium & High, Grant Require MFA, Session Sign-in frequency Every time, in Report-only mode",
                "do": [
                    "Microsoft Learn explicitly warns: do NOT combine `Sign-in risk` and `User risk` conditions in the same Conditional Access policy. Create two separate policies so each risk type triggers the right remediation.",
                    "Sign in as at least `Conditional Access Administrator` and open `Entra ID` > `Conditional Access` > `Policies` > `New policy` (for example `CA-Risk-SignIn-MediumHigh-MFA`).",
                    "Assignments -> `Users`: include `All users` (or your pilot group first) and under `Exclude` add your emergency access (break-glass) group and any documented non-interactive service accounts that cannot perform MFA.",
                    "Target resources: select `All resources (formerly 'All cloud apps')`.",
                    "Conditions -> `Sign-in risk`: set `Configure` to `Yes` and select `High` and `Medium` (Microsoft's standard recommendation; `Low` generates significantly more prompts).",
                    "Access controls -> `Grant`: select `Grant access` and check `Require multifactor authentication` (or `Require authentication strength` if you want phishing-resistant MFA for high-risk admins).",
                    "Access controls -> `Session`: check `Sign-in frequency` and set it to `Every time` so a risky sign-in cannot silently reuse an older MFA claim.",
                    "Set `Enable policy` to `Report-only` and click `Create`.",
                ],
                "pit": [
                    "Combining User risk and Sign-in risk inside one policy causes the policy to match only when BOTH conditions are true simultaneously — missing most real attacks.",
                    "Targeting only a subset of apps (instead of `All resources`) lets an attacker with a risky session pivot to uncovered Microsoft 365 services.",
                ],
                "rec": ["ca-risk-based-ai", "ca-sign-in-frequency-ai", "ca-report-only-first"],
                "apps": [("Conditional Access Policy Reviewer", "tools/conditional-access-check/")],
                "src": S("idp_cfg", "ca_signin", "ca_ro", "tr_ca_tool"),
                "marker": "official",
            },
        ],
    },
    {
        "id": "user-risk",
        "title": "Build the User risk Conditional Access policy",
        "time": "1–2 hours + 1 week report-only",
        "deep": True,
        "goal": "Automatically require risk remediation when an account reaches High user risk, covering both password-based and passwordless users.",
        "steps": [
            {
                "t": "Create a dedicated User risk policy with 'Require risk remediation'",
                "check": "A standalone Conditional Access policy targets All users (excluding break-glass), All resources, User risk High, Grant Require risk remediation, Session Sign-in frequency Every time, in Report-only mode",
                "do": [
                    "In `Entra ID` > `Conditional Access` > `Policies` > `New policy`, create a second, separate policy (for example `CA-Risk-User-High-Remediation`).",
                    "Assignments -> `Users`: include `All users` (or pilot group first) and under `Exclude` add your emergency access (break-glass) group.",
                    "Target resources: select `All resources (formerly 'All cloud apps')`.",
                    "Conditions -> `User risk`: set `Configure` to `Yes` and select `High` (Microsoft's recommended threshold to avoid excessive false-positive password resets).",
                    "Access controls -> `Grant`: select `Grant access` and choose `Require risk remediation`. Microsoft Learn documents that this control covers both passwordless users (revokes sessions and forces reauthentication) and password-based users (prompts for MFA plus a secure password change).",
                    "Access controls -> `Session`: confirm `Sign-in frequency` -> `Every time` is applied (Microsoft Learn notes this session control is automatically applied and mandatory for user risk remediation).",
                    "Set `Enable policy` to `Report-only` and click `Create`.",
                ],
                "pit": [
                    "Do not interpret report-only results on a user risk policy as cleared risk — report-only logs what WOULD happen without remediating the account.",
                    "Keep legacy Identity Protection risk policies turned off once you manage risk through Conditional Access so you do not have overlapping, hard-to-debug rules.",
                ],
                "rec": ["ca-managed-risk-remediation-policy", "ca-report-only-first"],
                "guides": ["entra-phishing-resistant-mfa-passkeys"],
                "apps": [("Conditional Access Policy Reviewer", "tools/conditional-access-check/")],
                "src": S("idp_cfg", "ca_user", "remediate", "tr_ca_tool"),
                "marker": "official",
            },
        ],
    },
    {
        "id": "validate-enforce",
        "title": "Report-only validation, CA audit and staged enforcement",
        "time": "1–2 weeks",
        "deep": False,
        "goal": "Measure policy impact, audit your full Conditional Access policy set for blind spots, and enforce safely.",
        "steps": [
            {
                "t": "Review report-only logs and audit your CA JSON with Tenant Recipes' tool",
                "check": "One week of report-only sign-in logs shows expected triggers with no unexpected break-glass or service-account hits, and CA JSON passes baseline review",
                "do": [
                    "After 7–14 days in `Report-only`, review `Entra ID` > `Monitoring & health` > `Sign-in logs` (filter by your two new risk policies in the Report-only tab) and `Conditional Access` > `Insights and reporting`.",
                    "Export your tenant's Conditional Access policies with Microsoft Graph PowerShell and review them locally in Tenant Recipes' browser-only Conditional Access Policy Reviewer (`/tools/conditional-access-check/`) to verify that both risk policies exist, are separated, exclude break-glass accounts, and pair cleanly with your baseline MFA and legacy-auth block policies.",
                    "Switch `CA-Risk-SignIn-MediumHigh-MFA` from `Report-only` to `On` first (lower friction), monitor helpdesk tickets for 48 hours, then switch `CA-Risk-User-High-Remediation` to `On`.",
                ],
                "pit": [
                    "Switching both risk policies to `On` on a Friday afternoon without briefing the helpdesk on how to unblock an unregistered user turns routine remediation into an escalation.",
                ],
                "code": [
                    ("Check current risky users and export CA policies for review (Microsoft Graph PowerShell)", r"""Connect-MgGraph -Scopes "IdentityRiskyUser.Read.All","Policy.Read.All"

# List currently at-risk users before enforcing
Get-MgRiskyUser -Filter "riskState eq 'atRisk'" -All |
  Select-Object UserPrincipalName, RiskLevel, RiskState, RiskLastUpdatedDateTime |
  Format-Table -AutoSize

# Export Conditional Access policies to review in /tools/conditional-access-check/
Get-MgIdentityConditionalAccessPolicy -All |
  ConvertTo-Json -Depth 10 | Out-File -FilePath .\ca-policies.json -Encoding utf8""")
                ],
                "rec": ["ca-report-only-first", "ca-production-lockout-mistakes"],
                "apps": [("Conditional Access Policy Reviewer", "tools/conditional-access-check/"), ("M365 Security Self-Assessment", "tools/m365-self-assessment/")],
                "src": S("ca_ro", "get_risky", "tr_ca_tool", "tr_assess"),
                "marker": "practical",
            },
        ],
    },
    {
        "id": "soc-ops",
        "title": "SOC investigation, manual remediation and rollback",
        "time": "1 hour setup, ongoing",
        "deep": False,
        "goal": "Give security and helpdesk teams a clear runbook for investigating risky users, unblocking legitimate users and confirming compromises.",
        "steps": [
            {
                "t": "Establish the investigate -> confirm or dismiss runbook",
                "check": "SOC/admins have a documented workflow for Risky users, Risky sign-ins and SIEM forwarding, plus a clean rollback step",
                "do": [
                    "Route Entra ID Protection diagnostic logs (`RiskyUsers`, `UserRiskEvents`, `RiskyServicePrincipals`) to Microsoft Sentinel or your SIEM so high-risk events create alerts even when self-remediation succeeds.",
                    "When investigating a flagged account in `Entra ID` > `ID Protection` > `Risky users`, inspect the linked `Risk detections` and `Sign-in logs` before clicking `Dismiss user risk` (false positive) or `Confirm user compromised` (true positive).",
                    "Remember that confirming a user compromised sets user risk to `High`, revokes sessions and triggers your user-risk policy; dismissing risk clears the risk state and feeds back into ID Protection's detection tuning.",
                    "Rollback: if a network change (such as a new unconfigured corporate VPN egress) triggers a wave of false-positive risk detections, add the new static egress IP to `Named locations` (Trusted) first. Only switch the risk policy back to `Report-only` temporarily if legitimate users are broadly impacted while you fix the network list.",
                ],
                "pit": [
                    "Habitually clicking `Dismiss user risk` without checking sign-in logs and inbox rules lets an attacker keep persistence after a real credential theft.",
                ],
                "rec": ["ca-managed-risk-remediation-policy"],
                "guides": ["microsoft-365-audit-log-incident-ready"],
                "src": S("investigate", "remediate", "idp_ov"),
                "marker": "official",
            },
        ],
    },
]
