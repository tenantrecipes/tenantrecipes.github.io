"""Technical guide DRAFT: Windows LAPS with Microsoft Intune for Microsoft Entra joined and hybrid joined Windows devices.
Every setting name, default value, permission, event ID, cmdlet and portal path was checked against the Microsoft Learn pages linked per step (14 December 2026); nothing was lab-tested.
Security content describes what is exposed and how to protect it; it never describes how to exploit anything.
Text in `backticks` renders as <code>. 'rec' = recipe ids, 'tools' = /tools/ ids, 'guides' = other guide slugs."""

SLUG = "windows-laps-intune"
TIER = "technical"
PUBLISHED = "2026-12-14"  # draft date; set real publish date on approval
VERIFIED = "2026-12-14"
TITLE = "Windows LAPS with Intune: rotate and back up the local admin password to Entra ID"
SHORT = "Windows LAPS with Intune"
DESC = ("Deploy Windows LAPS on Entra joined and hybrid joined devices with an Intune account protection policy: turn on LAPS in Entra ID, "
        "choose which local account to manage, set the CSP values deliberately (backup directory, age, length, complexity, post-authentication actions), "
        "split read and rotate rights, verify on the device with event 10029, retire legacy LAPS and GPO settings, and troubleshoot conflicts. "
        "Documentation verified against Microsoft Learn; not lab-tested.")
BADGE = "documentation verified against Microsoft Learn (Intune, Entra ID and Windows LAPS docs); not lab-tested"
SRC_LABEL = "Official sources"
TAGS = ("laps", "intune", "entra", "windows", "local-admin")
RELATED = ("windows-11-cis-hardening", "windows-server-2025-hardening-six-layers", "tiered-windows-ad-hardening")
HASHTAGS = ("WindowsLAPS", "Intune", "EntraID")
TIME_NOTE = ("Time estimates are our planning figures for a tenant with a pilot ring and a few thousand Windows devices, not Microsoft numbers. "
             "Most of the calendar time goes to the pilot and to clearing out old GPO and legacy LAPS configuration.")
CTA_FIRST = "Start with the decisions →"

NOTICE = {"title": "What is not verified",
          "text": ("Nothing on this page has been lab-tested by Tenant Recipes; every value was checked against the linked Microsoft Learn pages on 14 December 2026. "
                   "Two points are uncertain because Microsoft's own pages disagree. First, the Intune LAPS overview says Microsoft Entra hybrid joined devices do not need the tenant-wide LAPS setting, while the Entra ID LAPS page lists enabling it as step one for every device; we recommend turning it on either way (step 1.1). "
                   "Second, the Intune LAPS FAQ says the Local admin password pane needs the Rotate Local Admin Password permission, while the same documentation says reading the password needs an Entra permission; plan for both (step 1.2). "
                   "Portal menu names change often; the paths are the ones Learn showed on the date above.")}

INTRO = [
    "Every Windows device has a built-in local administrator account. If that password is the same on many devices, or never changes, one stolen hash or one leaked image password opens the whole fleet. Windows LAPS fixes this by giving each device its own random password, rotating it on a schedule and backing it up to a directory where only authorised admins can read it.",
    "Windows LAPS is built into Windows and is not the old MSI-based Microsoft LAPS. On devices you manage with Intune you configure it with an endpoint security account protection policy, which writes the Windows LAPS CSP. Microsoft Learn states that this CSP configuration takes precedence over Group Policy and legacy Microsoft LAPS on the same device.",
    "This guide covers Microsoft Entra joined and Microsoft Entra hybrid joined Windows devices, with the password backed up to Entra ID. Backup to on-premises Active Directory is mentioned where it differs. It does not cover macOS LAPS, servers managed through Azure Arc, or the domain controller DSRM password.",
]

NAMING = ("Scope: Windows 11 and supported Windows 10 devices enrolled in Intune, Microsoft Entra joined or hybrid joined. Workplace-joined (Entra registered) devices are not supported by Windows LAPS with Entra ID or by Intune LAPS policy. "
          "Tenant Recipes is not affiliated with Microsoft. Commands are shown for review; run them first on a pilot device.")


