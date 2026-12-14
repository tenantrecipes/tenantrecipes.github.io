"""Technical guide DRAFT: macOS automated device enrollment (ADE) in Microsoft Intune.
Procedures were checked against Microsoft Learn (ADE overview, ADE token, enrollment policy, macOS LAPS account configuration, manage ADE devices and tokens, Add the Company Portal for macOS) on 14 December 2026, linked per step; nothing was lab-tested.
Security content describes what is exposed and how to protect it; it never describes how to exploit anything.
Text in backticks renders as <code>. 'rec' = recipe ids, 'tools' = /tools/ ids, 'guides' = other guide slugs."""

SLUG = "macos-ade-enrollment-intune"
TIER = "technical"
PUBLISHED = "2026-12-14"  # draft date; set real publish date on approval
VERIFIED = "2026-12-14"
TITLE = "macOS automated device enrollment in Intune: token, enrollment policy, Setup Assistant and a managed local admin"
SHORT = "macOS ADE enrollment in Intune"
DESC = ("Connect Intune to Apple Business or Apple School Manager with an enrollment program token, build a macOS enrollment policy (user affinity with Setup Assistant modern authentication, "
        "await final configuration, locked enrollment, Setup Assistant screens), give every Mac a managed local administrator password with macOS LAPS, assign the policy before the device is switched on, "
        "and keep the token alive. Documentation verified; not lab-tested.")
BADGE = "documentation verified against Microsoft Learn; not lab-tested"
SRC_LABEL = "Primary sources"
TAGS = ("intune", "macos", "ade", "apple-business", "enrollment", "laps")
RELATED = ("macos-platform-sso-entra-intune", "macos-filevault-firewall-compliance-intune", "windows-laps-intune")
HASHTAGS = ("Intune", "macOS", "AppleBusiness")
TIME_NOTE = ("Time estimates are our planning figures, not Microsoft numbers. The first token and policy take an afternoon; the test enrollment on a wiped Mac is what takes the time.")
CTA_FIRST = "Start with the Apple token →"

NOTICE = {"title": "What is not verified",
          "text": ("Nothing on this page has been lab-tested by Tenant Recipes; procedures were checked against the linked Microsoft Learn pages on 14 December 2026. "
                   "Learn names the admin center tabs differently on different pages (the token pages say the Apple tab, the policy page says the macOS tab under Enrollment), so follow the labels you see in your tenant. "
                   "Learn describes the macOS LAPS password as 15 characters on both pages but lists different character classes on each, so this guide only states the length. "
                   "Which Setup Assistant screens to hide, the account naming variables and whether to lock enrollment are our suggestions or your policy choices; Microsoft documents the options, not one right set. "
                   "Platform SSO during enrollment, FileVault, compliance and updates have their own guides and are only linked here.")}

INTRO = [
    "Automated device enrollment (ADE) is Apple's enrollment method for corporate-owned Macs bought through Apple Business or Apple School Manager. The Mac is enrolled over the air the first time someone switches it on, and Learn describes ADE devices as supervised by default. That makes it the foundation for everything else you do to a Mac with Intune: disk encryption, Platform SSO, compliance and update enforcement all assume the Mac was enrolled this way.",
    "This guide covers the parts that are easy to get wrong: the token you must renew every year, the rule that a synced device without an enrollment policy fails to enroll, the user affinity choice and the retirement of legacy Setup Assistant authentication, the locked experience at the end of Setup Assistant, and the managed local administrator account with macOS LAPS.",
]

NAMING = ("Scope: company-owned Macs enrolled through automated device enrollment into Microsoft Intune, with Apple Business or Apple School Manager. Personal (BYOD) Macs are not covered; Learn lists BYOD as not supported for ADE. "
          "Tenant Recipes is not affiliated with Microsoft or Apple.")


def S(*keys):
    return [L[k] for k in keys]


ML = "https://learn.microsoft.com/en-us/intune/"
EN = ML + "device-enrollment/apple/"
L = {
    "ov": ("Overview of Apple Automated Device Enrollment for macOS", EN + "overview-automated-enrollment-macos"),
    "tok": ("Set up a macOS ADE token", EN + "setup-macos-token"),
    "pol": ("Set up automated device enrollment (ADE) for macOS", EN + "setup-automated-macos"),
    "mgr": ("Manage macOS ADE devices and tokens", EN + "manage-devices-tokens-macos"),
    "laps": ("Set up local admin account creation and password management for macOS devices (macOS LAPS)", ML + "device-security/laps/setup-macos"),
    "cp": ("Add the Company Portal for macOS app", ML + "app-management/deployment/add-company-portal-macos"),
    "apple": ("Apple Platform Deployment: Manage Setup Assistant for Apple devices", "https://support.apple.com/en-mide/guide/deployment/depdeff4a547/web"),
    "skip": ("Apple Developer: SkipKeys (Setup Assistant panes)", "https://developer.apple.com/documentation/devicemanagement/skipkeys"),
}

