"""Technical guide DRAFT: Intune device compliance for Windows and the Conditional Access policy that enforces it.
Procedures were checked against Microsoft Learn (Intune device compliance overview, Windows compliance settings, actions for noncompliance, compliance monitoring, Defender for Endpoint integration, Conditional Access require compliant device) on 14 December 2026, linked per step; nothing was lab-tested.
Security content describes what is exposed and how to protect it; it never describes how to exploit anything.
Text in backticks renders as <code>. 'rec' = recipe ids, 'tools' = /tools/ ids, 'guides' = other guide slugs."""

SLUG = "intune-windows-compliance-require-compliant-device"
TIER = "technical"
PUBLISHED = "2026-12-14"  # draft date; set real publish date on approval
VERIFIED = "2026-12-28"
UPDATED = "2026-12-28"
HISTORY = [
    ("2026-12-28", "Updated 5 redirected Intune Microsoft Learn URLs from /intune/intune-service/protect/ to the new /intune/device-security/ structure."),
]
TITLE = "Intune compliance for Windows: build a policy that means something, then require compliant devices"
SHORT = "Intune Windows compliance + CA"
DESC = ("Fix the tenant-wide compliance settings first (devices without a policy are compliant by default), build a Windows compliance policy around BitLocker, Secure Boot, "
        "OS version, Defender and the Defender for Endpoint risk score, set a grace period and notifications, read the reports, and only then turn on a Conditional Access policy "
        "that requires a compliant device, in report-only first. Documentation verified; not lab-tested.")
BADGE = "documentation verified against Microsoft Learn; not lab-tested"
SRC_LABEL = "Primary sources"
TAGS = ("intune", "compliance", "windows", "conditional-access", "defender-for-endpoint", "zero-trust")
RELATED = ("conditional-access-baseline-report-only-to-enforced", "windows-11-cis-hardening", "windows-laps-intune")
HASHTAGS = ("Intune", "ConditionalAccess", "Windows11")
TIME_NOTE = ("Time estimates are our planning figures, not Microsoft numbers. Allow at least a week of report-only data before enforcement.")
CTA_FIRST = "Start with the tenant settings →"

NOTICE = {"title": "What is not verified",
          "text": ("Nothing on this page has been lab-tested by Tenant Recipes; procedures were checked against the linked Microsoft Learn pages on 28 December 2026. "
                   "Which settings to require, the minimum OS build you choose, the grace period length and the Defender for Endpoint risk level are our suggestions; Microsoft documents the options but not one right set. "
                   "Defender for Endpoint risk-based compliance requires Defender for Endpoint licensing and onboarding, which we only summarise. "
                   "Platforms other than Windows (iOS, Android, macOS) need their own compliance policies before a tenant-wide Conditional Access policy is enforced; they are not covered here.")}

INTRO = [
    "A Conditional Access policy that requires a compliant device is only as strong as the compliance policy behind it. Two defaults make many tenants weaker than they look: Learn says devices that have no compliance policy assigned are treated as compliant unless you change a tenant setting, and every compliance setting is 'Not configured' until you choose it.",
    "This guide builds the Windows side properly: tenant settings, a policy based on device health, OS version and Defender, actions for noncompliance with a grace period, and Defender for Endpoint risk if you have it. Then it adds the Conditional Access policy in report-only, reads the results and enforces it.",
]

NAMING = ("Scope: Windows 10 and 11 devices enrolled in Microsoft Intune, and a Microsoft Entra Conditional Access policy that requires a compliant device. "
          "Tenant Recipes is not affiliated with Microsoft.")


def S(*keys):
    return [L[k] for k in keys]


