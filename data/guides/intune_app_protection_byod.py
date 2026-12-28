"""Technical guide DRAFT: Microsoft Intune App Protection Policies (MAM-WE) for BYOD on iOS and Android, paired with Conditional Access.
Policy levels, settings, conditional launch actions, selective wipe and Conditional Access grant migration were checked against the linked Microsoft Learn pages on 28 December 2026; nothing was lab-tested.
Security content describes defensive configuration only.
Text in backticks renders as <code>. 'rec' = recipe ids, 'tools' = /tools/ ids, 'guides' = other guide slugs, 'apps' = interactive Tenant Recipes tools."""

SLUG = "intune-app-protection-policies-byod"
TIER = "technical"
PUBLISHED = "2026-12-28"
VERIFIED = "2026-12-28"
UPDATED = "2026-12-28"
TITLE = "Intune App Protection Policies (MAM) for BYOD: secure iOS and Android without MDM enrollment"
SHORT = "Intune App Protection (BYOD)"
DESC = (
    "Protect Microsoft 365 data on personal iOS and Android phones without full MDM enrollment. "
    "Build Intune App Protection Policies (MAM-WE) using Microsoft's Level 2 data protection framework, "
    "configure conditional launch and selective wipe, and enforce 'Require app protection policy' in Conditional Access "
    "(replacing the retired 'Require approved client app' grant). Verified against Microsoft Learn; not lab-tested."
)
BADGE = "documentation verified against Microsoft Learn (Intune App Protection & Conditional Access docs); not lab-tested"
SRC_LABEL = "Official sources"
TAGS = ("intune", "mam", "byod", "conditional-access", "mobile-security", "ios", "android")
RELATED = ("conditional-access-baseline-report-only-to-enforced", "intune-windows-compliance-require-compliant-device", "mdca-session-control-unmanaged-devices")
HASHTAGS = ("Intune", "MAM", "ConditionalAccess", "BYOD")
TIME_NOTE = (
    "Time estimates are Tenant Recipes planning figures for a mid-size tenant rolling out MAM-WE to a pilot group first, "
    "then production. Allow extra time for user communication about Microsoft Authenticator (iOS) or Intune Company Portal (Android) broker apps."
)
CTA_FIRST = "Start with prerequisites and scope →"

NOTICE = {
    "title": "What is not verified",
    "text": (
        "Nothing on this page has been lab-tested by Tenant Recipes; policy settings, Data Protection Framework levels, "
        "conditional launch actions, selective wipe steps and the Conditional Access grant migration were checked against the "
        "linked Microsoft Learn pages on 28 December 2026. Steps marked Practical insight are our operational recommendations, "
        "not Microsoft guidance. Intune and Entra portal labels change regularly; prefer the linked Microsoft Learn articles if a label differs."
    ),
}

INTRO = [
    "Most employees check Outlook and Teams on personal iPhones and Android phones. Asking them to enroll personal devices into full MDM often triggers privacy pushback — while leaving mobile access unprotected lets corporate mail, attachments and Copilot chats be copied into personal apps or synced to consumer cloud backups.",
    "Microsoft Intune App Protection Policies (Mobile Application Management without enrollment, or MAM-WE) solve this at the app layer. Instead of taking over the whole phone, Intune protects corporate identity data inside SDK-integrated apps (Outlook, Teams, OneDrive, Edge, Word, Excel, PowerPoint and Copilot) using separate iOS/iPadOS and Android policies.",
    "Pairing MAM-WE with Microsoft Entra Conditional Access closes the loop. Microsoft moved the older 'Require approved client app' grant control to a read-only state on 30 June 2026; new mobile policies must use the 'Require app protection policy' grant control so unmanaged devices can only reach Microsoft 365 through protected apps.",
]

NAMING = (
    "Scope: Microsoft 365 workforce tenants licensed for Microsoft Intune Plan 1 (included in Microsoft 365 Business Premium, E3, E5 or EMS E3/E5) "
    "and Microsoft Entra ID P1 or P2 for Conditional Access enforcement. Tenant Recipes is not affiliated with Microsoft. "
    "Test every policy on a pilot group and run Conditional Access in report-only mode before enforcing."
)