def S(*keys):
    return [L[k] for k in keys]


ML = "https://learn.microsoft.com/en-us/"
L = {
    "int_over": ("Microsoft Intune support for Windows LAPS (prerequisites, RBAC, FAQ)", ML + "mem/intune/protect/windows-laps-overview"),
    "int_pol": ("Deploy Windows LAPS policy with Microsoft Intune (create, view, rotate, conflicts)", ML + "mem/intune/protect/windows-laps-policy"),
    "entra": ("Windows Local Administrator Password Solution in Microsoft Entra ID (enable, roles, audit)", ML + "entra/identity/devices/howto-manage-local-admin-passwords"),
    "csp": ("LAPS CSP (settings, defaults and allowed values)", ML + "windows/client-management/mdm/laps-csp"),
    "over": ("What is Windows LAPS? (supported platforms)", ML + "windows-server/identity/laps/laps-overview"),
    "scn_entra": ("Get started with Windows LAPS and Microsoft Entra ID (policy processing, event 10029, Get-LapsAADPassword)", ML + "windows-server/identity/laps/laps-scenarios-azure-active-directory"),
    "modes": ("Windows LAPS account management modes (automatic mode, Windows 11 24H2)", ML + "windows-server/identity/laps/laps-concepts-account-management-modes"),
    "polset": ("Windows LAPS policy settings (policy roots and precedence)", ML + "windows-server/identity/laps/laps-management-policy-settings"),
    "evt": ("Use Windows LAPS event logs (10018, 10020, 10029, 10031)", ML + "windows-server/identity/laps/laps-management-event-log"),
    "legacy": ("Windows LAPS legacy Microsoft LAPS emulation mode", ML + "windows-server/identity/laps/laps-scenarios-legacy"),
    "getaad": ("Get-LapsAADPassword (parameters and Graph permissions)", ML + "powershell/module/laps/get-lapsaadpassword?view=windowsserver2025-ps"),
    "diag": ("Get-LapsDiagnostics", ML + "powershell/module/laps/get-lapsdiagnostics?view=windowsserver2025-ps"),
    "ca_admin": ("Conditional Access: require MFA for administrators", ML + "entra/identity/conditional-access/policy-old-require-mfa-admin"),
}

