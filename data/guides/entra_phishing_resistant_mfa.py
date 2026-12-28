"""Technical guide DRAFT: move Microsoft Entra ID users to phishing-resistant MFA with passkeys, Windows Hello for Business and the Authentication methods policy.
Dates, defaults, roles, cmdlets and portal paths were checked against the Microsoft Learn pages linked per step (14 December 2026); nothing was lab-tested.
Security content describes what is exposed and how to protect it; it never describes how to exploit anything.
Text in backticks renders as <code>. 'rec' = recipe ids, 'tools' = /tools/ ids, 'guides' = other guide slugs."""

SLUG = "entra-phishing-resistant-mfa-passkeys"
TIER = "technical"
PUBLISHED = "2026-12-14"  # draft date; set real publish date on approval
VERIFIED = "2026-12-28"
UPDATED = "2026-12-28"
HISTORY = [
    ("2026-12-28", "Updated redirected FIDO2/passkey Microsoft Learn URL to how-to-authentication-passkeys-fido2 and re-verified all 14 source links."),
]
TITLE = "Phishing-resistant MFA in Entra ID: passkeys, Windows Hello and the Authentication methods policy"
SHORT = "Phishing-resistant MFA and passkeys"
DESC = ("Move users from SMS, voice and push to phishing-resistant sign-in before Microsoft-provided SMS and voice retire on 1 February 2027 (1 July 2027 for Global Administrators and external users): "
        "confirm the Authentication methods policy is in charge, report who has which method, define personas, configure passkey profiles, Authenticator passkeys and Temporary Access Pass, "
        "run a registration campaign, then enforce the built-in Phishing-resistant MFA strength with Conditional Access, admins first. Documentation verified against Microsoft Learn; not lab-tested.")
BADGE = "documentation verified against Microsoft Learn (Entra ID authentication docs); not lab-tested"
SRC_LABEL = "Official sources"
TAGS = ("entra", "mfa", "passkeys", "fido2", "authentication", "conditional-access")
RELATED = ("conditional-access-baseline-report-only-to-enforced", "secure-copilot-rollout", "tiered-windows-ad-hardening")
HASHTAGS = ("Passkeys", "EntraID", "PhishingResistantMFA")
TIME_NOTE = ("Time estimates are our planning figures for a mid-size tenant, not Microsoft numbers. "
             "Registration is the long pole: plan weeks per persona group, and more for frontline and shared-device users.")
CTA_FIRST = "Start with the current state →"

NOTICE = {"title": "What is not verified",
          "text": ("Nothing on this page has been lab-tested by Tenant Recipes; dates, defaults and settings were checked against the linked Microsoft Learn pages on 28 December 2026. "
                   "One point is uncertain: Learn's authentication strengths page lists the built-in Phishing-resistant MFA strength as Windows Hello for Business or platform credential, FIDO2 security key, and multifactor certificate-based authentication. "
                   "It does not spell out on that page how synced passkeys and passkeys in Microsoft Authenticator map to that list. Check the strength's method list in your own tenant before you enforce it for users who rely on them (step 4.1). "
                   "The SMS and voice retirement dates come from Microsoft's retirement page and can change; re-check them before you plan around them.")}

INTRO = [
    "Push notifications, codes and SMS all share one weakness: a convincing fake sign-in page can relay them in real time. Phishing-resistant methods (passkeys, Windows Hello for Business, platform credentials and certificate-based authentication) bind the sign-in to the real site and the device, so a relayed prompt is useless.",
    "There is also a deadline. Microsoft's retirement page says that passkeys became the default experience on September 1, 2026 and were auto-enabled for users enabled for SMS or voice; from February 1, 2027 Microsoft-provided SMS and voice are retired for all users except Global Administrators and external users, who follow on July 1, 2027. After the applicable date, users whose only method is SMS or voice must register a passkey during sign-in, with no opt-out.",
    "This guide takes a tenant from mixed MFA to enforced phishing-resistant sign-in in five phases. It builds on the Conditional Access baseline guide for the enforcement part and assumes Microsoft Entra ID P1 for Conditional Access. Passkeys themselves are available in all Entra ID editions, including Free.",
]

