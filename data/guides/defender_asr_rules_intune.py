"""Technical guide DRAFT: Microsoft Defender for Endpoint attack surface reduction (ASR) rules deployed with Microsoft Intune, from inventory and Audit mode to Block mode.
ASR rule categories and modes, prerequisites, Intune endpoint security policy settings, device-group targeting, exclusions, event IDs, the ASR rules report, advanced hunting queries and troubleshooting were checked against the linked Microsoft Learn pages on 28 December 2026; nothing was lab-tested.
Security content describes defensive configuration only.
Text in backticks renders as <code>. 'rec' = recipe ids, 'tools' = /tools/ ids, 'guides' = other guide slugs, 'apps' = interactive Tenant Recipes tools."""

SLUG = "defender-asr-rules-intune-audit-to-block"
TIER = "technical"
PUBLISHED = "2026-12-28"
VERIFIED = "2026-12-28"
UPDATED = "2026-12-28"
TITLE = "Microsoft Defender for Endpoint: Attack Surface Reduction (ASR) rules via Intune"
SHORT = "Defender ASR rules via Intune"
DESC = (
    "Deploy Microsoft Defender for Endpoint attack surface reduction (ASR) rules with Intune: inventory and rings, "
    "Audit mode, ASR report and advanced hunting, narrow exclusions, Block mode for standard and other rules, monitoring and rollback. "
    "Verified against Microsoft Learn; not lab-tested."
)
BADGE = "documentation verified against Microsoft Learn (Defender for Endpoint ASR & Intune endpoint security docs); not lab-tested"
SRC_LABEL = "Official sources"
TAGS = ("defender", "asr", "attack-surface-reduction", "intune", "endpoint-security", "windows", "ransomware")
RELATED = ("defender-endpoint-onboarding-intune-edr", "windows-11-cis-hardening", "intune-windows-compliance-require-compliant-device")
HASHTAGS = ("DefenderForEndpoint", "ASR", "Intune", "EndpointSecurity")
TIME_NOTE = (
    "Time estimates are Tenant Recipes planning figures for a mid-size tenant that already has Windows devices onboarded to Defender for Endpoint and managed by Intune. "
    "Allow several weeks of Audit mode per deployment ring so that line-of-business apps, scripts and macros show up in the telemetry before you switch rules to Block."
)
CTA_FIRST = "Start with prerequisites and inventory →"

NOTICE = {
    "title": "What is not verified",
    "text": (
        "Nothing on this page has been lab-tested by Tenant Recipes; ASR rule categories and modes, prerequisites, Intune policy settings, "
        "exclusion behaviour, event IDs, report and advanced hunting details, and troubleshooting steps were checked against the "
        "linked Microsoft Learn pages on 28 December 2026. Steps marked Practical insight are our operational recommendations, "
        "not Microsoft guidance. Intune and Microsoft Defender portal labels change regularly; prefer the linked Microsoft Learn articles if a label differs."
    ),
}

INTRO = [
    "Ransomware and hands-on-keyboard intrusions often start with ordinary Windows behaviour: an Office document that launches a child process, an obfuscated script, or a macro that calls Win32 APIs. Attack surface reduction (ASR) rules in Microsoft Defender Antivirus target exactly these behaviours on Windows devices.",
    "The risk of turning ASR rules on carelessly is broken line-of-business apps. Microsoft's deployment guidance therefore separates the standard protection rules, which can typically go straight to Block or Warn mode, from the other ASR rules, which should be tested in Audit mode first.",
    "This guide follows that guidance with Microsoft Intune as the deployment tool: prerequisites and inventory, Audit mode for a pilot ring, review of the ASR rules report and advanced hunting data, narrow exclusions, a gradual move to Block mode, and ongoing monitoring with a clean rollback path.",
]