PHASES = [
 {"id": "decide", "title": "Decide: join type, account, directory and who may read", "time": "1–2 days", "deep": False,
  "goal": "You know which devices are in scope, which local account LAPS will manage on each, where the password is backed up, and which roles may read or rotate it.",
  "steps": [
   {"t": "Turn on LAPS in Microsoft Entra ID and confirm device prerequisites",
    "check": "The tenant setting Enable Local Administrator Password Solution (LAPS) is Yes, and every in-scope device is Entra joined or hybrid joined and runs a supported Windows build",
    "do": ["Protects against: pass-the-hash and lateral movement with a shared local admin password, and help-desk calls that end with someone reading the same password to every user.",
           "Sign in to the Microsoft Entra admin center as at least a Cloud Device Administrator, go to Entra ID > Devices > Overview > Device settings, set Enable Local Administrator Password Solution (LAPS) to Yes and save. The Graph alternative is an update to deviceRegistrationPolicy.",
           "Licensing: Microsoft Learn states that LAPS works with Microsoft Entra ID Free, and the Intune policy needs Intune Plan 1. Custom roles, administrative units and Conditional Access have their own licence requirements.",
           "Supported devices: Windows 11 23H2 and later include Windows LAPS; Windows 11 21H2/22H2 and Windows 10 need the April 11, 2023 update or later. Windows 10 reached end of support on October 14, 2025 and is only covered while it still receives updates, for example through ESU. Entra registered (workplace-joined) devices are not supported.",
           "Rollback: setting the tenant switch back to No stops new backups to Entra ID. Do not do this while devices depend on LAPS for recovery."],
    "pit": ["Microsoft's pages disagree on whether hybrid joined devices need the tenant switch (see the box at the top). Turn it on anyway; it is required for Entra joined devices.",
            "A device that is disabled in Entra ID does not rotate or back up its password, and deleting a device in Entra ID deletes the stored LAPS password with no built-in way to recover it. Add a LAPS check to your stale-device clean-up."],
    "rec": [], "src": S("entra", "int_over", "over"), "marker": "official"},
   {"t": "Split the rights: who creates policy, who reads passwords, who rotates",
    "check": "Policy authors, password readers and password rotators are separate, named groups; a custom Intune role holds Rotate Local Admin Password; reader roles are protected by Conditional Access",
    "do": ["Policy: creating and viewing LAPS policies uses the Intune Security baselines permissions. The built-in Intune role Endpoint Security Manager has them; a custom role must include the Security baselines category.",
           "Reading the password needs the Entra permission `microsoft.directory/deviceLocalCredentials/password/read`; metadata only (rotation times) needs `microsoft.directory/deviceLocalCredentials/standard/read`. Built-in roles with password read are Cloud Device Administrator and Intune Administrator. Helpdesk Administrator, Security Administrator and Security Reader get metadata only.",
           "Rotating from Intune needs three Intune permissions: Managed devices: Read, Organization: Read and Remote tasks: Rotate Local Admin Password. Microsoft Learn states that no Intune built-in role, and not the Entra Intune Administrator role, includes the rotate action, so create a custom Intune role for it.",
           "For a help desk that should read passwords for only some devices, the Entra documentation describes a custom role with the password read permission, or Cloud Device Administrator scoped to an administrative unit that contains those devices.",
           "Protect password recovery with Conditional Access on the built-in roles (for example require MFA for administrators). Learn states that CA policies targeting administrative-unit-scoped roles and custom roles are not supported for this, so those readers need protection through other CA policies that target them as users."],
    "pit": ["The Intune FAQ says the Local admin password pane is greyed out without the Rotate permission, even though reading is an Entra permission. Test a reader account in the pilot before you hand the process to the help desk.",
            "Giving the whole help desk Cloud Device Administrator to read passwords also gives them device management rights in Entra ID. Prefer a narrow custom role or an administrative-unit scope."],
    "rec": [], "src": S("int_over", "int_pol", "entra", "ca_admin"), "marker": "official"},
   {"t": "Choose the managed account: built-in Administrator, an existing custom account, or automatic mode",
    "check": "For each device class the managed account is decided and written down, and only one LAPS policy will target each device",
    "do": ["Windows LAPS manages exactly one local account per device. If Administrator Account Name is blank, it manages the built-in Administrator, found by its well-known SID even if renamed. If you enter a name, that account must already exist: in manual mode, LAPS does not create it and does not raise an error if it is missing.",
           "Automatic account management (Windows 11 24H2 and Windows Server 2025 or later) lets LAPS manage the built-in Administrator or create and manage a new account, enable or disable it, and randomise its name or a prefix. It also adds tamper protection for the managed account's password. The CSP default target for automatic mode is a new account created by LAPS (value 1).",
           "On a mixed fleet you can run automatic mode only on 24H2+ device groups and manual mode elsewhere, but never assign two LAPS policies to the same device.",
           "Rollback: changing the managed account means the old account is no longer managed and its stored password is no longer shown in Intune or Entra ID. Record the old account's state before you switch."],
    "pit": ["Creating a custom admin account with a script or the Accounts CSP and then pointing LAPS at it works, but if the script fails on a device LAPS silently manages nothing there. Check the device-level status, not only the policy status.",
            "An account that LAPS manages but that is disabled cannot be used for recovery. Decide whether the account is enabled as part of this step."],
    "rec": [], "src": S("int_pol", "int_over", "csp", "modes"), "marker": "official"},
  ]},

 {"id": "policy", "title": "Build and assign the Intune LAPS policy", "time": "half a day, then a pilot week", "deep": False,
  "goal": "One account protection policy per device group sets the backup directory and password rules explicitly, assigned to device groups only.",
  "steps": [
   {"t": "Create the account protection policy with explicit values",
    "check": "In Intune, Endpoint security > Account protection has a Windows / Local admin password solution (Windows LAPS) profile with Backup Directory set to Microsoft Entra ID and every value below set deliberately",
    "do": ["Go to the Microsoft Intune admin center > Endpoint security > Account protection > Create Policy. Platform: Windows. Profile: Local admin password solution (Windows LAPS).",
           "Backup Directory: Microsoft Entra ID (CSP value 1). The CSP default is 0, which means LAPS is effectively off and the password is not backed up. Use Active Directory (value 2) only for hybrid joined devices; the directory must match the join type or the device accepts the policy but cannot back up.",
           "Password Age Days: the CSP default is 30 and the range is 1–365, but the minimum is 7 days when backing up to Entra ID. Pick a value your help desk can live with; 30 is the documented default, not a Microsoft recommendation.",
           "Password Complexity: the CSP default is 4 (upper, lower, numbers and special characters). Microsoft recommends always using 4 and keeps 1–3 only for backwards compatibility. Value 5 adds improved readability; values 6–8 are passphrases on Windows 11 24H2 and later.",
           "Password Length: default 14, range 8–64. Post-authentication actions: default 3 (reset the password and sign out the managed account) after Post Authentication Reset Delay, default 24 hours, range 0–24 where 0 disables the actions. Value 5 resets and reboots; value 11 resets, signs out and terminates remaining processes.",
           "Rollback: unassign or delete the policy. The device keeps the last password LAPS set; retrieve it before removal if you still need it."],
    "pit": ["Leaving settings at 'not configured' means the device uses CSP defaults, which differ from what many expect (for example no backup if Backup Directory is not set).",
            "Post-authentication actions can sign a technician out mid-task or reboot a device, and Learn warns about data loss. Agree the delay and the action with the help desk before production.",
            "The CSP documentation itself warns that someone with admin rights from a valid LAPS password can prevent or circumvent the post-authentication actions. Treat them as hygiene, not as a security boundary."],
    "rec": [], "src": S("int_pol", "csp"), "marker": "official"},
   {"t": "Assign to device groups, one policy per device",
    "check": "The policy is assigned to a pilot device group, no user groups are used, and no device in the group receives a second LAPS policy",
    "do": ["Microsoft Learn recommends assigning LAPS policy to device groups. User-group assignment follows users from device to device and can cause a cycle of changing configurations, conflicts and confusion about which account is managed.",
           "The CSP supports a single value per setting. When two policies conflict, settings already on the device stay at the last value, both policies report a conflict, and the conflict can also block backup of the password.",
           "Start with a pilot group that contains the device types you support (laptops, shared devices, kiosks), then widen the assignment in rings."],
    "pit": ["A broad 'All devices' assignment plus a narrower pilot policy is a guaranteed conflict. Use exclusions or separate groups.",
            "Until a device checks in and processes the policy, Intune shows no LAPS account data for it."],
    "rec": [], "src": S("int_pol"), "marker": "official"},
  ]},

 {"id": "verify", "title": "Verify on the device and in the portal", "time": "1–2 hours per pilot device type", "deep": False,
  "goal": "For each pilot device you have evidence that the CSP policy is the active policy root, the password reached Entra ID, and an authorised reader can retrieve it.",
  "steps": [
   {"t": "Check the active policy root and the backup events",
    "check": "On a pilot device the LAPS Operational log shows event 10029 (password updated in Entra ID) and the CSP policy root holds the settings you assigned",
    "do": ["Windows LAPS processes policy about every hour. After the Intune sync you can run `Invoke-LapsPolicyProcessing` in an elevated PowerShell to process it immediately.",
           "Look in Event Viewer under Applications and Services > Logs > Microsoft > Windows > LAPS > Operational. Event 10029 means the password was updated in Entra ID (10018 is the Active Directory equivalent), 10020 means the local account was updated, and 10031 means LAPS blocked an outside attempt to change the managed password.",
           "Windows LAPS reads its policy from the first registry root that has any setting: the CSP root `HKLM\\Software\\Microsoft\\Policies\\LAPS` comes first, then Group Policy, then local configuration, then legacy Microsoft LAPS. Settings are never mixed between roots, and missing settings in the chosen root fall back to defaults.",
           "If something fails, `Get-LapsDiagnostics` collects LAPS logs and tracing into a zip file for analysis."],
    "pit": ["A device that shows the policy as 'Succeeded' in Intune but never logs 10029 has usually not backed up. Check Entra device state and the event log before trusting the report.",
            "Get-LapsDiagnostics -ResetPassword forces a password reset during collection. Use it only when you mean to rotate."],
    "code": [("Verify on the device (elevated PowerShell, read-only except the processing trigger)", r"""# Process the current LAPS policy now instead of waiting for the hourly cycle
Invoke-LapsPolicyProcessing

# Which settings did the CSP write? (first policy root Windows LAPS checks)
Get-ItemProperty -Path 'HKLM:\Software\Microsoft\Policies\LAPS' -ErrorAction SilentlyContinue

# Recent LAPS events: 10029 = backed up to Entra ID, 10020 = local account updated, 10031 = blocked tampering
Get-WinEvent -LogName 'Microsoft-Windows-LAPS/Operational' -MaxEvents 30 |
  Where-Object Id -in 10018, 10020, 10029, 10031 |
  Select-Object TimeCreated, Id, Message"""),
             ("Collect diagnostics when backup fails", r"""Get-LapsDiagnostics -OutputFolder 'C:\LapsDiag'""")],
    "rec": [], "src": S("scn_entra", "evt", "polset", "diag"), "marker": "official"},
   {"t": "Retrieve the password the way the help desk will",
    "check": "A pilot reader account retrieved a password in the Intune or Entra portal, the retrieval appears in the Entra audit log, and the Graph route works for automation if you need it",
    "do": ["Intune: Devices > All devices > select the device > Monitor > Local admin password. You see account name, SID, password (Show/Copy), last rotation and next rotation in UTC. The password is only shown when it is backed up to Entra ID, not to on-premises AD.",
           "Entra: Entra ID > Devices > Overview > Local administrator password recovery lists LAPS-enabled devices. Audit events are under Entra ID > Devices > Overview > Audit logs, activity 'Recover device local administrator password' and 'Update device local administrator password'.",
           "PowerShell: `Get-LapsAADPassword` wraps Microsoft Graph and needs the Microsoft Graph PowerShell module. Metadata needs the Graph permission `DeviceLocalCredential.ReadBasic.All`, passwords need `DeviceLocalCredential.Read.All`, and looking up by device name also needs `Device.Read.All`. Raw Graph returns the password Base64-encoded."],
    "pit": ["Get-LapsAADPassword fails if several devices in the tenant share the same name. Query by device ID instead.",
            "-AsPlainText puts the password on screen and in transcripts. Use it only when you must."],
    "code": [("Read metadata, then the password, for one device (Graph PowerShell)", r"""# Requires the Microsoft.Graph module and an app or account granted the Graph permissions above
Connect-MgGraph -Scopes 'DeviceLocalCredential.ReadBasic.All','Device.Read.All'
Get-LapsAADPassword -DeviceIds '<device-name-or-id>'

# Password (needs DeviceLocalCredential.Read.All); stays a SecureString without -AsPlainText
Get-LapsAADPassword -DeviceIds '<device-id>' -IncludePasswords""")],
    "rec": [], "src": S("int_pol", "entra", "getaad", "scn_entra"), "marker": "official"},
  ]},

 {"id": "migrate", "title": "Retire legacy LAPS and old Group Policy", "time": "1–3 weeks alongside the rings", "deep": False,
  "goal": "No device has two products managing the same local account, and no stale GPO or legacy CSE is left that could take over if the Intune policy is removed.",
  "steps": [
   {"t": "Remove the legacy Microsoft LAPS client and stale GPO settings",
    "check": "In-scope devices no longer have the legacy LAPS Group Policy client-side extension installed, and no Windows LAPS or legacy LAPS GPO targets them",
    "do": ["The Intune CSP root wins over Group Policy and legacy LAPS, so the Intune policy takes effect even with old settings present. But if you later remove the Intune policy, the next root with settings becomes active again. Clean up the old roots instead of relying on precedence.",
           "Learn states that Windows LAPS and legacy Microsoft LAPS must not manage the same local account at the same time; it is a security risk and not supported. Legacy LAPS counts as installed when its client-side extension is registered, which Learn says you can detect under `HKLM\\Software\\Microsoft\\Windows NT\\CurrentVersion\\Winlogon\\GPExtensions\\{D76B9641-3288-4f75-942D-087DE603E3EA}` (DllName value).",
           "Uninstall the legacy LAPS MSI with your normal app removal process (for example an Intune Win32 uninstall), and unlink legacy and Windows LAPS GPOs from OUs that hold Intune-managed hybrid devices once the pilot proves backup to Entra ID.",
           "Rollback: re-link the GPO. Keep the GPO and the MSI package for one rotation cycle after removal."],
    "pit": ["Hybrid joined devices that move from AD backup to Entra ID backup lose the AD history of their password. Record which directory a device used before the switch.",
            "Removing the legacy client before the Intune policy is active leaves the device unmanaged for that period."],
    "code": [("Detect legacy LAPS and other policy roots (read-only)", r"""$cse = 'HKLM:\Software\Microsoft\Windows NT\CurrentVersion\Winlogon\GPExtensions\{D76B9641-3288-4f75-942D-087DE603E3EA}'
[pscustomobject]@{
  LegacyLapsCse = (Get-ItemProperty -Path $cse -Name DllName -ErrorAction SilentlyContinue).DllName
  CspRoot       = Test-Path 'HKLM:\Software\Microsoft\Policies\LAPS'
  GpoRoot       = Test-Path 'HKLM:\Software\Microsoft\Windows\CurrentVersion\Policies\LAPS'
  LegacyRoot    = Test-Path 'HKLM:\Software\Policies\Microsoft Services\AdmPwd'
}""")],
    "rec": [], "src": S("polset", "legacy", "int_over"), "marker": "official"},
  ]},

 {"id": "operate", "title": "Operate, troubleshoot and roll back", "time": "ongoing", "deep": False,
  "goal": "Rotation, retrieval and failures are visible, and the help desk has a documented process for manual rotation and for devices that fail backup.",
  "steps": [
   {"t": "Manual rotation and monitoring",
    "check": "The help desk rotates the password after every use, rotations show as Complete in Device actions status, and failed backups are reviewed weekly",
    "do": ["Rotate from Intune: Devices > All devices > device > ... > Rotate local admin password, then confirm. It can take a few minutes and shows as Pending, then Complete in Device actions status. Each manual rotation is audited.",
           "A manual rotation resets the clock for Password Age Days. Entra joined devices must be online when you request it or the request fails. Rotation is one device at a time; there is no bulk action.",
           "A device that has not backed up its account fails every rotate request. Review devices with no 10029 event or no Local admin password data each week."],
    "pit": ["If the help desk uses the password and nobody rotates it, it stays valid until Password Age Days or the post-authentication action. Make rotate-after-use part of the ticket.",
            "Offline Entra joined laptops cannot be rotated on demand. The post-authentication action is your safety net for them."],
    "rec": [], "src": S("int_pol"), "marker": "official"},
   {"t": "Troubleshooting and rollback",
    "check": "Known failure modes have a documented fix, and the rollback (unassign policy, keep the last password) has been rehearsed on a pilot device",
    "do": ["Policy shows a conflict: two LAPS policies or a user-group and a device-group assignment reach the device. Remove one; settings keep their last value until then.",
           "No password in the portal: check that the tenant switch is on, the device is enabled in Entra ID, Backup Directory matches the join type, and the Operational log has 10029. Use Get-LapsDiagnostics if not.",
           "Account not managed: the name in Administrator Account Name does not exist on the device (manual mode), or the policy now points at a different account.",
           "Rollback: unassign the Intune policy. Settings then come from the next policy root with any settings, or defaults. Retrieve and store the last password through an approved process first if you still need access."],
    "pit": ["Deleting stale devices in Entra ID removes their LAPS passwords. Retrieve any password you still need before the clean-up job runs.",
            "Mixing AD backup and Entra ID backup in one policy is not possible; LAPS backs up to one directory or the other."],
    "rec": [], "src": S("int_pol", "int_over", "csp", "polset", "diag"), "marker": "official"},
  ]},
]