ML = "https://learn.microsoft.com/en-us/"
IP = ML + "intune/device-security/"
L = {
    "gs": ("Device compliance policies in Microsoft Intune (overview and tenant-wide settings)", IP + "compliance/overview"),
    "win": ("Windows compliance settings in Microsoft Intune", IP + "compliance/ref-windows-settings"),
    "act": ("Configure actions for noncompliant devices in Intune", IP + "compliance/configure-noncompliance-actions"),
    "mon": ("Monitor results of your Intune device compliance policies", IP + "compliance/monitor-policy"),
    "mde": ("Configure Microsoft Defender for Endpoint in Intune", IP + "microsoft-defender/configure-integration"),
    "ca": ("Require compliant devices with Conditional Access", ML + "entra/identity/conditional-access/policy-all-users-device-compliance"),
}

PHASES = [
 {"id": "tenant", "title": "Fix the tenant-wide compliance settings", "time": "1 hour", "deep": False,
  "goal": "Devices without a compliance policy are not compliant, and devices that stop reporting become noncompliant within an agreed period.",
  "steps": [
   {"t": "Mark devices with no compliance policy as not compliant",
    "check": "Endpoint security > Device compliance > Compliance policy settings shows 'Mark devices with no compliance policy assigned as' = Not compliant and a deliberate validity period",
    "do": ["Protects against: devices that never received a policy passing a 'require compliant device' check.",
           "Learn: the default is Compliant, meaning this security feature is off. Learn says to change it to Not compliant if you use Conditional Access with compliance policies.",
           "Compliance status validity period: devices that do not report on all their policies within the period are treated as noncompliant. Default 30 days, configurable from 1 to 120.",
           "Do this after every Windows device has a policy assigned (phase 2), or users without a policy lose access when you enforce Conditional Access."],
    "pit": ["Learn: a user whose device is noncompliant because no policy is assigned sees 'No compliance policies have been assigned' in Company Portal. Check assignment gaps in the 'Devices without compliance' report before switching."],
    "rec": [], "src": S("gs", "mon"), "marker": "official"},
  ]},

 {"id": "policy", "title": "Build a Windows compliance policy that means something", "time": "half a day plus a pilot", "deep": False,
  "goal": "One Windows compliance policy, assigned to all Windows users or devices, checks device health, OS version and Defender, and marks noncompliance after a short grace period with a notification.",
  "steps": [
   {"t": "Choose device health, OS and Defender settings",
    "check": "The policy requires BitLocker, Secure Boot and code integrity (device health), a minimum OS version, and Defender antimalware with real-time protection and up-to-date security intelligence",
    "do": ["Device health (Windows Health Attestation): Require BitLocker, Require Secure Boot to be enabled on the device, Require code integrity. Each is 'Not configured' by default, which means it is not evaluated at all.",
           "Learn notes that the BitLocker health check is measured at boot time, so a device that just finished encryption needs a restart before it reports compliant. The separate 'Encryption of data storage on a device' setting checks for encryption more generically; Learn suggests Require BitLocker for a more robust check.",
           "Minimum OS version in major.minor.build.revision format (for example 10.0.2xxxx.yyyy). Devices below it are noncompliant and shown a link to upgrade. Use Windows release information to pick a build you actually deploy.",
           "Defender: Microsoft Defender Antimalware = Require, security intelligence up-to-date = Require, Real-time protection = Require. Optionally a minimum antimalware version."],
    "pit": ["A minimum OS version that is newer than what your update rings deliver makes healthy devices noncompliant. Set it to a build your rings have already reached.",
            "Settings that you leave 'Not configured' are not checked. A compliance policy with nothing configured makes every device compliant."],
    "rec": [], "guides": ["windows-11-cis-hardening"], "src": S("win"), "marker": "official"},
   {"t": "Add Defender for Endpoint risk if you have it",
    "check": "The Intune connection shows Enabled, 'Connect Windows devices to Defender for Endpoint' is On, and the compliance policy has 'Require the device to be at or under the machine risk score' set",
    "do": ["Learn's order: in the Defender portal turn on the Intune connection (Settings > Endpoints > Advanced features), confirm Connection status Enabled in Intune (up to 15 minutes), then under Endpoint security > Defender for Endpoint set Compliance policy evaluation 'Connect Windows devices to Defender for Endpoint' to On.",
           "In the Windows compliance policy, set the machine risk score. Learn: Clear is the most secure (any threat makes the device noncompliant); Low allows only low-level threats; Medium and High allow more.",
           "Onboard devices to Defender for Endpoint; risk only applies to onboarded devices."],
    "pit": ["Clear can make devices noncompliant for low-severity detections. Many organisations start with Medium or Low and tighten; that choice is ours to suggest, not Microsoft's."],
    "rec": [], "src": S("mde", "win"), "marker": "official"},
   {"t": "Set a grace period and tell users what to do",
    "check": "'Mark device non-compliant' runs after an agreed number of days, an email with a custom notification template is sent at day 0, and the template explains how to fix the common causes",
    "do": ["Learn: every compliance policy includes the action 'Mark device non-compliant' set to zero days, so devices are marked noncompliant immediately. Change the schedule to give users a grace period.",
           "Add 'Send email to end user' with a notification message template. Learn says the email goes to the address in the user's profile (not the UPN), is sent from microsoft-noreply@microsoft.com and is expected within 6 hours.",
           "Assign the policy to all Windows users or devices so nobody falls into 'no compliance policy assigned'."],
    "pit": ["Check that your own mail flow rules do not block microsoft-noreply@microsoft.com, or users never see the warning."],
    "rec": [], "src": S("act"), "marker": "official"},
  ]},

 {"id": "enforce", "title": "Read the reports, then require compliant devices", "time": "1–2 weeks", "deep": False,
  "goal": "Compliance is above your target in reports, a Conditional Access policy requiring a compliant device ran in report-only, and enforcement is switched on with emergency accounts excluded.",
  "steps": [
   {"t": "Fix what the compliance reports show",
    "check": "The device compliance dashboard and per-setting reports show which setting makes devices noncompliant, and the top causes are fixed or documented",
    "do": ["Use the device compliance dashboard, the per-policy device status and the per-setting status reports to see which settings fail. Learn's monitoring article also explains how Intune resolves conflicts between policies.",
           "Typical first findings are BitLocker not yet reported after encryption (needs a restart), old OS builds and Defender intelligence out of date on devices that rarely connect."],
    "pit": ["Fix the causes before enforcement. Every noncompliant device becomes a blocked user on enforcement day."],
    "rec": [], "src": S("mon", "win"), "marker": "official"},
   {"t": "Create the Conditional Access policy in report-only, then enforce",
    "check": "A policy for All users and All resources with 'Require device to be marked as compliant', excluding emergency access accounts and Directory Synchronization Accounts, ran in report-only and was then turned On",
    "do": ["Learn warns that without an Intune compliance policy this Conditional Access policy will not function as intended; create the compliance policy first and make sure you have at least one compliant device.",
           "Learn's policy: Users = All users, excluding emergency access accounts and (with Entra Connect or Cloud Sync) the Directory Synchronization Accounts role; Target resources = All resources; Grant = Require device to be marked as compliant; Enable policy = Report-only. At least Conditional Access Administrator.",
           "Review report-only results, then turn it On. Learn notes that on iOS, Android, macOS and some third-party browsers users are asked to pick a device certificate at first browser sign-in.",
           "If you only manage Windows so far, scope the policy to Windows device platforms first, or other platforms will be blocked. That scoping is our suggestion; Learn's template targets all devices."],
    "pit": ["Emergency access accounts must stay excluded; our Conditional Access baseline guide covers them.",
            "Guests: Learn notes you can trust compliance claims from partner tenants through cross-tenant access settings; otherwise guests on unmanaged devices are blocked by an All users policy."],
    "rec": [], "guides": ["conditional-access-baseline-report-only-to-enforced"], "src": S("ca"), "marker": "official"},
  ]},
]