NAMING = (
    "Scope: Windows 10/11 and Windows Server devices that use Microsoft Defender Antivirus as the primary antivirus, are onboarded to Microsoft Defender for Endpoint, "
    "and are managed with Microsoft Intune endpoint security policies. ASR rules are a Windows feature and are not available on macOS or Linux. "
    "Tenant Recipes is not affiliated with Microsoft. Test every rule change on a pilot ring before you expand it."
)

HISTORY = [
    ("2026-12-28", "Published technical guide: Defender for Endpoint ASR rules via Intune, from inventory and Audit mode through telemetry review and exclusions to Block mode, monitoring and rollback."),
]


def S(*keys):
    return [L[k] for k in keys]


ML = "https://learn.microsoft.com/en-us/"
L = {
    "overview": ("Attack surface reduction (ASR) rules overview", ML + "defender-endpoint/attack-surface-reduction-rules-overview"),
    "reference": ("Attack surface reduction (ASR) rules reference", ML + "defender-endpoint/attack-surface-reduction-rules-reference"),
    "plan": ("Plan your attack surface reduction (ASR) rules deployment", ML + "defender-endpoint/attack-surface-reduction-rules-deployment-plan"),
    "test": ("Test your attack surface reduction (ASR) rules deployment", ML + "defender-endpoint/attack-surface-reduction-rules-deployment-test"),
    "implement": ("Enable attack surface reduction (ASR) rules", ML + "defender-endpoint/attack-surface-reduction-rules-deployment-implement"),
    "ops": ("Manage and monitor your attack surface reduction (ASR) rules deployment", ML + "defender-endpoint/attack-surface-reduction-rules-deployment-operationalize"),
    "configure": ("Configure attack surface reduction (ASR) rules and exclusions", ML + "defender-endpoint/attack-surface-reduction-rules-configure"),
    "report": ("Attack surface reduction (ASR) rules report in the Microsoft Defender portal", ML + "defender-endpoint/attack-surface-reduction-rules-report"),
    "monitor": ("Monitor attack surface reduction (ASR) rule activity", ML + "defender-endpoint/attack-surface-reduction-rules-monitor"),
    "trouble": ("Troubleshoot attack surface reduction rules", ML + "defender-endpoint/troubleshoot-asr"),
    "tr_assess": ("Tenant Recipes interactive tool: Microsoft 365 Security Self-Assessment", "https://tenantrecipes.com/tools/m365-self-assessment/"),
}

