"""Technical guide DRAFT: Platform SSO for macOS with Microsoft Entra ID and Intune.
Procedures were checked against Microsoft Learn (Configure Platform SSO for macOS in Intune, common Platform SSO scenarios, Platform SSO during Automated Device Enrollment, macOS Platform SSO overview, known issues and troubleshooting) on 14 December 2026, linked per step; nothing was lab-tested.
Security content describes what is exposed and how to protect it; it never describes how to exploit anything.
Text in backticks renders as <code>. 'rec' = recipe ids, 'tools' = /tools/ ids, 'guides' = other guide slugs."""

SLUG = "macos-platform-sso-entra-intune"
TIER = "technical"
PUBLISHED = "2026-12-14"  # draft date; set real publish date on approval
VERIFIED = "2026-12-14"
TITLE = "Platform SSO for macOS: sign in to Macs with Microsoft Entra ID, Secure Enclave keys and Intune"
SHORT = "macOS Platform SSO with Intune"
DESC = ("Choose the Platform SSO authentication method (Secure Enclave is Microsoft's recommendation), build the Intune settings catalog policy, deploy Company Portal, register the Mac, "
        "optionally require Touch ID for the key, register during Setup Assistant on newly enrolled Macs, and troubleshoot the known issues. Documentation verified; not lab-tested.")
BADGE = "documentation verified against Microsoft Learn; not lab-tested"
SRC_LABEL = "Primary sources"
TAGS = ("intune", "macos", "platform-sso", "entra-id", "passwordless", "secure-enclave")
RELATED = ("macos-ade-enrollment-intune", "entra-phishing-resistant-mfa-passkeys", "macos-filevault-firewall-compliance-intune")
HASHTAGS = ("Intune", "macOS", "EntraID")
TIME_NOTE = ("Time estimates are our planning figures, not Microsoft numbers. Plan a pilot of at least a week, because the problems show up on password changes, restarts and macOS updates.")
CTA_FIRST = "Start with the method →"

NOTICE = {"title": "What is not verified",
          "text": ("Nothing on this page has been lab-tested by Tenant Recipes; procedures were checked against the linked Microsoft Learn pages on 14 December 2026. "
                   "Platform SSO moves quickly: the Learn pages differ on minimum versions (macOS 13 supported and macOS 14 recommended on the Entra overview, macOS 26 and Company Portal 5.2604.0 for registration during Setup Assistant), so re-check the prerequisites before every rollout. "
                   "Which method to use for which group of users is our suggestion; Microsoft recommends Secure Enclave but documents all three. "
                   "How Platform SSO behaves with your own proxy, VPN and TLS inspection depends on your network and is not covered beyond the exemptions Learn lists.")}

INTRO = [
    "Platform SSO (PSSO) lets a Mac user sign in to the Mac with Microsoft Entra credentials and get single sign-on to Entra-protected apps and websites, similar to how Windows Hello for Business works on a Windows device. Learn describes the Secure Enclave method as passwordless and phishing-resistant, with a hardware-bound key.",
    "The pitfalls are not in the policy itself but around it: the method decides what happens to the local password, one policy per device, user-group assignment on devices with user affinity, a re-registration when some settings change, and a Secure Enclave reset when a password is reset through recovery. This guide builds the policy, registers a Mac, adds the optional Touch ID policy, covers registration during enrollment and lists what to check when it breaks.",
]

NAMING = ("Scope: Macs enrolled in Microsoft Intune that sign in with Microsoft Entra ID through the Microsoft Enterprise SSO plug-in in the Company Portal app. Learn says macOS Platform SSO is only supported for Microsoft Entra join, not hybrid join. "
          "Tenant Recipes is not affiliated with Microsoft or Apple.")


def S(*keys):
    return [L[k] for k in keys]


