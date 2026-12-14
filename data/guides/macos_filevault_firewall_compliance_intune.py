"""Technical guide DRAFT: FileVault, firewall and compliance for Macs managed by Intune.
Procedures were checked against Microsoft Learn (encrypt macOS devices with FileVault using Intune, Intune endpoint security firewall policy and settings, macOS compliance settings) on 14 December 2026, linked per step; nothing was lab-tested.
Security content describes what is exposed and how to protect it; it never describes how to exploit anything.
Text in backticks renders as <code>. 'rec' = recipe ids, 'tools' = /tools/ ids, 'guides' = other guide slugs."""

SLUG = "macos-filevault-firewall-compliance-intune"
TIER = "technical"
PUBLISHED = "2026-12-14"  # draft date; set real publish date on approval
VERIFIED = "2026-12-14"
TITLE = "Mac security baseline in Intune: FileVault with key escrow, the macOS firewall and a compliance policy"
SHORT = "macOS FileVault, firewall, compliance"
DESC = ("Encrypt Macs with FileVault and escrow the recovery key in Intune, turn on the built-in macOS firewall with an endpoint security policy, and build a macOS compliance policy "
        "(System Integrity Protection, OS version, password, encryption, firewall, Gatekeeper) without breaking LAPS or Platform SSO accounts. Documentation verified; not lab-tested.")
BADGE = "documentation verified against Microsoft Learn; not lab-tested"
SRC_LABEL = "Primary sources"
TAGS = ("intune", "macos", "filevault", "firewall", "compliance", "disk-encryption")
RELATED = ("macos-ade-enrollment-intune", "intune-windows-compliance-require-compliant-device", "macos-platform-sso-entra-intune")
HASHTAGS = ("Intune", "macOS", "FileVault")
TIME_NOTE = ("Time estimates are our planning figures, not Microsoft numbers. Encryption of a fleet runs in the background; plan a pilot ring before widening.")
CTA_FIRST = "Start with FileVault →"

NOTICE = {"title": "What is not verified",
          "text": ("Nothing on this page has been lab-tested by Tenant Recipes; procedures were checked against the linked Microsoft Learn pages on 14 December 2026. "
                   "Which compliance settings to require, the minimum macOS version or build and the length of the grace period are our suggestions; Microsoft documents the options but not one right set. "
                   "The Learn FileVault page mentions settings by several names (for example Recovery Key Rotation In Months and Personal recovery key rotation); check the exact label in your admin center. "
                   "Learn's firewall reports page lists Windows only, so this guide uses the compliance policy, not a firewall report, to check macOS firewall state. "
                   "Compliance on macOS does not apply to userless devices. The Conditional Access policy that requires a compliant device is described in our Windows compliance guide and not repeated here.")}

INTRO = [
    "Three controls make a Mac a managed, defensible endpoint: disk encryption whose recovery key your organisation can recover, a host firewall that is switched on, and a compliance policy that tells Conditional Access whether the Mac is in a good state. All three exist in Intune, but each has a detail that is easy to miss: FileVault is a two-stage process that escrows the key first, the key is visible to admins only for Corporate devices, the firewall policy and the compliance policy must agree, and a compliance password rule has side effects on LAPS and Platform SSO accounts.",
    "This guide builds the three in that order, with the documented settings, the permissions needed and the caveats Learn lists.",
]

NAMING = ("Scope: Macs enrolled in Microsoft Intune with user approved MDM enrollment (typically through ADE), running a supported macOS. "
          "Tenant Recipes is not affiliated with Microsoft or Apple.")


def S(*keys):
    return [L[k] for k in keys]