PHASES = [
    {
        "id": "inventory",
        "title": "Prerequisites, inventory and deployment rings",
        "time": "1–3 days",
        "deep": False,
        "goal": "Confirm that devices meet the ASR requirements, inventory the apps, scripts and macros that ASR rules can affect, and define pilot rings and champions.",
        "steps": [
            {
                "t": "Confirm antivirus, cloud protection and version prerequisites",
                "check": "Pilot devices run Microsoft Defender Antivirus in Active mode with real-time and cloud-delivered protection on, and platform, engine and security intelligence versions are current",
                "do": [
                    "ASR rules require Microsoft Defender Antivirus as the primary antivirus on the device, enabled and in Active mode. It must not be in Passive mode, Passive mode with EDR in block mode, limited periodic scanning or Off.",
                    "Real-time protection must be on. Cloud-delivered protection is critical to ASR rule functionality, and some rules need it for EDR alerts and user notifications, so devices must be able to reach the Microsoft Defender Antivirus cloud service.",
                    "Keep the Defender Antivirus platform and engine versions no more than two versions older than the latest release, and keep security intelligence current. Microsoft notes that current versions help reduce ASR false positives.",
                    "ASR rules don't require Microsoft 365 E5, but the ASR rules report needs Defender for Endpoint Plan 2 or Microsoft Defender for Business, and advanced hunting needs Defender for Endpoint Plan 2. Without them, ASR events are available in Windows Event Viewer on each device, and you can centralize them with Windows Event Forwarding.",
                ],
                "pit": [
                    "Devices where a third-party antivirus has put Defender Antivirus into passive mode won't enforce ASR rules as expected. Check the antivirus mode before you blame the policy.",
                ],
                "guides": ["defender-endpoint-onboarding-intune-edr"],
                "apps": [("M365 Security Self-Assessment", "tools/m365-self-assessment/")],
                "rec": [],
                "src": S("overview", "test", "tr_assess"),
                "marker": "official",
            },
            {
                "t": "Inventory line-of-business apps, scripts and macros, and plan rings",
                "check": "A written inventory lists approved apps, shared folders, scripts and Office macros per business unit, and deployment rings and ASR champions are named",
                "do": [
                    "Inventory the approved apps in your organization. Microsoft suggests tools such as the inventory in the Microsoft 365 Apps admin center, and stresses understanding how apps, shared folders, scripts and macros are used in each business unit.",
                    "Note unsigned, internally developed apps and scripts. Microsoft warns that some ASR rules don't work well when these are used frequently, and that ASR rules are harder to deploy if you don't enforce code signing.",
                    "Pick the first business unit by size, the availability of champions, and how widely affected software is used. Name ASR rule champions who can report workflow disruptions, and give them a feedback channel.",
                    "Define deployment rings. Microsoft notes that existing rings for phased Windows updates can often be reused for ASR rules.",
                    "Decide who gathers reports, who receives them, and how new threats or unwanted blocks are escalated. Microsoft's typical split is IT admins for rules and exclusions, SOC analysts for high-priority blocked processes, and the CISO for overall posture.",
                ],
                "pit": [
                    "Skipping the inventory means the first sign of a problem is a helpdesk ticket after Block mode. Audit mode only helps if someone reviews what it recorded.",
                ],
                "rec": [],
                "src": S("plan"),
                "marker": "official",
            },
            {
                "t": "Check for existing ASR settings and conflicting policy sources",
                "check": "You know which ASR rules are already configured on pilot devices and whether Group Policy, Configuration Manager or another profile also sets ASR rules",
                "do": [
                    "Use the Configuration tab of the ASR rules report (https://security.microsoft.com/asr?viewid=configuration) to see devices with rules not configured, in audit mode, in block mode or turned off.",
                    "On a pilot device, list the configured rule IDs and action values with PowerShell (see the code sample). Action 1 is Block, 2 is Audit, 6 is Warn, 0 is Off and 5 is Not configured.",
                    "Avoid configuring the same ASR rules in both Group Policy and Intune. When both configure the same rule, Group Policy takes precedence by default unless MDMWinsOverGP is enabled.",
                    "In Intune, ASR rules from several profiles are merged into a superset per device. Settings that conflict between policies aren't added to the combined policy, so keep one clear ASR policy per ring.",
                ],
                "code": [
                    ["List configured ASR rule IDs and modes on a device (PowerShell)", "$p = Get-MpPreference; 0..([math]::Min($p.AttackSurfaceReductionRules_Ids.Count, $p.AttackSurfaceReductionRules_Actions.Count) - 1) | ForEach-Object { [pscustomobject]@{ Id = $p.AttackSurfaceReductionRules_Ids[$_]; Action = $p.AttackSurfaceReductionRules_Actions[$_] } } | Format-Table -AutoSize"],
                ],
                "pit": [
                    "Microsoft's test guidance says to disable related ASR rules that are currently in Block or Warn mode before you start the testing phase, if applicable. Check the current state first so a pilot doesn't start from an unknown baseline.",
                ],
                "rec": [],
                "src": S("trouble", "report", "configure", "overview", "test"),
                "marker": "official",
            },
        ],
    },
    {
        "id": "audit",
        "title": "Deploy ASR rules in Audit mode with an Intune endpoint security policy",
        "time": "Half a day to create, then 2–4 weeks of audit per ring",
        "deep": True,
        "goal": "Create an Attack Surface Reduction Rules policy in Intune, put the other ASR rules in Audit mode for ring 1, and enable the standard protection rules as Microsoft recommends.",
        "steps": [
            {
                "t": "Create the Attack Surface Reduction Rules policy and assign it to device groups",
                "check": "An endpoint security Attack surface reduction policy with the Attack Surface Reduction Rules profile exists and is assigned to the ring 1 device group",
                "do": [
                    "In the Microsoft Intune admin center, go to `Endpoint security` > `Attack surface reduction` > `Create policy`, select `Windows` as the platform and `Attack Surface Reduction Rules` as the profile.",
                    "Microsoft Intune endpoint security policies are Microsoft's recommended method for distributing ASR rules. Intune requires Microsoft Intune Plan 1.",
                    "Assign the policy to Microsoft Entra device groups, not user groups. Microsoft states that Defender for Endpoint management supports device objects only and that targeting users isn't supported.",
                    "Target the ring 1 device group first: your ASR champions or a small, controlled pilot group.",
                ],
                "pit": [
                    "Assigning the policy to a user group doesn't target devices the way you expect for this policy type. Use device groups.",
                ],
                "rec": [],
                "src": S("configure", "overview", "test"),
                "marker": "official",
            },
            {
                "t": "Set the standard protection rules and put the other rules in Audit mode",
                "check": "Standard protection rules are set as agreed (typically Block), every other ASR rule in scope is set to Audit, and no rule is left in an unintended state",
                "do": [
                    "Microsoft lists three standard protection rules: `Block abuse of exploited vulnerable signed drivers`, `Block credential stealing from the Windows local security authority subsystem` and `Block persistence through WMI event subscription`. Typically, you can enable them in Block or Warn mode without testing, and Microsoft recommends Block mode for them.",
                    "Two exceptions: if you use Microsoft Configuration Manager, don't put the WMI persistence rule in Block or Warn mode through other deployment methods without extensive testing in Audit mode, because the Configuration Manager client relies heavily on WMI. If LSA protection is enabled (recommended, along with Credential Guard), the LSASS credential-stealing rule is redundant.",
                    "Set the other ASR rules to `Audit`. Typically, enable all of them in Audit mode at the same time so you can see which rules everyday business activity triggers. Audit mode doesn't affect users but logs the events.",
                    "Leave rules you don't intend to manage as `Not configured` rather than `Off`. Not configured is functionally equivalent to disabled, but without the potential for rule conflicts.",
                ],
                "pit": [
                    "Setting a rule to `Off` in one policy and to Block in another can cause conflicts when the same device receives both. Prefer `Not configured` for rules a policy shouldn't control.",
                ],
                "guides": ["windows-11-cis-hardening"],
                "rec": [],
                "src": S("overview", "configure"),
                "marker": "official",
            },
        ],
    },
    {
        "id": "telemetry",
        "title": "Review audit telemetry and add narrow exclusions",
        "time": "2–4 weeks per ring",
        "deep": True,
        "goal": "Use the ASR rules report, advanced hunting and event logs to separate real threats from false positives, then add exclusions that are as narrow as possible.",
        "steps": [
            {
                "t": "Review audit events in the ASR rules report and advanced hunting",
                "check": "Every recurring audit detection for ring 1 is classified as a true positive or a false positive, with the file, source app, device and user recorded",
                "do": [
                    "In the Microsoft Defender portal, open `Reports` > `Endpoints` > `Attack surface reduction rules` (https://security.microsoft.com/asr). On the Detections tab, change the Rules filter from `Standard protection` to `All`, and filter `Blocked/Audited?` to `Audited`.",
                    "The details table shows the detected file, rule, source app, device, device group, user and publisher. The table lists at most 200 detected items, so use Export to save the full list to CSV.",
                    "In Defender for Endpoint Plan 2, use advanced hunting on the `DeviceEvents` table. ASR events in advanced hunting are throttled to unique processes seen every hour.",
                    "Defender Vulnerability Management security recommendations can show a User impact value: the percentage of devices that can accept a rule in Block mode without adversely affecting productivity. Microsoft says you must still review Audit mode data and detailed reporting to assess impact accurately.",
                    "On devices without Defender reporting, look for Event ID 1122 (audit mode) in `Applications and Services Logs` > `Microsoft` > `Windows` > `Windows Defender` > `Operational`. Event ID 1121 is block mode, 1129 is a user override in Warn mode, and 5007 is a settings change.",
                ],
                "code": [
                    ["Count ASR rule events by type for the last 30 days (advanced hunting)", "DeviceEvents\n| where Timestamp > ago(30d)\n| where ActionType startswith \"Asr\"\n| summarize EventCount = count() by ActionType"],
                    ["List audited ASR rule events (advanced hunting)", "DeviceEvents\n| where ActionType startswith \"Asr\"\n| where ActionType endswith \"Audited\""],
                ],
                "pit": [
                    "The Detections tab shows only standard protection rules by default. If you don't switch the Rules filter to `All`, audit hits from the other rules stay hidden.",
                ],
                "rec": [],
                "src": S("report", "monitor", "overview", "test", "trouble"),
                "marker": "official",
            },
            {
                "t": "Add per-rule exclusions instead of turning rules off",
                "check": "Each false positive has a documented exclusion limited to the affected rule and the narrowest path, and no broad folder such as a whole drive or user profile is excluded",
                "do": [
                    "Microsoft recommends rule exclusions over turning off rules or switching them back to Audit mode.",
                    "In the Intune policy, set a rule's mode and an `ASR only per rule exclusions` section appears for exclusions that apply to that rule only. Use `Attack surface reduction only exclusions` for exclusions that apply to all ASR rules.",
                    "Prefer per-rule exclusions so one noisy app doesn't weaken every rule. Per-rule exclusions are supported by Group Policy, Intune endpoint security policies and endpoint security policies in the Microsoft Defender portal.",
                    "Remember that not every rule honors Microsoft Defender Antivirus file and folder exclusions, while all ASR rules honor global ASR exclusions, per-rule exclusions and Defender Antivirus process exclusions. Check the exclusion table in the ASR rules overview for the rule you are tuning.",
                    "Use the Add exclusions tab of the ASR rules report to see the expected impact of excluding a file, and `Get selected exclusion paths` to export full paths.",
                ],
                "pit": [
                    "Excluding files or folders can severely reduce ASR protection: excluded files are allowed to run, and no report or event is recorded for them.",
                    "Don't use user environment variables as wildcards in exclusions; use system environment variables. Wildcards can't define a drive letter.",
                    "Exclusions apply only when the application or service starts. A service that is already running can keep triggering detections until it restarts.",
                ],
                "rec": [],
                "src": S("overview", "configure", "test", "report"),
                "marker": "official",
            },
        ],
    },
    {
        "id": "block",
        "title": "Move rules from Audit to Block mode, ring by ring",
        "time": "1–2 weeks per ring",
        "deep": True,
        "goal": "Switch rules to Block mode starting with the rules that triggered fewest events, use Warn mode where it helps, and repeat the audit-review-block cycle for each later ring.",
        "steps": [
            {
                "t": "Transition ring 1 from Audit to Block or Warn",
                "check": "Rules in ring 1 are in Block mode (or Warn where chosen), exclusions are documented, and champion feedback shows no unresolved disruption",
                "do": [
                    "After you have determined the required exclusions from Audit mode, start setting rules to Block or Warn mode. Microsoft says to start with the rule that has the fewest triggered events.",
                    "Review ASR rule activity and champion feedback after each change, and refine or add exclusions as necessary.",
                    "Warn mode lets users select `Unblock` in the warning notification to bypass the block for 24 hours. Use it to see potential disruptions without blocking users outright.",
                    "Know the Warn mode limits: administrator approval is now required to use `Unblock` (introduced in platform version 4.18.26060); `Block credential stealing from the Windows local security authority subsystem` and `Block Office applications from injecting code into other processes` don't support Warn mode; and the `Unblock` option is temporary, not a durable exclusion.",
                ],
                "pit": [
                    "Treating Warn mode as the end state leaves protection dependent on users and administrators clicking through prompts. Plan to move stable rules from Warn to Block.",
                ],
                "rec": [],
                "src": S("implement", "overview", "test"),
                "marker": "official",
            },
            {
                "t": "Expand to the next ring and handle sensitive rules carefully",
                "check": "Each later ring has gone through Audit, review, exclusions and Block, and rules with known side effects were tested in Audit mode before Block",
                "do": [
                    "For each later ring, Microsoft's sequence is: enable rules in Audit mode, review activity, create exclusions, review and refine exclusions, set rules to Block mode, review activity again, and create exclusions as necessary.",
                    "Keep sensitive rules in Audit mode until their telemetry is clean. Examples Microsoft calls out are the WMI persistence rule on Configuration Manager clients, and rules affected by unsigned internal apps and scripts.",
                    "Review the per-rule details in the ASR rules reference before you block a rule that touches management tools, such as process creations from PSExec and WMI commands.",
                ],
                "pit": [
                    "Copying ring 1 settings straight to all devices skips the audit step that catches apps used only in other business units.",
                ],
                "rec": [],
                "src": S("implement", "overview", "plan", "reference"),
                "marker": "official",
            },
        ],
    },
    {
        "id": "operations",
        "title": "Ongoing monitoring, troubleshooting and rollback",
        "time": "1–2 hours per week",
        "deep": False,
        "goal": "Keep reviewing ASR activity, troubleshoot false positives without weakening protection, and roll back a single rule cleanly if it disrupts work.",
        "steps": [
            {
                "t": "Monitor ASR activity on a regular schedule",
                "check": "A named owner reviews ASR detections and configuration on a set schedule, and new exclusions are reviewed for continued need",
                "do": [
                    "Schedule reviews of ASR rule events at a frequency that keeps pace with reported events. Microsoft notes that reviews might be hourly, daily or continuous depending on the size of the organization.",
                    "Use the Configuration tab of the ASR rules report to spot devices where rules are off or not configured, and the device timeline filtered to ASR events for a single device.",
                    "Any protection solution produces some false positives and false negatives, so keep a route for reporting both.",
                ],
                "pit": [
                    "An exclusion added for a temporary project can stay forever. Record why each exclusion exists and review it.",
                ],
                "apps": [("M365 Security Self-Assessment", "tools/m365-self-assessment/")],
                "rec": [],
                "src": S("ops", "report", "monitor", "tr_assess"),
                "marker": "practical",
            },
            {
                "t": "Troubleshoot and roll back a misbehaving rule",
                "check": "Helpdesk and admins can confirm the effective rule modes on a device, move one rule back to Audit mode, and collect diagnostics if Microsoft support is needed",
                "do": [
                    "Confirm the active rules and their action values on the affected device with the PowerShell command in phase 1, and use the Effective settings view on the device page to see which source configured each setting.",
                    "Rollback: use the same method that deployed the rules, the Intune policy, to set only the problematic rule to `Audit`. Audit mode doesn't block files or processes but records what the rule would have done.",
                    "Reproduce the issue, then check Event IDs 1121 (block), 1122 (audit), 1129 (Warn override) and 5007 (settings change) in the Windows Defender Operational log.",
                    "For a confirmed false positive, add the file or path as an exclusion for that rule rather than leaving the rule in Audit mode.",
                    "If the rule still doesn't work as expected, report the false positive or false negative through the Microsoft Security Intelligence submission form, and collect diagnostics with the MDE Client Analyzer (`-v`) or `MpCmdRun.exe -GetFiles` for a support case.",
                ],
                "pit": [
                    "Deleting the whole ASR policy to fix one rule removes protection from every rule on every targeted device. Roll back the single rule to Audit mode instead.",
                    "A rule that was accidentally left in Audit mode explains a false negative: it logs but doesn't block.",
                ],
                "rec": [],
                "src": S("trouble", "implement"),
                "marker": "official",
            },
        ],
    },
]
