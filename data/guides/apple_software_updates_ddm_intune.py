"""Technical guide DRAFT: Apple software update policies with declarative device management in Intune (macOS focus, iOS/iPadOS where the same policy applies).
Procedures were checked against Microsoft Learn (Configure update policies for Apple devices, Apple settings catalog reference, monitor reports, macOS compliance settings, ADE enrollment policy) and Apple's deployment documentation on 14 December 2026, linked per step; nothing was lab-tested.
Security content describes what is exposed and how to protect it; it never describes how to exploit anything.
Text in backticks renders as <code>. 'rec' = recipe ids, 'tools' = /tools/ ids, 'guides' = other guide slugs."""

SLUG = "apple-software-updates-ddm-intune"
TIER = "technical"
PUBLISHED = "2026-12-14"  # draft date; set real publish date on approval
VERIFIED = "2026-12-14"
TITLE = "Keep Macs and iPhones patched: Apple software update enforcement with declarative device management in Intune"
SHORT = "Apple update policies (DDM) in Intune"
DESC = ("Choose between the latest-version and the targeted-version update policy, build it in the Intune settings catalog with a delay, install time or deadline, tune the Software Update Settings, "
        "back the policy with a compliance minimum, and monitor it so old policies do not report errors. Documentation verified; not lab-tested.")
BADGE = "documentation verified against Microsoft Learn and Apple; not lab-tested"
SRC_LABEL = "Primary sources"
TAGS = ("intune", "macos", "ios", "updates", "ddm", "patching")
RELATED = ("macos-filevault-firewall-compliance-intune", "macos-ade-enrollment-intune", "windows-11-cis-hardening")
HASHTAGS = ("Intune", "macOS", "PatchManagement")
TIME_NOTE = ("Time estimates are our planning figures, not Microsoft numbers. Allow a pilot ring for each new major macOS or iOS release before you widen it.")
CTA_FIRST = "Start with the policy model →"

NOTICE = {"title": "What is not verified",
          "text": ("Nothing on this page has been lab-tested by Tenant Recipes; procedures were checked against the linked Microsoft Learn and Apple pages on 14 December 2026. "
                   "The deferral period, install time and deadlines are our suggestions; Microsoft documents the options, not one right schedule. "
                   "Learn describes how the Apple declarative device management model enforces updates; how a specific Mac behaves with your app and driver mix is something only a pilot can show. "
                   "The settings catalog reference lists more Software Update and Software Update Settings options than this guide covers; check it for the exact current names.")}

INTRO = [
    "Unpatched Macs and iPhones are one of the easiest findings in an audit, and one of the easiest to fix, because Apple's declarative device management (DDM) lets the device enforce the update itself instead of waiting for the MDM server to push commands. Learn describes the older MDM-based policies as deprecated and recommends the DDM model.",
    "This guide builds the two policy models Intune offers, shows how the settings behave (including the countdown and the one-hour grace period), covers the settings that shape user experience before the deadline, pairs the policy with a compliance minimum and explains why an old policy starts to report errors after devices pass the target.",
]

NAMING = ("Scope: Apple devices enrolled in Intune with Device Enrollment or Automated Device Enrollment, running iOS/iPadOS 17 or later or macOS 14 or later. "
          "Tenant Recipes is not affiliated with Microsoft or Apple.")


def S(*keys):
    return [L[k] for k in keys]


ML = "https://learn.microsoft.com/en-us/intune/"
L = {
    "upd": ("Configure update policies for Apple devices", ML + "device-updates/apple/"),
    "mon": ("View software update reports for Apple devices", ML + "device-updates/apple/monitor-reports"),
    "cat": ("Apple configuration list for the Intune settings catalog (Software Update and Software Update Settings)", ML + "device-configuration/settings-catalog/ref-apple-settings#software-update"),
    "apple": ("Apple Platform Deployment: Install and enforce software updates", "https://support.apple.com/guide/deployment/install-and-enforce-software-updates-depd30715cbb/web"),
    "comp": ("Device compliance settings for macOS in Intune", ML + "device-security/compliance/ref-macos-settings"),
    "ade": ("Set up automated device enrollment (ADE) for macOS", ML + "device-enrollment/apple/setup-automated-macos"),
    "ts": ("macOS Platform single sign-on known issues and troubleshooting", "https://learn.microsoft.com/en-us/entra/identity/devices/troubleshoot-macos-platform-single-sign-on-extension"),
}

