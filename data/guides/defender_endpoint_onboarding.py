"""Technical guide DRAFT: onboard Windows devices to Microsoft Defender for Endpoint with Intune EDR policy, verify them and keep the sensor healthy.
Procedures were checked against Microsoft Learn (Intune EDR policy, Defender for Endpoint minimum requirements, connectivity, detection test, unhealthy sensors, EDR in block mode, antivirus compatibility, offboarding) on 14 December 2026, linked per step; nothing was lab-tested.
Security content describes what is exposed and how to protect it; it never describes how to exploit anything.
Text in backticks renders as <code>. 'rec' = recipe ids, 'tools' = /tools/ ids, 'guides' = other guide slugs."""

SLUG = "defender-endpoint-onboarding-intune-edr"
TIER = "technical"
PUBLISHED = "2026-12-14"  # draft date; set real publish date on approval
VERIFIED = "2026-12-14"
TITLE = "Onboard Windows to Defender for Endpoint with Intune: EDR policy, verification and sensor health"
SHORT = "Defender for Endpoint onboarding via Intune"
DESC = ("Get every Intune-managed Windows device onboarded to Microsoft Defender for Endpoint: licences and roles, the Intune connection, the preconfigured or custom EDR onboarding policy, "
        "network requirements, verifying onboarding, antivirus mode and EDR in block mode, fixing inactive and misconfigured sensors, and offboarding retired devices. Documentation verified; not lab-tested.")
BADGE = "documentation verified against Microsoft Learn; not lab-tested"
SRC_LABEL = "Primary sources"
TAGS = ("defender-for-endpoint", "intune", "edr", "windows", "endpoint-security")
RELATED = ("intune-windows-compliance-require-compliant-device", "windows-11-cis-hardening", "microsoft-365-audit-log-incident-ready")
HASHTAGS = ("DefenderForEndpoint", "Intune", "EDR")
TIME_NOTE = ("Time estimates are our planning figures, not Microsoft numbers. Onboarding itself is quick; finding the devices that never report takes longer.")
CTA_FIRST = "Start with prerequisites →"

NOTICE = {"title": "What is not verified",
          "text": ("Nothing on this page has been lab-tested by Tenant Recipes; procedures were checked against the linked Microsoft Learn pages on 14 December 2026. "
                   "Licensing names and plans change; check Microsoft's Defender for Endpoint and Intune licensing pages for your tenant. "
                   "The local read-only checks use Get-MpComputerStatus as Learn describes for antivirus mode; checking the Sense service status is our addition. "
                   "Antivirus, attack surface reduction and firewall policies are separate from onboarding and are covered only by reference (see our CIS hardening guide). macOS, Linux, mobile and servers are out of scope.")}

INTRO = [
    "A device that is not onboarded to Defender for Endpoint is invisible to your SOC: no alerts, no timeline, no isolation button when something goes wrong. In most tenants the gap is not the policy but the long tail of devices that never received it, lost connectivity, or were reinstalled and left a stale entry behind.",
    "Learn describes EDR onboarding in Intune as delivering a platform-specific onboarding package that lets the device send telemetry to your Defender for Endpoint tenant. It does not configure antivirus, attack surface reduction or firewall settings; those are separate policies.",
    "This guide onboards Windows clients through Intune, verifies them, and sets up the routine that keeps coverage close to 100 percent.",
]

NAMING = ("Scope: Windows 10 and 11 devices managed by Microsoft Intune and onboarded to Microsoft Defender for Endpoint Plan 1 or Plan 2. "
          "Tenant Recipes is not affiliated with Microsoft.")


def S(*keys):
    return [L[k] for k in keys]