NAMING = ("Scope: Microsoft Entra ID workforce tenants. Covers passkeys (FIDO2 security keys, Microsoft Authenticator and synced passkeys), Windows Hello for Business, Temporary Access Pass, registration campaigns and authentication strengths. "
          "Tenant Recipes is not affiliated with Microsoft. Test every change with a pilot group first.")


def S(*keys):
    return [L[k] for k in keys]


MA = "https://learn.microsoft.com/en-us/entra/identity/authentication/"
L = {
    "amp": ("Authentication methods policy overview (legacy MFA/SSPR deprecation)", MA + "concept-authentication-methods-manage"),
    "amp_mig": ("Migrate MFA and SSPR policy settings to the Authentication methods policy", MA + "how-to-authentication-methods-manage"),
    "smsret": ("Passkeys by default and retirement of Microsoft-provided SMS and voice authentication", MA + "concept-sms-voice-retirement"),
    "deploy": ("Deploy phishing-resistant passwordless authentication (personas, device versions, bootstrapping)", MA + "how-to-deploy-phishing-resistant-passwordless-authentication"),
    "passkey": ("Enable passkeys (FIDO2) in Microsoft Entra ID (passkey profiles, attestation, AAGUID)", MA + "how-to-authentication-passkeys-fido2"),
    "pk_auth": ("Enable passkeys in Microsoft Authenticator (cross-device, attestation)", MA + "how-to-enable-authenticator-passkey"),
    "tap": ("Configure Temporary Access Pass (defaults, guests)", MA + "howto-authentication-temporary-access-pass"),
    "campaign": ("Run a registration campaign to set up a passkey or Microsoft Authenticator", MA + "how-to-mfa-registration-campaign"),
    "strengths": ("Conditional Access authentication strengths (built-in Phishing-resistant MFA)", MA + "concept-authentication-strengths"),
    "regdetail": ("Get-MgReportAuthenticationMethodUserRegistrationDetail (AuditLog.Read.All)", "https://learn.microsoft.com/en-us/powershell/module/microsoft.graph.reports/get-mgreportauthenticationmethoduserregistrationdetail?view=graph-powershell-1.0"),
    "urd": ("userRegistrationDetails resource (isPasswordlessCapable, methodsRegistered)", "https://learn.microsoft.com/en-us/graph/api/resources/userregistrationdetails?view=graph-rest-1.0"),
    "whfb": ("Windows Hello for Business overview", "https://learn.microsoft.com/en-us/windows/security/identity-protection/hello-for-business/"),
    "ca_admin": ("Require phishing-resistant MFA for administrators", "https://learn.microsoft.com/en-us/entra/identity/conditional-access/policy-admin-phish-resistant-mfa"),
    "emerg": ("Manage emergency access accounts in Microsoft Entra ID", "https://learn.microsoft.com/en-us/entra/identity/role-based-access-control/security-emergency-access"),
}