ML = "https://learn.microsoft.com/en-us/intune/"
L = {
    "fv": ("Encrypt macOS devices with FileVault using Intune", ML + "device-configuration/endpoint-security/encrypt-filevault-macos"),
    "fw": ("Firewall policy for endpoint security in Intune", ML + "device-configuration/endpoint-security/firewall"),
    "fws": ("Firewall policy settings for endpoint security in Intune (macOS firewall profile)", ML + "device-configuration/endpoint-security/ref-firewall-settings"),
    "comp": ("Device compliance settings for macOS in Intune", ML + "device-security/compliance/ref-macos-settings"),
    "laps": ("Set up local admin account creation and password management for macOS devices", ML + "device-security/laps/setup-macos"),
    "gs": ("Device compliance policies in Microsoft Intune (overview and tenant-wide settings)", ML + "device-security/compliance/overview"),
}

PHASES = [
 {"id": "fv", "title": "FileVault with recovery key escrow", "time": "half a day plus a pilot", "deep": False,
  "goal": "Corporate Macs are encrypted by policy, the recovery key is escrowed in Intune, and the people who may see or rotate keys are limited and audited.",
  "steps": [
   {"t": "Choose the policy type and create the FileVault policy",
    "check": "FileVault is enabled by an Endpoint security Disk encryption policy (or a settings catalog policy if you need Setup Assistant enforcement) and no new profile uses the deprecated endpoint protection template",
    "do": ["Learn: FileVault is Apple's whole-disk encryption and uses XTS-AES 128-bit. That is fixed and cannot be changed to 256-bit through Intune or macOS settings. It needs macOS 10.13 or later and user-approved MDM enrollment.",
           "Endpoint security > Disk encryption > Create policy > macOS > MacOS FileVault is the streamlined choice. Core settings in Learn: Enable = On and Use Recovery Key = Enabled; also set recovery key rotation (in months), a Location text that tells users how to retrieve the key, and the deferral settings (Allow deferral until sign out, Defer Dont Ask At User Logout, Defer Force At User Login Max Bypass Attempts).",
           "The settings catalog (Full Disk Encryption) exposes everything Intune offers for FileVault and is the only place for Setup Assistant enforcement. There, set Enable = On and Defer = Enabled, which Learn says is required for FileVault to apply.",
           "The Device configuration endpoint protection template for macOS is deprecated and cannot create new profiles.",
           "Pilot first: assign to a pilot group. Learn suggests device groups for company-owned Macs and user groups for BYOD. Learn also says Intune only exposes the settings in its templates and catalog; advanced FileVault options in macOS itself may not be configurable through MDM."],
    "pit": ["Learn: the policy applies in two stages. First key escrow preparation, then disk encryption starts after the key is escrowed. Learn's troubleshooting table: if key escrow fails, check the device's network connectivity and the escrow status in the encryption report."],
    "rec": [], "src": S("fv"), "marker": "official"},
   {"t": "Enforce FileVault in Setup Assistant on newly enrolled Macs (macOS 14 and later)",
    "check": "New corporate Macs encrypt during Setup Assistant, with the key escrowed automatically",
    "do": ["Prerequisites in Learn: macOS 14 or later, enrollment through Apple Business or Apple School Manager, Await final configuration = Yes in the enrollment policy, and a device filter that uses the EnrollmentProfileName attribute.",
           "In the settings catalog set FileVault > Force Enable in Setup Assistant = Enabled and FileVault > Defer = Enabled. Learn: Defer must be Enabled for this to work on macOS 14.4.",
           "Learn: before macOS 14.4, Setup Assistant requires the user account created interactively to have the Administrator role.",
           "The user sees no prompt, the key is escrowed to Intune automatically and the user finishes setup on an encrypted Mac."],
    "pit": ["Setup Assistant enforcement is not available for the endpoint security template. If it does not apply, check the Defer setting and the Await final configuration setting first (Learn's troubleshooting table)."],
    "rec": [], "guides": ["macos-ade-enrollment-intune"], "src": S("fv"), "marker": "official"},
   {"t": "Control who can see, rotate and retrieve recovery keys",
    "check": "Only a small custom or built-in role holds the Rotate FileVault key permission, key viewing is understood as audited, and users know where to get their own key",
    "do": ["Learn: managing FileVault keys needs an Intune RBAC role with Remote tasks > Rotate FileVault key = Yes. The built-in Help Desk Operator and Endpoint Security Administrator roles include it.",
           "Admins can view the personal recovery key only for devices marked Corporate, never for Personal (BYOD) devices; Learn presents that as the privacy design. Showing a key creates an audit log entry, and Learn says all key access is logged in Microsoft Entra audit logs with user, time and key ID; review them regularly.",
           "Users retrieve their key from the Company Portal website (portal.manage.microsoft.com) > Devices > the Mac > Get recovery key. Learn says the website is the primary and most reliable method; mobile Company Portal apps and the Intune app also work and open the web portal.",
           "Rotation: set an interval in policy (Learn gives 1 to 12 months); new keys are escrowed and the previous key becomes invalid after a successful rotation. Admins can also rotate manually from the device (Secure > Rotate FileVault recovery key) for Corporate devices.",
           "Learn: the personal recovery key is shown to the user once when Intune first encrypts the device; escrow then lets you recover or rotate it."],
    "pit": ["A rotated key must be fetched again from Company Portal. Tell users, or they will keep an old key that no longer works.",
            "Learn: recovery key access is the Remote tasks permission. Do not give it to everyone who can see devices."],
    "rec": [], "src": S("fv"), "marker": "official"},
   {"t": "Bring Macs that are already encrypted under management",
    "check": "Previously encrypted Macs that received the FileVault policy show as encrypted in the encryption report with a recovery key available",
    "do": ["Learn: Intune can assume management of devices a user encrypted before receiving the policy, provided an active Intune FileVault policy is deployed (an endpoint security disk encryption profile).",
           "Method 1: the user opens the Company Portal website, selects the Mac and chooses Store recovery key, then enters the current personal recovery key. Intune validates it and rotates to a new key.",
           "Method 2: if the user does not know the key but has the Mac, the user runs sudo fdesetup changerecovery -personal in Terminal, enters the device password and the Mac generates a new key. Learn says the device then checks in and management is assumed.",
           "Verify in the Intune encryption report, confirm the key is available in device details and test retrieval in Company Portal."],
    "pit": ["Without an active FileVault policy neither method brings the Mac under management."],
    "rec": [], "src": S("fv"), "marker": "official"},
   {"t": "Know the interaction with Platform SSO",
    "check": "The Platform SSO owners know that a FileVault or MDM recovery reset of a Secure Enclave password can force a re-registration",
    "do": ["Learn (Platform SSO troubleshooting): Secure Enclave keys are protected by the local password, so a password reset that does not use that password, such as FileVault recovery or MDM-driven recovery, resets the Secure Enclave and the Mac has to be registered again for Platform SSO.",
           "Check our Platform SSO guide before you plan mass key rotation or password resets."],
    "pit": ["A recovery that works for the user can still break SSO until the Mac is registered again."],
    "rec": [], "guides": ["macos-platform-sso-entra-intune"], "src": S("fv"), "marker": "official"},
  ]},

 {"id": "fw", "title": "Turn on the macOS firewall with an endpoint security policy", "time": "2 hours", "deep": False,
  "goal": "The built-in macOS firewall is enabled through one firewall policy, with a deliberate decision on stealth mode and incoming connections.",
  "steps": [
   {"t": "Create the macOS firewall profile",
    "check": "A macOS firewall profile under Endpoint security > Firewall enables the firewall and states stealth mode and app rules explicitly",
    "do": ["Learn: use the endpoint security Firewall policy for the built-in firewall on macOS. Any supported version of macOS is supported.",
           "Settings in the macOS firewall profile: Enable Firewall (Not configured by default, or Yes); once enabled, Block all incoming connections (blocks everything except what basic internet services such as DHCP, Bonjour and IPSec need, and Learn says this blocks all sharing services); Enable stealth mode (the Mac does not respond to probing requests but still answers authorised apps); and a Firewall apps list with a bundle ID and Allow or Block for incoming connections.",
           "Our suggestion: enable the firewall and stealth mode for all corporate Macs. Use Block all incoming connections only for Macs that do not need file, screen or remote sharing, because it stops all sharing services.",
           "Plan for one policy per setting. Learn: when two policy instances or types set the same setting to different values, the setting is not sent to the device."],
    "pit": ["Learn's Firewall reports page lists Windows only. Do not wait for a macOS firewall report; use the compliance policy below to see Macs with the firewall off."],
    "rec": [], "src": S("fw", "fws"), "marker": "official"},
  ]},

 {"id": "compliance", "title": "Build the macOS compliance policy", "time": "half a day plus a pilot", "deep": False,
  "goal": "A macOS compliance policy checks the settings above plus OS level and System Integrity Protection, without breaking the local accounts you manage.",
  "steps": [
   {"t": "Choose the settings",
    "check": "The policy requires System Integrity Protection, a minimum OS version or build, encryption and the firewall, and sets Gatekeeper to the level your app model allows",
    "do": ["Device health: Require System Integrity Protection. Each setting is Not configured by default, which means it is not evaluated.",
           "Device properties: minimum or maximum OS version, and minimum or maximum OS build version. Learn says Apple's security updates usually change the build number, not the OS version, so use the build setting to require a specific security update (for Apple Rapid Security Response updates enter the supplemental build, for example 22E772610a).",
           "System security: Require encryption of data storage on device (FileVault), and under Device security Firewall = Enable and Stealth Mode = Enable. Set Incoming connections = Block only if your firewall profile also blocks all incoming connections (it stops sharing services). Match the compliance settings to the firewall profile above, or a Mac can pass one and fail the other.",
           "Gatekeeper: Allow apps downloaded from Mac App Store, Mac App Store and identified developers, or Anywhere. Learn says a user who installs apps outside the selected option makes the device noncompliant, and Anywhere is the least secure option.",
           "Learn: device compliance evaluation is not supported for userless macOS devices."],
    "pit": ["Choosing a minimum OS version that your update policy has not rolled out yet makes healthy Macs noncompliant. Set it to a version your ring has reached. See our Apple updates guide."],
    "rec": [], "guides": ["apple-software-updates-ddm-intune"], "src": S("comp"), "marker": "official"},
   {"t": "Handle the password settings carefully",
    "check": "Password requirements are enforced from a settings catalog policy with Change At Next Auth = False unless you have deliberately accepted the side effects",
    "do": ["Learn's warning: requiring a password in a compliance policy automatically expires the existing password for all accounts on the device, including those created by LAPS and Platform SSO. Learn recommends managing passwords with a settings catalog policy with Change At Next Auth set to False.",
           "Learn (compliance password settings): a changed password requirement only takes effect the next time the user changes their password. For example, a Mac with a six-digit password stays compliant against an eight-digit requirement until the user changes it.",
           "Learn (LAPS): for Macs with LAPS accounts, target password policies only through the settings catalog and disable Change at next authentication."],
    "pit": ["Do not add a password requirement to the compliance policy as a quick fix. Add it to the settings catalog policy instead."],
    "rec": [], "guides": ["macos-ade-enrollment-intune"], "src": S("comp", "laps"), "marker": "official"},
   {"t": "Roll out in report mode, then require compliance",
    "check": "Compliance results were read for a pilot group and the Conditional Access policy that requires a compliant device covers Macs only after the report looks right",
    "do": ["Tenant-wide settings (devices with no compliance policy are compliant by default unless you change it) apply to all platforms; our Windows compliance guide walks through them and the Conditional Access step in report-only mode.",
           "Assign the macOS policy to users with user affinity, wait for devices to report, review the results, and only then include macOS in the Conditional Access scope.",
           "Learn's Conditional Access article (linked in our Windows compliance guide) notes that on macOS users are asked to pick a device certificate at first browser sign-in."],
    "pit": ["Do not turn on a tenant-wide require-compliant-device policy that includes macOS before every managed Mac has a macOS compliance policy."],
    "rec": [], "guides": ["intune-windows-compliance-require-compliant-device"], "src": S("gs", "comp"), "marker": "official"},
  ]},
]