I = "https://learn.microsoft.com/en-us/intune/intune-service/protect/"
M = "https://learn.microsoft.com/en-us/defender-endpoint/"
L = {
    "edr": ("Endpoint detection and response policy for endpoint security in Intune", I + "endpoint-security-edr-policy"),
    "mdeintune": ("Configure Microsoft Defender for Endpoint in Intune (connection)", I + "advanced-threat-protection-configure"),
    "req": ("Minimum requirements for Microsoft Defender for Endpoint", M + "minimum-requirements"),
    "conn": ("Configure your network environment to ensure connectivity with Defender for Endpoint", M + "configure-environment"),
    "detect": ("Run a detection test on a device recently onboarded to Defender for Endpoint", M + "run-detection-test"),
    "health": ("Fix unhealthy sensors in Microsoft Defender for Endpoint", M + "fix-unhealthy-sensors"),
    "block": ("Endpoint detection and response in block mode", M + "edr-in-block-mode"),
    "compat": ("Microsoft Defender Antivirus compatibility with other security products", M + "microsoft-defender-antivirus-compatibility"),
    "offb": ("Offboard devices from Microsoft Defender for Endpoint", M + "offboard-machines"),
}

PHASES = [
 {"id": "prepare", "title": "Prerequisites and the Intune connection", "time": "half a day", "deep": False,
  "goal": "Licences and roles are in place, the Intune and Defender for Endpoint connection is enabled, and devices can reach the Defender service.",
  "steps": [
   {"t": "Licences, roles and the service connection",
    "check": "The tenant has Intune Plan 1 and a Defender for Endpoint licence, admins have Endpoint Security Manager (or an equivalent custom role), and Endpoint security > Defender for Endpoint shows Connection status Enabled",
    "do": ["Learn's prerequisites for EDR policy: Microsoft Intune Plan 1 plus Defender for Endpoint Plan 1 per user, Microsoft 365 E5/A5/G5 (which includes Plan 2) or Microsoft Defender XDR standalone.",
           "Role: Endpoint Security Manager in Intune, or a custom role with the endpoint security policy permissions.",
           "Turn on the Intune connection in the Defender portal (Settings > Endpoints > Advanced features > Intune connection) and confirm in Intune that Connection status is Enabled. Our Intune compliance guide covers using the connection for device risk."],
    "pit": ["Without the connection, Intune cannot fetch the onboarding package automatically and you fall back to the manual method."],
    "rec": [], "guides": ["intune-windows-compliance-require-compliant-device"], "src": S("edr", "mdeintune"), "marker": "official"},
   {"t": "Network and antivirus requirements",
    "check": "Devices can reach the Defender for Endpoint service URLs (streamlined connectivity where supported) through WinHTTP and the proxy, and Microsoft Defender Antivirus is not disabled by Group Policy on onboarded devices",
    "do": ["Learn: allow the Defender for Endpoint service URLs in the proxy; streamlined connectivity uses a reduced URL set and supports Windows 11 and Windows 10 1809 or later among others.",
           "The sensor uses WinHTTP to report, so a proxy that works for browsers may still fail for the sensor.",
           "Learn: the agent depends on Microsoft Defender Antivirus to scan files. If another antivirus is primary, Defender Antivirus goes into passive mode; if your Group Policy turns Defender Antivirus off, onboarded devices must be excluded from that policy. Keep security intelligence updates on in either case."],
    "pit": ["A Group Policy that disables Defender Antivirus, left over from an old third-party antivirus, silently undermines Defender for Endpoint."],
    "rec": [], "src": S("conn", "req", "health"), "marker": "official"},
  ]},

 {"id": "onboard", "title": "Onboard with an EDR policy", "time": "1 day plus rollout", "deep": False,
  "goal": "All Windows devices have an EDR onboarding policy assigned and appear as onboarded in the EDR Onboarding Status report and the Defender portal.",
  "steps": [
   {"t": "Deploy the preconfigured or a custom EDR policy",
    "check": "An EDR policy with package type 'Auto from connector' (or a pasted onboarding package) is assigned to all Windows devices, piloted on a small group first",
    "do": ["Learn's fastest path: Endpoint security > Endpoint detection and response > EDR Onboarding Status > deploy the preconfigured Windows policy, which uses the latest onboarding package from your tenant with recommended settings.",
           "For control over groups and settings, create a custom EDR policy and choose 'Auto from connector' as the client configuration package type. Choose Sample Sharing according to your data sensitivity.",
           "Manual method (multiple tenants, air-gapped, strict change control): download the onboarding package in the Defender portal (Settings > Endpoints > Device management > Onboarding, Mobile Device Management / Microsoft Intune), create an EDR policy with package type Onboard and paste the file contents.",
           "Learn notes that the automatic and manual methods apply the same onboarding configuration; only the source of the package differs."],
    "pit": ["If you run more than one Defender for Endpoint tenant, make sure each device group gets the package from the right tenant; Learn lists multiple tenants as a reason to use the manual method."],
    "rec": [], "src": S("edr"), "marker": "official"},
   {"t": "Verify onboarding",
    "check": "Pilot devices show as onboarded in the EDR Onboarding Status report and in the Defender device inventory, and Microsoft's detection test produced an alert",
    "do": ["Use the EDR Onboarding Status report in Intune for the device list and status per device.",
           "Learn provides a harmless detection test command for a newly onboarded device; if it works, an alert appears in the Defender portal for that device in about 10 minutes. Run it from the Learn page on pilot devices.",
           "Check locally with the read-only commands below: Learn says AMRunningMode should show Normal, Passive or EDR Block Mode when Defender Antivirus is enabled."],
    "pit": ["Tell the SOC before running the detection test so the alert is not escalated as an incident."],
    "code": [("Local read-only checks (PowerShell as administrator)", r"""Get-MpComputerStatus | Select-Object AMRunningMode, AntivirusEnabled, RealTimeProtectionEnabled, AntivirusSignatureLastUpdated
Get-Service -Name Sense | Select-Object Name, Status, StartType   # Defender for Endpoint sensor service""")],
    "rec": [], "src": S("edr", "detect", "compat"), "marker": "official"},
   {"t": "Use EDR in block mode where another antivirus is primary",
    "check": "Devices where Defender Antivirus runs in passive mode have EDR in block mode turned on, or a plan to make Defender Antivirus primary",
    "do": ["Learn: EDR in block mode adds protection from malicious artifacts when Defender Antivirus is in passive mode. It requires Defender for Endpoint Plan 2 and can be enabled in the Defender portal, Intune or Group Policy.",
           "Learn is explicit that it cannot provide all protection: real-time protection and features such as network protection and attack surface reduction rules need Defender Antivirus to be the active antivirus."],
    "pit": ["EDR in block mode is a compensating control, not a reason to keep two antivirus products long-term."],
    "rec": [], "guides": ["windows-11-cis-hardening"], "src": S("block", "compat"), "marker": "official"},
  ]},

 {"id": "health", "title": "Keep coverage and sensor health", "time": "1 hour per week", "deep": False,
  "goal": "Inactive and misconfigured devices are investigated weekly, and retired devices are offboarded.",
  "steps": [
   {"t": "Fix inactive and misconfigured devices",
    "check": "A weekly review compares Intune Windows devices with onboarded devices, and every 'Impaired communications' or 'No sensor data' device has an owner",
    "do": ["Learn: a device not used for more than seven days shows as Inactive; reinstalled or renamed devices create a new entity and leave the old one inactive; offboarded devices and devices not sending signals are also inactive.",
           "Misconfigured devices are 'Impaired communications' (check internet, WinHTTP proxy and the service URLs) or 'No sensor data'. Follow Learn's suggested actions for each.",
           "Compare the Intune device list with the Defender inventory: devices in Intune but not onboarded are your real gap."],
    "pit": ["Counting inactive entities as gaps inflates the problem; reinstalled devices usually already have a new, healthy entity."],
    "rec": [], "src": S("health"), "marker": "official"},
   {"t": "Offboard devices you retire",
    "check": "Retired or reassigned devices are offboarded through the Defender portal or an EDR policy with package type Offboard",
    "do": ["Learn: offboard Windows clients from the Defender portal (Settings > Offboard) or with a local script, Group Policy, MDM tools or the API. In Intune, an EDR policy with package type Offboard does this for a group.",
           "Offboard before wiping or handing over a device so it does not keep reporting under the wrong owner."],
    "pit": ["Offboarding a device that is still in use removes it from protection. Use a dedicated group for offboarding and check its membership."],
    "rec": [], "src": S("offb", "edr"), "marker": "official"},
  ]},
]