HISTORY = [
    ("2026-12-28", "Published technical guide: Intune App Protection Policies (MAM-WE) for BYOD on iOS and Android, Data Protection Framework Level 2 baseline, selective wipe and Conditional Access enforcement."),
]


def S(*keys):
    return [L[k] for k in keys]


ML = "https://learn.microsoft.com/en-us/"
L = {
    "overview": ("App protection policies overview in Microsoft Intune", ML + "intune/app-management/protection/overview"),
    "create": ("How to create and assign app protection policies in Microsoft Intune", ML + "intune/app-management/protection/create-policy"),
    "dpf": ("Data protection framework using app protection policies (Levels 1, 2 and 3)", ML + "intune/app-management/protection/data-protection-framework"),
    "cond": ("Selectively wipe data using app protection policy conditional launch actions", ML + "intune/app-management/protection/configure-conditional-launch"),
    "wipe": ("How to wipe only corporate data from Intune-managed apps", ML + "intune/app-management/protection/wipe-corporate-data"),
    "mig_app": ("Migrate approved client app to application protection policy in Conditional Access", ML + "entra/identity/conditional-access/migrate-approved-client-app"),
    "ca_grant": ("Conditional Access: Grant controls (Require app protection policy)", ML + "entra/identity/conditional-access/concept-conditional-access-grant"),
    "ca_ro": ("Conditional Access report-only mode and policy impact", ML + "entra/identity/conditional-access/concept-conditional-access-report-only"),
    "emerg": ("Manage emergency access accounts in Microsoft Entra ID", ML + "entra/identity/role-based-access-control/security-emergency-access"),
    "tr_ca_tool": ("Tenant Recipes interactive tool: Conditional Access Policy Reviewer & Baseline Gap Check", "https://tenantrecipes.com/tools/conditional-access-check/"),
    "tr_assess": ("Tenant Recipes interactive tool: Microsoft 365 Security Self-Assessment", "https://tenantrecipes.com/tools/m365-self-assessment/"),
}