PHASES = [
 {"id": "model", "title": "Choose the update model", "time": "1 hour", "deep": False,
  "goal": "You know which devices fall under which model and that the platforms and enrollment methods are supported.",
  "steps": [
   {"t": "Pick latest-version or targeted-version enforcement",
    "check": "Each device group is assigned exactly one model, and the devices meet iOS/iPadOS 17 or macOS 14 and enrolled with Device Enrollment or ADE",
    "do": ["Learn's requirements: iOS/iPadOS 17.0 and later, macOS 14.0 and later, enrolled with Device Enrollment or Automated Device Enrollment.",
           "Latest version: devices install the latest eligible OS after a deferral period you set (in days) at an install time, and install on their own within the declared deadline. Learn recommends it for organisations that prioritise rapid patching and minimal IT overhead.",
           "Targeted version: you name the required OS version (and optionally the build) with a precise deadline, plus a help URL. Learn suggests it for strict app compatibility, phased deployments and formal change management.",
           "Our suggestion: use latest-version for most Macs and a targeted version for a pilot ring, or for Macs that run software with a known compatibility window."],
    "pit": ["Learn: the older MDM-based update policies are deprecated. Do not build new work on them."],
    "rec": [], "src": S("upd", "apple"), "marker": "official"},
  ]},

 {"id": "policy", "title": "Build and assign the policy", "time": "2–3 hours", "deep": False,
  "goal": "A settings catalog policy enforces the chosen model for the right group of devices.",
  "steps": [
   {"t": "Latest-version policy: delay and install time",
    "check": "A settings catalog policy with Software Update Enforce Latest has a delay in days and an install time written with a leading zero",
    "do": ["Create a settings catalog policy for iOS/iPadOS or macOS and add Declarative Device Management > Software Update Enforce Latest > Delay in Days and Install Time.",
           "Learn: Delay in Days is the number of days before a deadline is enforced, counted from Apple's posting date of the update or from when you configured the policy. It sets the target enforcement date only; it does not delay when the update is offered to users.",
           "Install Time is the local device time of enforcement, in 24-hour format with a leading zero on single-digit hours, for example 01:00 or 02:00.",
           "Assign the policy to a group of users or devices."],
    "pit": ["Our suggestion: a short delay for security updates, longer for major upgrades. Learn does not prescribe a delay; set it from your own ring results."],
    "rec": [], "src": S("upd", "cat"), "marker": "official"},
   {"t": "Targeted-version policy: version, build, deadline and help URL",
    "check": "A settings catalog policy with Software Update > Target OS Version, Target Build Version, Target Date Time and Details URL is assigned to the ring that should move first",
    "do": ["Add Declarative Device Management > Software Update with: Target OS Version (for example 26.0, optionally with a supplemental identifier like 26.0.1); Target Build Version (for example 25A354 or 25A354a); Target Date Time; and Details URL pointing to your own help page.",
           "Learn: if the build version is not consistent with the Target OS Version value, the Target OS Version takes precedence.",
           "Learn's behaviour at the deadline: Target Date Time uses the device's local time zone. If the user has not installed the update by then, a one-minute countdown prompt appears, then the device force installs the update and restarts. If the device was powered off at the deadline there is a one-hour grace period after it powers on, then the same forced install and restart.",
           "Tell users the deadline and the help URL in advance, because Learn describes a forced install and restart at the deadline."],
    "pit": ["Do not set a deadline in the middle of the working day for devices that run long jobs. Learn describes a forced restart after the countdown."],
    "rec": [], "src": S("upd", "cat"), "marker": "official"},
   {"t": "Shape the user experience with Software Update Settings",
    "check": "A separate Software Update Settings policy states who may update, whether updates can be hidden and how notifications behave before the deadline",
    "do": ["Learn: Software Update Settings policies control whether an admin or a standard user can perform updates, how users interact with automatic download and install and with Rapid Security Responses, whether updates are hidden from users for a period, suppression of update notifications up to one hour before the deadline, and whether users may update to the latest major update, the latest minor update or are offered both.",
           "Learn: when an update enforcement is assigned, the device ignores the software update settings, including automatic update actions. The update might install before the deadline if the device is idle.",
           "Use the settings catalog reference for the current setting names and values."],
    "pit": ["Do not rely on hiding updates as a security control; the enforcement policy overrides these settings."],
    "rec": [], "src": S("upd", "cat"), "marker": "official"},
  ]},

 {"id": "operate", "title": "Back the policy with compliance and monitor it", "time": "ongoing", "deep": False,
  "goal": "Compliance blocks Macs that stay below the minimum, reports show the real OS versions, and old policies are retired.",
  "steps": [
   {"t": "Add a compliance minimum for macOS",
    "check": "The macOS compliance policy has a minimum OS version or minimum build equal to or below what the update policy has already delivered",
    "do": ["In the macOS compliance policy, Minimum OS version and Minimum OS build version make Macs below those values noncompliant. Learn says Apple's security updates generally change the build number rather than the version, so use the build setting for a specific update, and for Rapid Security Response updates enter the supplemental build.",
           "The device user sees a link with information about how to upgrade and, once updated, regains access. Learn also provides Maximum OS version and build settings, which block devices that run a later OS; use them only deliberately.",
           "Set the minimum to something your update policy has already rolled out. See our macOS security baseline guide for the rest of the compliance policy."],
    "pit": ["A minimum above what the ring delivers makes healthy Macs noncompliant."],
    "rec": [], "guides": ["macos-filevault-firewall-compliance-intune"], "src": S("comp"), "marker": "official"},
   {"t": "Monitor results and retire old target policies",
    "check": "The reports show the real OS version of targeted devices and no targeted-version policy remains assigned to devices that have passed the target",
    "do": ["Learn: update settings use the same reporting as other device configuration policies, and Success only means the policy installed on the device. Watch the OS version of targeted devices to confirm they actually update; Intune also has dedicated Apple software update reports.",
           "Learn: after a device updates to a later version than the policy specifies, the policy reports an error because the device treats it as a downgrade attempt. Remove the older target policy from devices in that state.",
           "Apple's deployment documentation describes the declarative update enforcement model if you need the device-side behaviour."],
    "pit": ["An old targeted-version policy left assigned shows errors that look like failures but are expected once the target has passed. Clean up after every release."],
    "rec": [], "src": S("upd", "mon", "apple"), "marker": "official"},
   {"t": "After updates: things to check on Macs",
    "check": "Your service desk checks the Platform SSO plug-in after a macOS update when users report sign-in problems",
    "do": ["Learn (Platform SSO troubleshooting): if the Enterprise SSO plug-in does not activate after system updates, restart the software update daemon with sudo killall swcd and then sudo swcutil reset.",
           "For new Macs, Setup Assistant can show a mandatory software update screen on macOS 15.4 and later (Learn's Setup Assistant table); decide in the enrollment policy whether it is shown.",
           "Before each new major macOS release, test a pilot ring, because Platform SSO, FileVault and your app set all interact with the OS."],
    "pit": ["Do not push a major macOS upgrade to every Mac on release day. Learn's latest-version policy lets you choose the delay."],
    "rec": [], "guides": ["macos-platform-sso-entra-intune"], "src": S("ts", "ade"), "marker": "official"},
  ]},
]