ML = "https://learn.microsoft.com/en-us/"
IP = ML + "intune/device-configuration/settings-catalog/"
L = {
    "cfg": ("Configure Platform SSO for macOS devices in Microsoft Intune", IP + "configure-platform-sso-macos"),
    "scen": ("Common Platform SSO scenarios for macOS devices", IP + "configure-platform-sso-scenarios-macos"),
    "ade": ("Configure Platform SSO during Automated Device Enrollment for macOS", IP + "configure-platform-sso-during-enrollment"),
    "ov": ("macOS Platform Single Sign-on overview (Microsoft Entra ID)", ML + "entra/identity/devices/macos-psso"),
    "ts": ("macOS Platform single sign-on known issues and troubleshooting", ML + "entra/identity/devices/troubleshoot-macos-platform-single-sign-on-extension"),
    "cp": ("Add the Company Portal for macOS app", ML + "intune/app-management/deployment/add-company-portal-macos"),
    "prt": ("Understanding the Primary Refresh Token (PRT) in Microsoft Entra ID", ML + "entra/identity/devices/concept-primary-refresh-token"),
}

PHASES = [
 {"id": "decide", "title": "Decide the method and check the prerequisites", "time": "half a day", "deep": False,
  "goal": "You have chosen Secure Enclave, smart card or password per user group, and the OS, Company Portal, browser and permission prerequisites are met.",
  "steps": [
   {"t": "Choose the authentication method",
    "check": "Each group of Mac users has one chosen method and you know what it does to the local account password",
    "do": ["Secure Enclave (Microsoft recommends it): hardware-bound keys, passwordless and phishing-resistant. The local account username and password stay as they are, by design, because FileVault uses the local password as the unlock key. After a restart the user enters the local password once, then can use Touch ID. The key can also act as a passkey in browsers, and setup can be bootstrapped with an authenticator app or a Temporary Access Pass.",
           "Smart card: users sign in with the smart card certificate and PIN. The local password is also left as it is. Learn points to Microsoft Entra certificate-based authentication for iOS and macOS.",
           "Password: the Entra password replaces the local password and the two stay in sync; the user still enters it after a restart before Touch ID works. The local password is not completely removed, again because of FileVault. Learn warns your Intune password policy affects this too: if the Intune or compliance password policy does not match the Entra policy, the password might not sync and users can be denied access.",
           "For the password method Learn mentions optional FileVault recovery key (keyvault recovery) so data can be recovered if the user forgets the password; review Apple's documentation and decide whether institutional recovery keys fit your organisation."],
    "pit": ["Secure Enclave keys are protected by the local password. Learn: a password reset that does not use that password, such as FileVault recovery or MDM-based recovery, resets the Secure Enclave, the old keys become inaccessible and the Mac must be registered again."],
    "rec": [], "src": S("cfg", "ov", "ts"), "marker": "official"},
   {"t": "Check prerequisites before you target users",
    "check": "Macs run a supported macOS, Company Portal is new enough, the browsers you use are covered, and the users are allowed to join devices to Entra ID",
    "do": ["Intune configuration page: macOS 13.0 or later and Company Portal 5.2404.0 or later. The Entra overview recommends macOS 14 Sonoma as the minimum for the best experience and also lists Microsoft Authenticator.",
           "Supported browsers: Microsoft Edge, Chrome with the Microsoft Single Sign On extension (you can force-install it with a preference file policy), Safari, and Firefox with the MicrosoftEntraSSO policy.",
           "Users must be allowed to join devices in Microsoft Entra ID, and registration includes MFA if your tenant requires it. Learn: Platform SSO is included in all Intune licensing plans.",
           "Learn: macOS Platform SSO supports Microsoft Entra join only. There is no hybrid join support and none is planned.",
           "Plan the role: creating the policy needs Device Configuration read, create, update and assign; the built-in Policy and Profile Manager role has them."],
    "pit": ["Learn: if per-user MFA is enabled on the account being registered, the user cannot enter Entra credentials in the next steps and gets an error. Learn tells admins to use Conditional Access MFA instead (see the operate phase)."],
    "rec": [], "src": S("cfg", "ov", "ts"), "marker": "official"},
  ]},

 {"id": "build", "title": "Build and assign the policy", "time": "half a day plus a pilot", "deep": False,
  "goal": "One settings catalog policy configures Platform SSO, Company Portal is deployed as a required app, and no older SSO app extension profile remains.",
  "steps": [
   {"t": "Create the settings catalog policy",
    "check": "A single macOS settings catalog policy under Authentication > Extensible Single Sign On (SSO) holds the required values and is assigned to users",
    "do": ["Create the policy: Devices > Manage devices > Configuration > Create > New policy, platform macOS, profile type Settings catalog.",
           "Required values from Learn: Extension Identifier com.microsoft.CompanyPortalMac.ssoextension; Team Identifier UBF8T346G9; Type Redirect; URLs https://login.microsoftonline.com, https://login.microsoft.com and https://sts.windows.net (add the sovereign cloud URLs Learn lists only if you use those clouds); Registration token {{DEVICEREGISTRATION}} with the curly braces; Screen Locked Behavior Do Not Handle.",
           "Platform SSO settings: Authentication Method (macOS 14 and later: Password, UserSecureEnclaveKey or SmartCard; macOS 13 uses the deprecated Authentication Method setting, and a mixed fleet needs both in the same profile); Use Shared Device Keys Enabled (macOS 14+); Token To User Mapping with Account Name and Full Name; for the password method on macOS 15 and later also FileVault Policy AttemptAuthentication, which lets the Mac verify the Entra password at the FileVault unlock screen.",
           "Learn recommends com.apple.PlatformSSO.AccountShortName for Account Name (the UPN prefix becomes the local account name) and name for Full Name. Learn's table also describes an alternative, preferred_username, and an interaction with LAPS when you register during enrollment; read that row before you pick.",
           "Assign it to user groups for devices with user affinity. Learn: assigning Platform SSO settings to device groups, or using filters on those assignments, is not supported with user affinity and can leave users unable to reach Conditional Access resources. Use device groups only for devices enrolled without user affinity."],
    "pit": ["You can assign only one SSO policy to a device. Add scenario settings to this policy rather than creating a second one.",
            "Learn: changing Authentication Method or Use Shared Device Keys on devices that already have a Platform SSO policy makes them register again with Microsoft Entra. Learn also says that for other settings, unassigning and reassigning the policy re-registers the device.",
            "Use Shared Device Keys: the troubleshooting page says to enable it only on Macs that do not rely on on-premises Active Directory for sign-in at the macOS login window, because enabling it can block first-time AD sign-in and mobile account creation."],
    "rec": [], "src": S("cfg", "ts"), "marker": "official"},
   {"t": "Deploy Company Portal and remove old SSO profiles",
    "check": "Company Portal for macOS is a required app on the same users, and no profile created with the Device Features template for SSO app extensions is still assigned",
    "do": ["Learn: the Company Portal for macOS installs the Microsoft Enterprise SSO plug-in that enables Platform SSO. Add the latest Company Portal and deploy it as required; there are no Platform SSO specific app settings.",
           "After you confirm the new policy works, unassign any existing SSO app extension profile created with the Device Features template. Keeping both causes conflicts.",
           "Known errors from Learn: 10001 (misconfiguration in the SSOe payload: a required setting is missing, or a setting that does not apply to a redirect payload is set, or macOS 13 and 14 authentication settings are not in one policy) and 10002 (multiple SSOe payloads configured; keep only the settings catalog profile)."],
    "pit": ["A Mac that gets Company Portal late can show the policy before the plug-in exists. Deploy the app to the same users as the policy."],
    "rec": [], "src": S("cfg", "cp"), "marker": "official"},
  ]},

 {"id": "register", "title": "Register a Mac and verify it", "time": "1 hour per pilot Mac", "deep": False,
  "goal": "A pilot Mac is registered with the chosen method, you can see the profile on the device, and you know how to read its state.",
  "steps": [
   {"t": "Register the device and confirm the settings",
    "check": "The user registered from the Registration required notification, the Mac shows as Microsoft Entra registered, and the extensible SSO profile is visible on the device",
    "do": ["When the policy arrives, the Mac shows a Registration required notification. The user selects it, signs in to the Microsoft Entra plug-in with their work account and completes MFA. The Mac is then Entra joined and the workplace join (WPJ) certificate is bound to the device.",
           "On the device open Settings > Privacy and security > Profiles; the Platform SSO profile appears as the com.apple.extensiblesso profile and shows the URLs you configured.",
           "In Terminal, Learn's troubleshooting page uses the command app-sso platform -s to print the current Platform SSO state. Use it when you collect diagnostic information.",
           "Learn: apps and browsers need the hardware-bound WPJ certificate to reach Conditional Access protected resources. The SSO extension acts as the broker for Entra authentication and Conditional Access."],
    "pit": ["Per-user MFA on the registering account can make the password-method registration fail. Learn recommends Conditional Access MFA, which also suppresses MFA during enrollment so password sync can complete."],
    "rec": [], "src": S("cfg", "ts", "prt"), "marker": "official"},
   {"t": "Optional: require Touch ID for the Secure Enclave key",
    "check": "High-security users have the Touch ID policy in Extension Data and have been re-registered by an admin-driven process",
    "do": ["UserSecureEnclaveKeyBiometricPolicy makes the Secure Enclave key usable only after Touch ID. Requirements from Learn: macOS 14.6 or later and Company Portal 2504 or later, plus a device with Touch ID or an external keyboard that supports it.",
           "Enable it by adding Extension Data to your existing Platform SSO policy with key enable_se_key_biometric_policy, type Boolean, value True.",
           "Learn: there is no password fallback with this policy, so users without biometrics cannot authenticate to Entra ID. Expect more prompts during registration.",
           "If you enable it after registration, every user must go through a full re-registration. Learn says this must be admin-driven because users do not see a prompt."],
    "pit": ["Do not enable it for a whole fleet at once: plan the re-registration and a fallback for users who cannot use Touch ID."],
    "rec": [], "src": S("scen", "ov"), "marker": "official"},
   {"t": "Optional: fit Platform SSO into your passkey and Kerberos settings",
    "check": "If you restrict FIDO keys by AAGUID, the macOS Platform Credential is allowed, and on-premises Kerberos needs are known",
    "do": ["Learn: the Platform Credential for macOS can act as a phishing-resistant credential in WebAuthn challenges. If your FIDO policy uses key restrictions, add the macOS Platform Credential AAGUID 7FD635B3-2EF9-4542-8D9D-164F2C771EFC to the allowed list.",
           "Kerberos SSO to on-premises Active Directory and Entra Kerberos resources is an optional Platform SSO capability that Learn recommends if users still need on-premises Kerberos resources; the scenario article lists the extra settings.",
           "Optional end-user settings in the same policy include Account Display Name, Enable Create User At Login, New User Authorization Mode, User Authorization Mode and Non Platform SSO Accounts (for example the local admin account). Learn says undocumented Platform SSO settings are not supported."],
    "pit": ["Add these to the one Platform SSO policy, not a second policy."],
    "rec": [], "guides": ["entra-phishing-resistant-mfa-passkeys"], "src": S("ov", "scen"), "marker": "official"},
  ]},

 {"id": "ade", "title": "Register during Setup Assistant on new Macs", "time": "half a day", "deep": False,
  "goal": "New corporate Macs reach the desktop already registered, with all three required policies assigned to the same static user groups.",
  "steps": [
   {"t": "Build the three policies Learn requires",
    "check": "A Platform SSO settings catalog policy with Enable Registration During Setup, Company Portal as a required line-of-business app, and an ADE policy with user affinity, modern authentication, await final configuration and locked enrollment are all assigned to the same user groups",
    "do": ["Learn prerequisites: macOS 26 or later, devices enrolled with Apple Business, and Company Portal 5.2604.0 or newer (older versions make Platform SSO fail).",
           "Policy 1: add Enable Registration During Setup = Enabled to your Platform SSO policy (Microsoft recommends Secure Enclave). If you use the password method also set Enable Create First User During Setup = Enabled.",
           "Policy 2: add Company Portal as a macOS line-of-business app using the PKG from Learn, keep only the com.microsoft.CompanyPortalMac bundle ID, make it required.",
           "Policy 3: the ADE enrollment policy with User affinity = Enroll with User Affinity, Authentication = Setup Assistant with modern authentication, Await final configuration = Yes and Locked enrollment = Yes.",
           "Assign all three to the same Assigned (static) user groups. Learn: this does not work with device groups or dynamic groups. Learn says you can use assignment filters on the static user groups."],
    "pit": ["Learn: if any of the three is missing or misconfigured, enrollment fails; wipe the device, fix the policies and re-enroll.",
            "Learn: users enter their Entra credentials at least twice during enrollment, first to start enrollment and then to authenticate in Company Portal.",
            "Smart card authentication in Setup Assistant is not supported; complete smart card registration after Setup Assistant."],
    "rec": [], "guides": ["macos-ade-enrollment-intune"], "src": S("ade", "ov", "cp"), "marker": "official"},
   {"t": "Handle the Unable to sign-in message and the opt-out path",
    "check": "Your service desk knows that Try again is the first fix and has the documented opt-out steps",
    "do": ["Learn: the message Unable to sign-in during Setup Assistant can appear if the settings catalog policy or Company Portal arrives late. Select Try again until Company Portal has finished downloading and installing.",
           "To back out a misconfigured rollout, Learn's order is: unassign the policy with Enable Registration During Setup and sync; set Enable Registration During Setup (and Enable Create First User During Setup for the password method) to disabled and sync; wipe the device; fix the policies and enroll again."],
    "pit": ["Wipe is required in the opt-out because it restarts the enrollment with the updated profiles."],
    "rec": [], "src": S("ade"), "marker": "official"},
  ]},

 {"id": "ops", "title": "Operate it: what breaks and what to check", "time": "ongoing", "deep": False,
  "goal": "Your service desk knows the documented causes and fixes for the common Platform SSO problems.",
  "steps": [
   {"t": "Allow the endpoints and avoid TLS inspection on identity traffic",
    "check": "TLS inspection exemptions cover the Platform SSO endpoints on your proxy, and tenant restrictions v2 behaviour is understood",
    "do": ["Learn lists these hosts as exempt from TLS interception for token acquisition and refresh: app-site-association.cdn-apple.com, app-site-association.networking.apple, login.microsoftonline.com, login.microsoft.com, sts.windows.net, and (where you use those clouds) login.partner.microsoftonline.cn, login.chinacloudapi.cn, login.microsoftonline.us, login-us.microsoftonline.com, plus config.edge.skype.com for the Experimentation Configuration Service. Registration flows have their own list on the same page, and Learn notes the registration TLS endpoint changed recently, so recheck the page.",
           "Learn: tenant restrictions v2 with client signalling through a corporate proxy does not work with macOS Platform SSO if the proxy's certificate trust chain is outside Apple's system root certificates."],
    "pit": ["Identity endpoints behind a decrypting proxy are a common reason for registration and token refresh failures."],
    "rec": [], "src": S("ts"), "marker": "official"},
   {"t": "Know the documented fixes",
    "check": "The helpdesk runbook has the repair, deregister, password and wake-from-sleep cases below",
    "do": ["Repair or remove registration: on macOS 14 use Settings > Users & Groups > Network Account Server > Edit > Repair; to deregister use Company Portal > Preferences > Deregister. On macOS 13 use Company Portal > Preferences > Deregister.",
           "Plug-in does not activate after a system update: Learn's fix is to restart the software update daemon with sudo killall swcd and then sudo swcutil reset.",
           "Password changes: a change made by self-service password reset prompts the user for the new password within 4 hours. If SSPR was done on another Mac, the old or new password both unlock the device; the old one then prompts for the new one to continue syncing. Temporary passwords from a reset cannot be synced to the local device.",
           "Local password policy stricter than the Entra policy makes password sync fail. Keep them identical.",
           "Sign-in errors after wake or unlock (for example 4ut1e or -42008): Learn says Use Shared Device Keys can help on macOS 14 and later, but only for Macs that do not need AD sign-in at the login window.",
           "macOS 15 re-registration prompts were a known Apple issue; Learn says Apple confirmed the fix in macOS 15.3 and users still affected on 15.3 or later should engage Apple.",
           "To collect diagnostics use Company Portal > Help > Send diagnostic report and note the incident ID."],
    "pit": ["Treat password-reset recovery on Secure Enclave Macs as a re-registration event, not a bug."],
    "rec": [], "src": S("ts", "cfg"), "marker": "official"},
  ]},
]