PHASES = [
 {"id": "token", "title": "Connect Intune to Apple and keep the connection alive", "time": "1–2 hours", "deep": False,
  "goal": "An enrollment program token is uploaded, devices are assigned to your Intune connection in the Apple portal, sync works, and the renewal owner and date are known.",
  "steps": [
   {"t": "Create the enrollment program token",
    "check": "Intune shows an enrollment program token with the Apple ID that created it and an expiry date, and your Macs appear under Devices after a sync",
    "do": ["Learn's order: in the Intune admin center start Create on Enrollment program tokens, agree to share user and device information with Apple, and download the Intune public key (a .pem file). Keep that browser tab open: closing it invalidates the downloaded certificate and you start over.",
           "In Apple Business open Devices > Management Services and choose Connect external device management; in Apple School Manager use your account profile > Preferences > Your MDM servers and choose Add. Name the connection (the name does not have to match your tenant), upload the .pem and download the server token (.p7m).",
           "Assign your devices to that connection in the Apple portal while you are there; filters and bulk assignment make this easier than doing it later.",
           "Back in Intune enter the Apple ID you used, upload the .p7m and select Create. Learn says Intune then syncs device information from the enrollment program account.",
           "Learn lists an active Apple MDM push certificate in Intune as a tenant prerequisite for the enrollment policy, so have that in place too."],
    "pit": ["Use your organisation's Apple ID, not a personal one. Learn says you need that same Apple ID to renew the token, so write down which one it is and who owns it.",
            "The tab names differ between Learn pages (Apple tab, macOS tab). Follow the labels in your own admin center."],
    "rec": [], "src": S("tok", "ov", "pol"), "marker": "official"},
   {"t": "Know how sync works and renew the token every year",
    "check": "A calendar reminder exists before the token expiry date, two admins know which Apple ID owns the token, and nobody presses Download Token unless they are renewing",
    "do": ["Sync runs automatically every 12 hours. You can trigger it with Devices > Sync, no more than once every 15 minutes. Learn says a full sync can run no more than once every seven days.",
           "Learn: renew the token every year, and also when the Apple ID password of the person who set it up changes or that person leaves. In Apple, open the connection and choose Download Token; in Intune choose Renew token, enter the original Apple ID and upload the new file.",
           "Learn warns that selecting Download Token invalidates the token Intune is currently using, so only do it when you are going to finish the renewal.",
           "If you delete a Mac from Intune but leave it assigned to the connection in Apple Business, it reappears on the next full sync. Unassign it in Apple first.",
           "Learn: devices released from Apple Business can take up to 45 days to be deleted from the Devices page automatically.",
           "Licensing from Learn: users on devices with user affinity need an Intune license; devices without user affinity need a device license."],
    "pit": ["An expired token stops sync and policy changes from reaching new devices. Treat the renewal like a certificate expiry, because it is one."],
    "rec": [], "src": S("mgr", "tok"), "marker": "official"},
  ]},

 {"id": "policy", "title": "Create the macOS enrollment policy", "time": "2–3 hours", "deep": False,
  "goal": "One default enrollment policy exists so no synced Mac is left without a policy, with user affinity, Setup Assistant modern authentication, await final configuration and the Setup Assistant screens you chose.",
  "steps": [
   {"t": "Use the new Enrollment policies experience and set a default policy",
    "check": "The policy lives under Enrollment program tokens > Enrollment policies (not the older Profiles list) and a default policy is set on the token",
    "do": ["Learn says the older Profiles experience will eventually be retired and receives no new features, so create new policies under Enrollment policies. A migration script for older profiles is linked from Learn (Microsoft's shell-intune-samples repository).",
           "Learn: you must assign an enrollment policy to your devices before they become active. If a device synced from Apple has no policy and someone turns it on, enrollment fails. Set a default policy early so newly synced devices are covered.",
           "Optional: use the policy name with the enrollmentProfileName property to build a dynamic Microsoft Entra group that assigns devices to the policy automatically, or pick a static Entra security group for enrollment time grouping (this needs the enrollment time device membership assignment permission in a custom role).",
           "Learn: ADE applies configuration the user may not be able to remove, so wipe each Mac to its out-of-box state before enrolling it. Devices managed by another MDM must be unenrolled from it first."],
    "pit": ["A Mac that is not assigned a policy before first start fails to enroll; this is the most common cause of a bad first day."],
    "rec": [], "src": S("pol", "ov"), "marker": "official"},
   {"t": "Choose user affinity and Setup Assistant with modern authentication",
    "check": "Corporate Macs with a named owner use Enroll with User Affinity and Setup Assistant with modern authentication, and shared or kiosk Macs use Enroll without User Affinity",
    "do": ["Enroll with User Affinity: for devices that belong to one person. With Setup Assistant with modern authentication (recommended), users finish Setup Assistant and then sign in to Company Portal with their Microsoft Entra account; after that the Mac registers in Microsoft Entra ID, can be evaluated for compliance and can reach Conditional Access resources.",
           "Learn: if the user does not sign in to Company Portal, they are redirected to Company Portal each time they open a managed app that Conditional Access protects.",
           "Enroll without User Affinity: for shared devices. The Company Portal app does not work on these devices.",
           "Learn: Intune ended support for Setup Assistant (legacy) authentication for ADE with user affinity in the October 2026 (2610) service release. Existing profiles were updated to modern authentication automatically, the legacy option is gone, and already enrolled devices keep working. Review those profiles and test modern authentication.",
           "Deploy Company Portal for macOS to the devices (PKG app or script). Learn notes it can only be installed automatically on Macs already enrolled by direct enrollment or ADE and that it updates itself with Microsoft AutoUpdate."],
    "pit": ["Learn warns not to target Platform SSO profiles that enable registration during Setup Assistant at userless ADE devices; it can cause unexpected enrollment behaviour and loss of the expected user affinity. See our Platform SSO guide for the enrollment-time scenario."],
    "rec": [], "guides": ["macos-platform-sso-entra-intune"], "src": S("pol", "cp"), "marker": "official"},
   {"t": "Set await final configuration and locked enrollment on purpose",
    "check": "Await final configuration is Yes for new policies, you know the roughly 15-minute figure from Microsoft's validation, and Locked enrollment is a deliberate decision",
    "do": ["Await final configuration pauses Setup Assistant just before the home screen so Intune can install your most critical configuration first. It is applied once during out-of-box setup. Learn: it is the default for new policies and No is the default for existing ones. In Microsoft's product validation most devices were released within 15 minutes; Intune and Setup Assistant enforce no minimum or maximum time.",
           "Learn: tell any partner or service that provisions devices for you about the possible longer provisioning time.",
           "Locked enrollment disables the Mac settings in System Preferences and Terminal that let a user remove the management policy. Learn: after the Mac enrolls you cannot change this setting without wiping the device.",
           "Our suggestion: lock enrollment for corporate Macs that hold company data, and decide it before the first production batch because it cannot be changed afterwards without a wipe."],
    "pit": ["Await final configuration lengthens first start in proportion to the number of policies and apps you assign. Keep the day-one set small."],
    "rec": [], "src": S("pol"), "marker": "official"},
   {"t": "Hide or show Setup Assistant screens deliberately",
    "check": "Each Setup Assistant screen is set to Show or Hide on purpose, with department name and phone filled in",
    "do": ["Under Setup Assistant enter the department name (shown under About Configuration) and phone (shown under Need Help), then choose Show or Hide per screen. Hidden screens can still be set up later by the user in settings.",
           "Learn's screen table lists the macOS version each screen applies to. Two cases worth knowing: on macOS 15.4 and later the Restore screen cannot be hidden, and users get an alert after enrollment that they cannot transfer data from another device because MDM controls the setting; the Software update screen (mandatory software update) applies to macOS 15.4 and later.",
           "Apple documents the underlying panes as SkipKeys; the Intune table is the place to check the version for each one."],
    "pit": ["Screens that do not exist on the Mac's macOS version are simply not shown, so test with the macOS version you actually ship."],
    "rec": [], "src": S("pol", "apple", "skip"), "marker": "official"},
  ]},

 {"id": "accounts", "title": "Give every Mac a managed local administrator", "time": "1–2 hours", "deep": False,
  "goal": "New Macs get a managed local administrator account with a unique password that Intune stores, rotates and can show to authorised admins only.",
  "steps": [
   {"t": "Turn on local account configuration with macOS LAPS in the enrollment policy",
    "check": "The enrollment policy's Account settings create a local administrator (with LAPS) and a local user, and a test Mac shows the admin password under Passwords and keys",
    "do": ["Requirements from Learn: macOS 12 or later, the device synced from Apple Business or Apple School Manager, and enrollment through an ADE profile after a factory reset. It only applies to new enrollments; an already enrolled Mac must re-enroll with a LAPS-enabled profile. Re-initiating ADE from an existing install (for example with the profiles renew command) is not supported.",
           "Each Mac gets a unique 15-character admin password that Intune stores encrypted. Intune rotates it automatically every six months by default (the rotation period setting accepts 1 to 180 days) and admins with permission can view it and rotate it manually.",
           "Learn: for userless ADE policies use the serial number in the admin account name, for example {{serialNumber}}-admin, so each device has a unique name. Name variables Learn lists include serialNumber, partialupn, managedDeviceName and onPremisesSamAccountName.",
           "Any local account setting makes Await final configuration always on in the background, because the accounts are created during Setup Assistant. For the user account settings Learn requires user affinity, Setup Assistant with modern authentication and await final configuration.",
           "Learn: the local admin account does not receive a secure token on this platform; the first account to sign in after enrollment does."],
    "pit": ["Viewing and rotating the admin password needs two Enrollment programs permissions (View macOS admin password and Rotate macOS admin password). Learn says no built-in role or the Entra Intune Administrator role includes them, so create a custom Intune role and assign it to a small group.",
            "Learn: on macOS versions before 26.4 there is a known issue where enrolling with a configured local admin and a targeted passcode profile prompts an admin password reset. The workaround is to rotate the admin password manually afterwards; macOS 26.4 fixes it."],
    "rec": [], "guides": ["windows-laps-intune"], "src": S("laps", "pol"), "marker": "official"},
   {"t": "Keep password policies from breaking the LAPS and sign-in accounts",
    "check": "Password rules for Macs with LAPS accounts come from a settings catalog policy with Change At Next Auth set to False, not from a compliance policy or a restrictions template",
    "do": ["Learn: for devices with LAPS accounts, target password policies only through the settings catalog and disable Change at next authentication.",
           "Learn: password settings in compliance policies or device restriction templates enable Change at next authentication by default and can cause sign-in problems for newly created LAPS accounts.",
           "The macOS compliance reference warns that requiring a password in a compliance policy automatically expires the existing password for all accounts on the device, including those created by LAPS and Platform SSO, and recommends a settings catalog policy with Change At Next Auth set to False. See our macOS security baseline guide for the compliance side."],
    "pit": ["Review existing macOS password settings before you enable LAPS on a new enrollment policy; the conflict appears on the first Mac you enroll, not in a report."],
    "rec": [], "guides": ["macos-filevault-firewall-compliance-intune"], "src": S("laps", "pol"), "marker": "official"},
  ]},

 {"id": "go", "title": "Assign, enroll a test Mac and verify", "time": "half a day", "deep": False,
  "goal": "A wiped test Mac enrolls hands-off, lands on the desktop with the policies you expect, and the token, default policy and group assignments are documented.",
  "steps": [
   {"t": "Assign the policy and enroll a pilot Mac",
    "check": "The pilot Mac is assigned to the policy (or the default policy), was wiped, enrolled through Setup Assistant, and shows as enrolled with the right user in Intune",
    "do": ["Under Enrollment program tokens select the token > Devices, pick devices and Assign policy; or use Set Default Policy for all devices on the token.",
           "Wipe the pilot Mac to its out-of-box state, connect it to the internet and let Setup Assistant run. With modern authentication, sign in to Company Portal when asked.",
           "Check the Mac in Devices: owner, compliance state, and the configuration and apps you assigned. If you set local accounts, open Passwords and keys to confirm the admin password is managed.",
           "Only then assign the policy to the rest of the synced devices, and distribute them to users with Learn's Distribute devices steps."],
    "pit": ["If a Mac fails to enroll, first check that it has an enrollment policy assigned. Learn says enrollment fails for a synced device that was turned on without one."],
    "rec": [], "src": S("pol", "mgr"), "marker": "official"},
  ]},
]