PHASES = [
    {
        "id": "prereqs",
        "title": "Prerequisites, licensing and protection level",
        "time": "2–4 hours",
        "deep": False,
        "goal": "Confirm Intune and Entra ID P1 licensing, pick your Data Protection Framework level, and define pilot vs production groups before creating policies.",
        "steps": [
            {
                "t": "Verify licences, admin roles and broker app prerequisites",
                "check": "Target users hold Intune and Entra ID P1+ licences, admins hold Intune Administrator / Conditional Access Administrator, and broker app expectations are documented",
                "do": [
                    "Confirm that every user who will receive an app protection policy has a Microsoft Intune licence (for example Microsoft 365 Business Premium, E3, E5 or EMS E3/E5) and Microsoft Entra ID P1 or P2 for Conditional Access enforcement.",
                    "Use least-privilege roles: Intune Administrator to create and assign app protection policies in the Microsoft Intune admin center (intune.microsoft.com), and Conditional Access Administrator for Entra ID policies.",
                    "Plan for the required authentication broker on personal devices: iOS/iPadOS uses Microsoft Authenticator (without enrolling the device) and Android uses the Intune Company Portal app installed (users do not need to sign in to enroll the device for MAM-WE).",
                    "Create two Entra ID security groups before building policies: a small pilot group (IT and volunteer BYOD users on both iOS and Android) and a break-glass exclusion group for Conditional Access.",
                ],
                "pit": [
                    "Assigning an app protection policy to a device group does not work for unmanaged BYOD phones — app protection policies must be assigned to user groups.",
                    "Users on Android often open Company Portal and tap Sign in to enroll the whole phone by mistake. Include a one-paragraph note in your rollout message explaining that they only install Company Portal and then sign in directly inside Outlook or Teams.",
                ],
                "rec": ["ca-break-glass"],
                "apps": [("M365 Security Self-Assessment", "tools/m365-self-assessment/")],
                "src": S("overview", "create", "emerg", "tr_assess"),
                "marker": "official",
            },
            {
                "t": "Choose your Data Protection Framework level (Level 2 for most BYOD)",
                "check": "A written decision records whether unmanaged BYOD users receive Level 1, Level 2 (recommended default) or Level 3 settings",
                "do": [
                    "Microsoft's Data Protection Framework defines three cumulative configuration levels for iOS and Android app protection policies:",
                    "Level 1 (Enterprise basic data protection): PIN protection, app data encryption, selective wipe and Android device attestation. Entry-level baseline.",
                    "Level 2 (Enterprise enhanced data protection): adds data leakage prevention (restrict cut/copy/paste, Save As, third-party keyboards, org data backup) and minimum OS version requirements. Microsoft recommends Level 2 for most mobile users accessing work data.",
                    "Level 3 (Enterprise high data protection): adds stricter PIN/biometric rules, Mobile Threat Defense integration and tighter offline/OS controls for regulated or high-risk users.",
                    "Start with Level 2 for standard BYOD users and create a separate Level 3 policy only for high-risk roles if you have a clear requirement.",
                ],
                "pit": [
                    "Starting at Level 3 on day one without Mobile Threat Defense deployed causes avoidable lockouts and support tickets. Roll out Level 2 first, verify telemetry, then tighten for high-risk groups.",
                ],
                "rec": ["intune-app-protection-copilot"],
                "src": S("dpf", "create"),
                "marker": "official",
            },
        ],
    },
    {
        "id": "ios-android-policies",
        "title": "Create iOS/iPadOS and Android App Protection Policies",
        "time": "1 day",
        "deep": True,
        "goal": "Build parallel iOS/iPadOS and Android MAM-WE policies targeting unmanaged devices with Level 2 data protection, PIN/biometrics and conditional launch rules.",
        "steps": [
            {
                "t": "Target unmanaged devices and core Microsoft 365 apps",
                "check": "Separate iOS/iPadOS and Android policies exist in Apps > Protection, scoped to Unmanaged devices and all core Microsoft 365 apps",
                "do": [
                    "In the Microsoft Intune admin center, open `Apps` > `Protection` > `Create` and create one policy for `iOS/iPadOS` and one for `Android` (for example `BYOD-iOS-MAM-L2` and `BYOD-Android-MAM-L2`).",
                    "Under `Target to apps on all device types`, select `No` and choose `Unmanaged` if you want distinct rules for personal BYOD phones versus MDM-enrolled corporate devices (or `Yes` if you intentionally want one baseline across both).",
                    "Under `Public apps`, select the Microsoft 365 apps your users actually use: Microsoft Outlook, Microsoft Teams, Microsoft OneDrive, Microsoft Edge, Microsoft 365 Copilot / Office apps (Word, Excel, PowerPoint, SharePoint, Planner) and Microsoft Authenticator where applicable.",
                    "Assign both policies to your pilot user group first. Exclude any dedicated test or break-glass accounts that must remain outside MAM testing.",
                ],
                "pit": [
                    "Forgetting Microsoft Edge in the protected apps list breaks the 'Open web links in Microsoft Edge' control and forces links out to unmanaged Safari or Chrome.",
                    "Assigning two conflicting app protection policies to the same user for the same platform and device type creates unpredictable effective settings. Keep one clear BYOD policy per platform per risk tier.",
                ],
                "rec": ["intune-app-protection-copilot"],
                "src": S("create", "overview"),
                "marker": "official",
            },
            {
                "t": "Configure Data protection (Level 2 DLP controls)",
                "check": "Org data backup is blocked, Save As is restricted to OneDrive/SharePoint, and cut/copy/paste is restricted to policy-managed apps",
                "do": [
                    "Set `Backup org data to iTunes and iCloud backups` (iOS) / `Backup org data to Android backup services` (Android) to `Block`.",
                    "Set `Send org data to other apps` to `Policy managed apps` (or `Policy managed apps with OS sharing` only if your workflow requires OS share sheets), and set `Save copies of org data` to `Block` with `OneDrive for Business` and `SharePoint` allowed under `Allow user to save copies to selected services`.",
                    "Set `Receive data from other apps` to `Policy managed apps` (or `All apps` if users need to attach personal photos into Teams/Outlook — document the trade-off).",
                    "Set `Restrict cut, copy, and paste between other apps` to `Policy managed apps with paste in` (allows copying from personal apps into work apps, blocks copying corporate data out to personal apps) or `Policy managed apps` for stricter isolation.",
                    "Set `Encrypt org data` to `Require` (Android; iOS uses device-level encryption with app-level protection), `Block` `Third party keyboards` (iOS) and `Send notifications org data` to `Block org data` if you want lock-screen privacy.",
                    "Set `Restrict web content transfer with other apps` to `Microsoft Edge` so links clicked inside Outlook or Teams open in a managed Edge work profile instead of unmanaged personal browsers.",
                ],
                "pit": [
                    "Blocking `Receive data from other apps` completely stops field staff from attaching a camera photo to a Teams chat or Outlook email. Verify whether `Policy managed apps with paste in` + `All apps` inbound fits your users before going company-wide.",
                ],
                "rec": ["intune-app-protection-copilot"],
                "src": S("dpf", "create", "overview"),
                "marker": "official",
            },
            {
                "t": "Configure Access requirements (PIN, biometrics and recheck timers)",
                "check": "App PIN is required with biometric unlock allowed, and recheck timers match Level 2 guidance",
                "do": [
                    "Set `PIN for access` to `Require`, `PIN type` to `Numeric`, `Simple PIN` to `Block` (blocks 1111, 1234), and `Minimum PIN length` to `6`.",
                    "Allow `Touch ID` / `Face ID` (iOS) and `Biometric` (Android) instead of PIN for daily usability, while setting `Override biometrics with PIN after timeout` (for example 720 minutes / 12 hours) so the PIN is periodically verified.",
                    "Set `Recheck the access requirements after (minutes of inactivity)` to `30` minutes so switching back to Outlook after a break re-prompts Face ID / fingerprint / PIN.",
                    "Require `Work or school account credentials for access` only if your security policy demands it — for most BYOD deployments, PIN/biometric combined with Entra ID token lifetimes and Conditional Access MFA gives much better usability.",
                ],
                "pit": [
                    "Setting inactivity timeout to 1–5 minutes frustrates users who switch between Outlook and Authenticator during MFA prompts. 30 minutes is the practical Level 2 balance.",
                ],
                "rec": [],
                "src": S("dpf", "create"),
                "marker": "official",
            },
            {
                "t": "Configure Conditional launch (jailbreak/root, minimum OS and offline wipe)",
                "check": "Jailbroken/rooted devices are blocked, minimum OS versions are set, and offline grace period blocks then wipes corporate data",
                "do": [
                    "Under `App conditions`: keep `Max PIN attempts` at `5` -> `Reset PIN`; set `Offline grace period` to `720` minutes (12 hours) -> `Block access`, and add a second `Offline grace period` row at `90` days -> `Wipe data` (adjust to 30–90 days to match your offboarding policy).",
                    "Under `Device conditions`: set `Jailbroken/rooted devices` -> `Block access` (and on Android, set `Google Play Integrity` device attestation per Microsoft's Data Protection Framework: `Basic integrity` for Level 1/2 or `Basic integrity & certified devices` for stricter control).",
                    "Set `Min OS version` to a supported iOS/iPadOS and Android version (using `Warn` first during pilot if you have older BYOD phones, then `Block access` once users have upgraded).",
                    "Remember that conditional launch `Wipe data` only wipes corporate data inside Intune-managed apps — it never factory-resets the user's personal phone.",
                ],
                "pit": [
                    "Setting an aggressive `Min OS version` -> `Block access` on day one without checking the App Protection Status report can lock out employees on older personal Android phones. Start with `Warn` for two weeks, review the report, then switch to `Block access`.",
                ],
                "rec": [],
                "src": S("cond", "dpf"),
                "marker": "official",
            },
        ],
    },
    {
        "id": "conditional-access",
        "title": "Enforce MAM-WE with Conditional Access",
        "time": "1–2 weeks (including report-only)",
        "deep": True,
        "goal": "Create a Conditional Access policy requiring an Intune app protection policy on iOS and Android, test in report-only mode, and audit your CA policy JSON for gaps.",
        "steps": [
            {
                "t": "Build the Conditional Access policy using 'Require app protection policy'",
                "check": "A Conditional Access policy targets iOS and Android for Office 365 / M365 apps, excludes emergency access accounts, requires an app protection policy, and starts in Report-only",
                "do": [
                    "Sign in to the Microsoft Entra admin center (`entra.microsoft.com`) as at least a `Conditional Access Administrator` and open `Entra ID` > `Conditional Access` > `Policies` > `New policy`.",
                    "Assignments -> `Users`: target your pilot group first (later `All users`), and under `Exclude` add your emergency access (break-glass) group.",
                    "Target resources: select `Office 365` (or the specific Microsoft 365 cloud apps supported by app protection policies).",
                    "Conditions -> `Device platforms`: include `Android` and `iOS`. Under `Client apps`: select `Mobile apps and desktop clients` (and optionally create a companion policy or MDCA session control for mobile browser access).",
                    "Access controls -> `Grant`: select `Grant access` and check `Require app protection policy` (and `Require multifactor authentication` if not already enforced by your all-users MFA policy). Do NOT use `Require approved client app` — Microsoft moved that control to read-only on 30 June 2026.",
                    "Set `Enable policy` to `Report-only` and save. Keep it in report-only for at least one week while checking sign-in logs.",
                ],
                "pit": [
                    "If you still have legacy Conditional Access policies using only `Require approved client app`, Microsoft Learn states those policies moved to a read-only state on 30 June 2026 (they still enforce if enabled, and can be disabled/deleted, but cannot be edited). Create a fresh policy with `Require app protection policy`, verify in report-only, enable it, then disable the legacy policy.",
                    "Enabling `Require app protection policy` before users are assigned an Intune App Protection Policy blocks them immediately from Outlook and Teams mobile.",
                ],
                "rec": ["ca-report-only-first", "ca-production-lockout-mistakes"],
                "guides": ["conditional-access-baseline-report-only-to-enforced"],
                "apps": [("Conditional Access Policy Reviewer", "tools/conditional-access-check/")],
                "src": S("mig_app", "ca_grant", "ca_ro", "tr_ca_tool"),
                "marker": "official",
            },
            {
                "t": "Verify report-only impact and audit your CA JSON for gaps",
                "check": "Sign-in logs show pilot iOS and Android users passing the report-only policy, and the exported CA policy JSON passes baseline gap checks",
                "do": [
                    "After pilot users sign in to Outlook and Teams on iOS and Android, check `Microsoft Intune admin center` > `Apps` > `Monitor` > `App protection status` to verify every pilot user shows a `Checked in` status for the new MAM policy.",
                    "In Entra ID, open `Monitoring & health` > `Sign-in logs` and check the `Report-only` tab for mobile sign-ins. Confirm expected users evaluate as `Success` rather than `Failure`.",
                    "Export your Conditional Access policies via Microsoft Graph (`Get-MgIdentityConditionalAccessPolicy`) and paste the JSON into Tenant Recipes' client-side Conditional Access Policy Reviewer (`/tools/conditional-access-check/`, runs 100% in your browser) to confirm break-glass exclusions, legacy auth blocking and mobile grant controls have no blind spots.",
                    "Once pilot sign-ins are clean, switch the Conditional Access policy from `Report-only` to `On` for the pilot group, verify on one iOS and one Android device, then expand both the Intune MAM assignment and the CA policy to production users.",
                ],
                "pit": [
                    "Native Apple Mail on iOS does not support Intune App Protection Policies. Once you enforce `Require app protection policy`, users still using Apple Mail will be blocked and must move to Microsoft Outlook for iOS — communicate this before switching from Report-only to On.",
                ],
                "code": [
                    ("Export Conditional Access policies to JSON for offline review (Microsoft Graph PowerShell)", r"""Connect-MgGraph -Scopes "Policy.Read.All"
Get-MgIdentityConditionalAccessPolicy -All | ConvertTo-Json -Depth 10 | Out-File -FilePath .\ca-policies.json -Encoding utf8""")
                ],
                "rec": ["ca-report-only-first"],
                "apps": [("Conditional Access Policy Reviewer", "tools/conditional-access-check/")],
                "src": S("ca_ro", "mig_app", "tr_ca_tool"),
                "marker": "practical",
            },
        ],
    },
    {
        "id": "operations",
        "title": "Selective wipe, offboarding and monitoring",
        "time": "2 hours setup, ongoing",
        "deep": False,
        "goal": "Prove you can selectively wipe corporate data from a lost or departing employee's personal phone without touching personal photos or apps.",
        "steps": [
            {
                "t": "Test a selective wipe on a pilot BYOD device",
                "check": "An App selective wipe request removes corporate mail and files from Outlook/Teams/OneDrive on a test device while leaving personal data untouched",
                "do": [
                    "In the Microsoft Intune admin center, open `Apps` > `App selective wipe` > `Create wipe request`.",
                    "Select the pilot user and the specific unmanaged device, then click `Create`. The next time each Intune-managed app checks in, Intune removes only the corporate account and its cached org data.",
                    "Verify in `Apps` > `App selective wipe` that the request status transitions from `Pending` to `Success`, and confirm on the test phone that personal photos, personal email accounts and personal apps are unaffected.",
                    "Add `Create Intune App selective wipe request` alongside `Revoke Entra ID sign-in sessions` to your standard employee offboarding and lost-device runbook.",
                ],
                "pit": [
                    "Deleting a user's Entra ID account before the selective wipe completes prevents the app from checking in to receive the wipe command. Block sign-in and revoke sessions, issue the selective wipe (or rely on conditional launch offline wipe), and only delete the user later per your retention policy.",
                ],
                "rec": [],
                "src": S("wipe", "cond"),
                "marker": "official",
            },
            {
                "t": "Monitor App Protection Status and OS compliance monthly",
                "check": "A recurring monthly review checks Intune App protection status reports and raises Min OS version as Apple and Google drop security updates",
                "do": [
                    "Open `Apps` > `Monitor` > `App protection status` in Intune to track `Assigned users` vs `Checked in` users across iOS and Android.",
                    "Review any users flagged on unsupported OS versions before bumping `Min OS version` in Conditional launch.",
                    "Re-run Tenant Recipes' M365 Security Self-Assessment (`/tools/m365-self-assessment/`) quarterly to track mobile data protection alongside identity, Defender and Purview controls.",
                ],
                "pit": [
                    "Leaving `Min OS version` frozen for years quietly erodes BYOD security as unpatched phones stay able to cache corporate mail.",
                ],
                "rec": [],
                "apps": [("M365 Security Self-Assessment", "tools/m365-self-assessment/")],
                "src": S("overview", "cond", "tr_assess"),
                "marker": "practical",
            },
        ],
    },
    {
        "id": "rollback",
        "title": "Troubleshooting and rollback",
        "time": "30 minutes",
        "deep": False,
        "goal": "Know how to diagnose blocked mobile sign-ins quickly and roll back cleanly without leaving data exposed.",
        "steps": [
            {
                "t": "Diagnose common MAM-WE and Conditional Access failures",
                "check": "Helpdesk knows how to read Entra sign-in logs for app protection failures and verify Intune policy check-in",
                "do": [
                    "If a user is blocked with a message asking for an approved or protected app: verify they are signing in through Microsoft Outlook / Teams / Edge (not Apple Mail or native Android Mail), that Microsoft Authenticator (iOS) or Company Portal (Android) is installed, and that the user is in the Intune App Protection Policy assignment group.",
                    "If a user is in the Intune group but Conditional Access still blocks them: check `Apps` > `Monitor` > `App protection status` — new policy assignments can take up to 30 minutes to apply on first check-in.",
                    "Rollback: if a widespread outage occurs during rollout, switch the Conditional Access policy back to `Report-only` first (this immediately stops blocking while keeping Intune App Protection Policies active on already-protected apps). Never disable your break-glass exclusions.",
                ],
                "pit": [
                    "Deleting the Intune App Protection Policy to troubleshoot a Conditional Access block removes DLP controls for everyone. Always troubleshoot by setting the Conditional Access policy to `Report-only` first.",
                ],
                "rec": ["ca-production-lockout-mistakes"],
                "guides": ["conditional-access-baseline-report-only-to-enforced"],
                "src": S("overview", "ca_ro", "mig_app"),
                "marker": "practical",
            },
        ],
    },
]