PHASES = [
 {"id": "state", "title": "Know the current state: policy, methods and deadlines", "time": "1–2 days", "deep": False,
  "goal": "The Authentication methods policy is the only place methods are managed, and you know per user which methods are registered and who still depends on SMS or voice.",
  "steps": [
   {"t": "Make the Authentication methods policy the single source of truth",
    "check": "Entra ID > Authentication methods > Policies is where every method is enabled or disabled, and the migration status is Migration Complete",
    "do": ["Protects against: methods that stay enabled in a forgotten legacy policy and undermine everything you enforce later.",
           "Microsoft deprecated managing methods in the legacy MFA and SSPR policies in March 2023, and from September 30, 2025 methods can no longer be managed there. Methods enabled in the Authentication methods policy work for both sign-in and password reset.",
           "If the tenant is not yet at Migration Complete, use the migration guide in the Entra admin center (Authentication methods > Policies). It audits the legacy MFA and SSPR settings and proposes matching settings. After you migrate, the legacy method settings are greyed out and no longer apply. Security questions remain in the legacy SSPR settings.",
           "Editing the policy needs at least Authentication Policy Administrator.",
           "Rollback: the migration status can be set back to In Progress, which re-enables the legacy method settings. Record all three policies' settings before you migrate."],
    "pit": ["Learn warns that registration can fail when many groups are included in a method's policy or a registration campaign. Consolidate to one group per method.",
            "A method enabled in any policy during migration is usable. Disable a weak method in all policies, not just the new one."],
    "rec": ["entra-sms-voice-retirement-passkeys"], "src": S("amp", "amp_mig"), "marker": "official"},
   {"t": "Report who has which method, and who depends on SMS or voice",
    "check": "A dated export lists each user's registered methods, whether they are passwordless capable, and whether they are an admin; SMS and voice users are in their own group",
    "do": ["Use the user registration details report (Authentication methods > User registration details in the portal, or Graph). The Graph PowerShell cmdlet is Get-MgReportAuthenticationMethodUserRegistrationDetail and needs AuditLog.Read.All.",
           "Useful properties: isAdmin, isMfaCapable, isPasswordlessCapable (a passwordless strong method such as FIDO2 or Windows Hello is registered) and methodsRegistered (for example sms, mobilePhone, passKeyDeviceBound).",
           "Microsoft's retirement page recommends identifying users enabled for SMS or voice first and putting them in a security group for targeted communication. Treat Global Administrators and external users separately because of the July 1, 2027 date; internal guests follow February 1, 2027."],
    "pit": ["isMfaCapable only says a user can do some MFA, not phishing-resistant MFA. Use isPasswordlessCapable and methodsRegistered to measure progress.",
            "Organisations that keep SMS or voice through their own telephony provider still need to plan, as Microsoft's page describes this as the alternative to migrating."],
    "code": [("Who is passwordless capable, and who still has SMS? (Graph PowerShell, read-only)", r"""Connect-MgGraph -Scopes 'AuditLog.Read.All'
$r = Get-MgReportAuthenticationMethodUserRegistrationDetail -All
$r | Group-Object IsPasswordlessCapable | Select-Object Name, Count
$r | Where-Object { $_.MethodsRegistered -contains 'sms' -and -not $_.IsPasswordlessCapable } |
  Select-Object UserPrincipalName, IsAdmin, @{n='Methods'; e={ $_.MethodsRegistered -join ',' }} |
  Export-Csv ".\sms-only-$(Get-Date -Format yyyyMMdd).csv" -NoTypeInformation""")],
    "rec": ["entra-sms-voice-retirement-passkeys"], "src": S("regdetail", "urd", "smsret"), "marker": "official"},
  ]},

 {"id": "personas", "title": "Personas and device readiness", "time": "1 week", "deep": False,
  "goal": "Users are grouped by persona, each persona has a chosen portable and local credential, and devices meet the minimum OS versions.",
  "steps": [
   {"t": "Group users by persona and pick credentials per persona",
    "check": "Each persona (for example IT admins, information workers, frontline, executives) has an Entra group, a chosen portable credential and a chosen local credential, and admins are the first wave",
    "do": ["Microsoft's deployment guide recommends categorising users into personas, placing each in an Entra group, and starting with one persona. Admins are the obvious first wave because the Conditional Access templates already include phishing-resistant MFA for them.",
           "Portable credentials (FIDO2 security keys, passkeys in Microsoft Authenticator) move with the user; local credentials (Windows Hello for Business, a Microsoft Entra passkey on Windows, Platform SSO for Mac, certificate-based authentication) use the device's own unlock gesture. Learn recommends users have more than one, for example a passkey plus Windows Hello for Business, so device loss does not lock them out.",
           "Minimum versions from Learn for phishing-resistant credentials: Windows 10 22H2 (Windows Hello for Business), Windows 11 22H2 (best passkey experience), macOS 13 Ventura, iOS 17 and Android 14."],
    "pit": ["Shared-device and frontline users often cannot use a personal phone. Budget for security keys for them early.",
            "Users with one credential and one device become help-desk tickets when the device breaks. Require two credentials per user where possible."],
    "rec": [], "src": S("deploy", "whfb", "ca_admin"), "marker": "official"},
  ]},

 {"id": "configure", "title": "Configure passkeys, Authenticator and Temporary Access Pass", "time": "2–3 days", "deep": False,
  "goal": "Passkey profiles express different requirements per persona, Authenticator passkeys work for the groups that use them, and a Temporary Access Pass policy supports first-time registration and recovery.",
  "steps": [
   {"t": "Passkey profiles: attested device-bound keys for admins, wider choice for others",
    "check": "Passkey profiles are enabled; a profile for admins allows device-bound passkeys with attestation enforced; other personas have a profile that matches their chosen credentials",
    "do": ["Learn's order: enable passkey profiles (existing global settings move to a Default passkey profile), create profiles, apply them to groups, optionally allow synced passkeys, then enforce with a Conditional Access authentication strength.",
           "A profile sets attestation enforcement (on or off), passkey types (device-bound, synced) and key restrictions (allow or block specific authenticators by AAGUID). Learn's own example for high-privileged accounts is a profile for IT admins, executives and engineering with device-bound passkeys and attestation enforced, and a separate profile allowing device-bound and synced passkeys for HR and sales.",
           "Learn's example for a targeted Authenticator rollout uses an AAGUID block on the Authenticator iOS and Android AAGUIDs for all users, plus a profile that allows them for pilot groups.",
           "Rollback: remove the group from the profile or switch the profile back to the Default settings; registered passkeys remain on the user until removed."],
    "pit": ["Attestation enforcement blocks passkey providers that do not supply attestation, which affects synced passkeys. Keep it for the persona that needs it rather than tenant-wide.",
            "Learn notes a policy size limit for passkey settings. Keep AAGUID lists short and group targeting simple."],
    "rec": [], "src": S("passkey"), "marker": "official"},
   {"t": "Passkeys in Microsoft Authenticator, and Temporary Access Pass for bootstrapping",
    "check": "Authenticator passkey requirements (app versions, cross-device endpoints) are met for pilot users, and the Temporary Access Pass method is enabled for the groups that need it with deliberate lifetime and one-time-use settings",
    "do": ["If a profile allowing both device-bound and synced passkeys targets Authenticator, users need Authenticator for iOS 6.8.37 or Android 6.2507.4749 or later. Cross-device registration and sign-in need Bluetooth and internet on both devices and access to the endpoints Learn lists (for example cable.ua5v.com for Android, cable.auth.com for iOS). Learn notes users cannot use cross-device registration if attestation is enabled.",
           "Temporary Access Pass lets a user sign in once to register their first phishing-resistant credential, and satisfies Conditional Access MFA requirements. Defaults: minimum lifetime 1 hour, maximum 8 hours, default 1 hour (range 10 minutes to 30 days), one-time use False, length 8 (range 8–48).",
           "Set one-time use to True if your process allows it, and keep the maximum lifetime short. A TAP can be added to internal guests but not to external guests.",
           "Rollback: disable the TAP method or remove groups from it; issued passes stop working when the method is disabled for the user."],
    "pit": ["A TAP is a credential. Issue it only after identity verification, through the same process you would use for a password reset of an admin.",
            "Organisations that restrict Bluetooth need to permit pairing for passkey-capable authenticators, or cross-device sign-in will fail."],
    "rec": [], "src": S("pk_auth", "passkey", "tap"), "marker": "official"},
  ]},

 {"id": "register", "title": "Register users: campaign, bootstrapping and two credentials each", "time": "weeks per persona", "deep": False,
  "goal": "Every user in the current wave has at least one phishing-resistant credential, ideally two, before anything is enforced.",
  "steps": [
   {"t": "Run a registration campaign and bootstrap new users",
    "check": "A registration campaign targets the current persona group, the share of isPasswordlessCapable users in that group is tracked weekly, and new hires are bootstrapped with a TAP into a passkey",
    "do": ["The registration campaign prompts users after an interactive MFA sign-in to set up a passkey or Microsoft Authenticator; it targets one method at a time. States: Microsoft managed (Microsoft selects the method and settings; you choose who is included), Enabled (you choose the method and snooze behaviour) or Disabled.",
           "Learn notes that as part of the SMS and voice retirement, users enabled for SMS or voice are automatically enabled for passkeys and targeted for passkey registration when the campaign is Microsoft managed. A temporary opt-out exists but does not exempt users from the retirement date.",
           "For new or remote users with no credential, Microsoft's deployment guide describes verifying identity first (for example with Microsoft Entra Verified ID and an identity verification partner), then issuing a TAP to register a portable credential, then using it to set up local credentials on each device."],
    "pit": ["A campaign only prompts users who sign in interactively with MFA. Users who rarely sign in need direct outreach.",
            "Measuring 'MFA registered' instead of 'passwordless capable' hides the users who still only have SMS."],
    "rec": ["entra-sms-voice-retirement-passkeys"], "src": S("campaign", "deploy", "smsret"), "marker": "official"},
  ]},

 {"id": "enforce", "title": "Enforce with authentication strength, then retire weak methods", "time": "1–2 weeks per wave", "deep": False,
  "goal": "Conditional Access requires the Phishing-resistant MFA strength for each wave that is ready, starting with admins, and SMS and voice are disabled where no longer needed.",
  "steps": [
   {"t": "Require the Phishing-resistant MFA strength, admins first",
    "check": "A Conditional Access policy requiring the built-in Phishing-resistant MFA strength covers privileged roles and then each ready persona group, after a report-only week, with emergency access accounts excluded",
    "do": ["Microsoft's built-in strengths are Multifactor authentication, Passwordless MFA and Phishing-resistant MFA. Learn lists the Phishing-resistant MFA strength as allowing Windows Hello for Business or platform credential, FIDO2 security key, and multifactor certificate-based authentication. Check the method list in your tenant against what each persona registered (see the box at the top).",
           "Start with the 'Require phishing-resistant MFA for administrators' policy (privileged directory roles, Grant = Require authentication strength), in report-only, then On. Repeat per persona group as registration reaches your threshold.",
           "Learn notes that Conditional Access is evaluated after the initial authentication, so an authentication strength does not stop a user typing a password; it requires a phishing-resistant method before access is granted.",
           "Keep the emergency access accounts excluded from these policies; Microsoft's guidance is to give them their own phishing-resistant method (passkey or certificate-based authentication) instead."],
    "pit": ["Learn warns that external authentication methods are currently incompatible with authentication strength. Users who depend on them need another route.",
            "Guests authenticate partly in their home tenant. Authentication strengths for external users depend on cross-tenant trust settings; handle guests as a separate wave."],
    "rec": [], "guides": ["conditional-access-baseline-report-only-to-enforced"], "src": S("strengths", "ca_admin", "emerg"), "marker": "official"},
   {"t": "Retire SMS and voice and other weaker methods, with a way back",
    "check": "SMS and voice are disabled in the Authentication methods policy for every group that has been enforced for at least one cycle, and the help desk has a TAP-based recovery process",
    "do": ["Once a group has been enforced without issues, remove it from the SMS and voice methods in the Authentication methods policy rather than waiting for the retirement date. Microsoft's page states that from February 1, 2027 Microsoft-provided SMS and voice stop for users in scope anyway.",
           "Recovery after device loss: verify identity, issue a short one-time TAP, and have the user register a new credential. Remove lost security keys or passkeys from the user's methods.",
           "Rollback: re-add the group to the method in the Authentication methods policy, or move a user temporarily to a less strict Conditional Access policy, with an expiry date."],
    "pit": ["SMS is often the last-resort recovery method for password reset. Make sure SSPR users have another method registered before you disable it for them.",
            "A temporary exclusion from the phishing-resistant policy is easy to forget. Use a group with an owner and review it weekly."],
    "rec": ["entra-sms-voice-retirement-passkeys"], "src": S("amp", "smsret", "tap"), "marker": "official"},
  ]},
]
