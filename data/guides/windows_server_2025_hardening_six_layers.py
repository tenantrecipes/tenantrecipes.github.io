"""Pillar guide: harden Windows Server 2025 in six layers (trusted host, what can run, privileged access, network access, weaknesses, data protection and recovery).
Structure follows the infographic in the Microsoft ITOps Talk post 'Some tools and techniques for hardening Windows Server' (22 July 2026, 19 techniques).
Every command, event ID, parameter and requirement was checked against the Microsoft Learn / Microsoft Support pages linked per step (13 December 2026); nothing was lab-tested.
Security content describes what is exposed and how to protect it; it never describes how to exploit anything.
Text in `backticks` renders as <code>. 'rec' = recipe ids, 'tools' = /tools/ ids, 'guides' = other guide slugs."""

SLUG = "windows-server-2025-hardening-six-layers"
TIER = "pillar"
PUBLISHED = "2026-12-13"
VERIFIED = "2026-12-13"
TITLE = "Harden Windows Server 2025 in six layers"
SHORT = "Windows Server 2025 hardening"
DESC = ("A role-first hardening programme for Windows Server 2025 in six layers and 19 techniques: Secured-core, Server Core and OSConfig baselines; "
        "Defender Antivirus, ASR rules and App Control for Business; separate admin identities, JEA, Windows LAPS, gMSA/dMSA and Credential Guard; "
        "Defender Firewall, Remote Desktop and SMB; risk-based patching, advanced auditing and central alerting; TLS, BitLocker and isolated backups. "
        "Each technique lists what it protects against, verification commands, pitfalls and rollback, plus a pilot, ring and exception-tracking rollout.")
BADGE = "fact-checked against Microsoft Learn, Microsoft Support and MSRC, starting from the infographic and post by Orin Thomas (22 Jul 2026)"
SRC_LABEL = "Official sources"
TAGS = ("windows-server", "hardening", "defender", "laps", "smb", "bitlocker")
RELATED = ("tiered-windows-ad-hardening", "windows-11-cis-hardening", "azure-update-manager-enterprise-patching")
TIME_NOTE = ("Time estimates are our planning figures for one server role with a handful of pilot servers, not Microsoft numbers. "
             "Most calendar time goes to audit-mode observation (ASR, App Control, NTLM, SMB signing) and to restore tests, not to the settings themselves.")

NOTICE = {"title": "What is not verified",
          "text": ("Nothing on this page has been lab-tested by Tenant Recipes; every command, parameter, event ID and requirement was checked against the linked Microsoft documentation. "
                   "The layer grouping and the pilot / rings / verify / exceptions flow follow the source infographic as described to us; the blog text itself lists the techniques in a different order and has no rollout section, so the rollout phase is our own structure. "
                   "Microsoft's own pages disagree on whether Windows Server 2025 disables TLS 1.0 and 1.1 by default (see step 6.1), so verify the effective state on every host. "
                   "Where Learn gives no command or event ID we say so instead of guessing.")}

INTRO = [
    "In July 2026 the Microsoft ITOps Talk blog published a list of 19 techniques for hardening Windows Server, with an infographic that sorts them into six layers. "
    "This guide turns that list into a build order for Windows Server 2025 and adds what an admin needs when the change request lands: what each control protects against, how to prove it is active on the host, what usually breaks and how to back it out.",
    "The organising idea is the infographic's: start with the server's role, limit what can run and who can connect, and keep evidence and backups off the host. "
    "Layers 1 to 4 shrink what an attacker can use. Layer 5 makes the remaining weaknesses and attacker activity visible. Layer 6 assumes something got through anyway and keeps data protected and restorable. "
    "A seventh phase covers the rollout: pilot, rings, on-server verification and an exception register.",
    "Scope: Windows Server 2025. OSConfig, which delivers several of the scenarios below, does not support earlier Windows Server versions; where a technique also works on older releases we say so. "
    "The text is for people who already run Windows Server and AD, so it skips definitions and goes straight to settings, commands and failure modes. It is defensive only.",
]

NAMING = ("Scope: Windows Server 2025 member servers, workgroup servers and domain controllers, on-premises or Azure Arc-enabled. "
          "Where a control differs by role (OSConfig baseline scenario, LAPS, Credential Guard, dMSA) the step says which. "
          "Tenant Recipes is not affiliated with Microsoft or any tool vendor. Commands are shown for review; run them first on a pilot server.")


def S(*keys):
    return [L[k] for k in keys]


ML = "https://learn.microsoft.com/en-us/"
L = {
    "blog": ("Microsoft ITOps Talk Blog: Some tools and techniques for hardening Windows Server (22 July 2026)", "https://techcommunity.microsoft.com/blog/itopstalkblog/some-tools-and-techniques-for-hardening-windows-server/4539840"),
    "osc_over": ("OSConfig security configuration for Windows Server (overview, drift control)", ML + "windows-server/security/osconfig/osconfig-overview"),
    "osc_base": ("Deploy Windows Server 2025 security baselines locally with OSConfig", ML + "windows-server/security/osconfig/osconfig-how-to-configure-security-baselines"),
    "osc_ac": ("Configure App Control for Business by using OSConfig", ML + "windows-server/security/osconfig/osconfig-how-to-configure-app-control-for-business"),
    "sc": ("What is Secured-core server?", ML + "windows-server/security/secured-core-server"),
    "core": ("Server Core vs Server with Desktop Experience install options", ML + "windows-server/get-started/install-options-server-core-desktop-experience"),
    "gwf": ("Get-WindowsFeature", ML + "powershell/module/servermanager/get-windowsfeature"),
    "uwf": ("Uninstall-WindowsFeature", ML + "powershell/module/servermanager/uninstall-windowsfeature"),
    "netconn": ("Get-NetTCPConnection", ML + "powershell/module/nettcpip/get-nettcpconnection"),
    "tpm": ("Get-Tpm", ML + "powershell/module/trustedplatformmodule/get-tpm"),
    "sboot": ("Confirm-SecureBootUEFI", ML + "powershell/module/secureboot/confirm-securebootuefi"),
    "hvci": ("Enable memory integrity: validate VBS features with Win32_DeviceGuard", ML + "windows/security/hardware-security/enable-virtualization-based-protection-of-code-integrity"),
    "cg": ("Credential Guard overview (default enablement, domain controllers)", ML + "windows/security/identity-protection/credential-guard/"),
    "cg_cfg": ("Configure Credential Guard (verify, UEFI lock)", ML + "windows/security/identity-protection/credential-guard/configure"),
    "lsa": ("Configure added LSA protection (RunAsPPL, audit mode, event 12)", ML + "windows-server/security/credentials-protection-and-management/configuring-additional-lsa-protection"),
    "mde_srv": ("Onboard Windows servers to Defender for Endpoint", ML + "defender-endpoint/onboard-server"),
    "tamper": ("Tamper protection overview", ML + "defender-endpoint/tamper-protection-overview"),
    "mpstat": ("Get-MpComputerStatus", ML + "powershell/module/defender/get-mpcomputerstatus?view=windowsserver2022-ps"),
    "mdav_excl": ("Configure Defender Antivirus exclusions", ML + "defender-endpoint/configure-exclusions-microsoft-defender-antivirus"),
    "asr_enable": ("Enable attack surface reduction rules (PowerShell, modes)", ML + "defender-endpoint/enable-attack-surface-reduction"),
    "asr_ref": ("Attack surface reduction rules reference (rule support per OS)", ML + "defender-endpoint/attack-surface-reduction-rules-reference"),
    "asr_evt": ("Attack surface reduction events in Windows Event Viewer", ML + "defender-endpoint/attack-surface-reduction-windows-events"),
    "np": ("Enable network protection (Windows Server opt-in, verify)", ML + "defender-endpoint/enable-network-protection"),
    "np_main": ("Network protection (events 1125, 1126, 5007)", ML + "defender-endpoint/network-protection"),
    "ac_events": ("Understanding App Control event IDs (3076, 3077, 3089)", ML + "windows/security/application-security/application-control/app-control-for-business/operations/event-id-explanations"),
    "ac_audit": ("Use audit events to create App Control policy rules", ML + "windows/security/application-security/application-control/app-control-for-business/deployment/audit-appcontrol-policies"),
    "jea": ("Just Enough Administration overview", ML + "powershell/scripting/security/remoting/jea/overview"),
    "jea_reg": ("Register JEA configurations", ML + "powershell/scripting/security/remoting/jea/register-jea"),
    "jea_cap": ("Get-PSSessionCapability", ML + "powershell/module/microsoft.powershell.core/get-pssessioncapability"),
    "wac_ua": ("User access options with Windows Admin Center", ML + "windows-server/manage/windows-admin-center/plan/user-access-options"),
    "pam": ("Privileged Access Management for AD DS (time-bound group membership)", ML + "microsoft-identity-manager/pam/privileged-identity-management-for-active-directory-domain-services"),
    "pim": ("Microsoft Entra Privileged Identity Management", ML + "entra/id-governance/privileged-identity-management/pim-configure"),
    "laps": ("Windows LAPS overview (join-state backup rules)", ML + "windows-server/identity/laps/laps-overview"),
    "laps_ad": ("Windows LAPS scenario: Windows Server Active Directory", ML + "windows-server/identity/laps/laps-scenarios-windows-server-active-directory"),
    "laps_evt": ("Use Windows LAPS event logs (10018, 10020, 10029, 10031)", ML + "windows-server/identity/laps/laps-management-event-log"),
    "laps_ps": ("Windows LAPS PowerShell cmdlets", ML + "windows-server/identity/laps/laps-management-powershell"),
    "laps_aud": ("Set-LapsADAuditing", ML + "powershell/module/laps/set-lapsadauditing?view=windowsserver2025-ps"),
    "laps_diag": ("Get-LapsDiagnostics", ML + "powershell/module/laps/get-lapsdiagnostics?view=windowsserver2025-ps"),
    "laps_arc": ("What is LAPS for Azure Arc (preview)?", ML + "azure/osconfig/overview-laps-azure-arc"),
    "gmsa": ("Getting started with group managed service accounts", ML + "windows-server/identity/ad-ds/manage/group-managed-service-accounts/group-managed-service-accounts/getting-started-with-group-managed-service-accounts"),
    "dmsa": ("Delegated Managed Service Accounts overview", ML + "windows-server/identity/ad-ds/manage/delegated-managed-service-accounts/delegated-managed-service-accounts-overview"),
    "dmsa_set": ("Setting up delegated Managed Service Accounts (migration, undo, events 307-309)", ML + "windows-server/identity/ad-ds/manage/delegated-managed-service-accounts/delegated-managed-service-accounts-set-up-dmsa"),
    "cve53779": ("MSRC: CVE-2025-53779 Windows Kerberos elevation of privilege (dMSA)", "https://msrc.microsoft.com/update-guide/vulnerability/CVE-2025-53779"),
    "ntlm_kb": ("Microsoft Support: Overview of NTLM auditing enhancements (events 4020-4023)", "https://support.microsoft.com/en-us/servicing/os/windows/2025/07/overview-of-ntlm-auditing-enhancements-in-windows-11-version-24h2-and-windows-server-2025"),
    "ntlm_evt": ("Viewing events for assessing NTLM usage (events 8001-8004)", ML + "previous-versions/windows/it-pro/windows-server-2008-R2-and-2008/jj865682(v=ws.10)"),
    "ntlm_in": ("Network security: Restrict NTLM: Incoming NTLM traffic (audit first)", ML + "previous-versions/windows/it-pro/windows-10/security/threat-protection/security-policy-settings/network-security-restrict-ntlm-incoming-ntlm-traffic"),
    "kb_rc4": ("KB5073381: Manage Kerberos KDC usage of RC4 (CVE-2026-20833, KDCSVC events 201-209)", "https://support.microsoft.com/en-us/servicing/os/windows/2025/11/how-to-manage-kerberos-kdc-usage-of-rc4-for-service-account-ticket-issuance-changes-related-to-cve-2"),
    "kerb_enc": ("Network security: Configure encryption types allowed for Kerberos", ML + "previous-versions/windows/it-pro/windows-10/security/threat-protection/security-policy-settings/network-security-configure-encryption-types-allowed-for-kerberos"),
    "fw_prof": ("Set-NetFirewallProfile (parameters)", ML + "powershell/module/netsecurity/set-netfirewallprofile"),
    "fw_rule": ("Get-NetFirewallRule", ML + "powershell/module/netsecurity/get-netfirewallrule"),
    "fw_port": ("Get-NetFirewallPortFilter", ML + "powershell/module/netsecurity/get-netfirewallportfilter"),
    "fw_rec": ("Windows Firewall rules (rule merging, tags)", ML + "windows/security/operating-system-security/network-security/windows-firewall/rules"),
    "fw_log": ("Configure Windows Firewall logging", ML + "windows/security/operating-system-security/network-security/windows-firewall/configure-logging"),
    "rcg": ("Remote Credential Guard and Restricted Admin mode", ML + "windows/security/identity-protection/remote-credential-guard"),
    "rds_mfa": ("Plan multifactor authentication for Remote Desktop Services", ML + "windows-server/remote/remote-desktop-services/rds-plan-mfa"),
    "tsgen": ("Win32_TSGeneralSetting class (UserAuthenticationRequired)", ML + "windows/win32/termserv/win32-tsgeneralsetting"),
    "smb_hard": ("SMB security hardening", ML + "windows-server/storage/file-server/smb-security-hardening"),
    "smb_sign": ("Control SMB signing behavior", ML + "windows-server/storage/file-server/smb-signing"),
    "smb1": ("Detect, enable and disable SMBv1, SMBv2 and SMBv3 (SMBv1 audit, event 3000)", ML + "windows-server/storage/file-server/troubleshoot/detect-enable-and-disable-smbv1-v2-v3"),
    "smb_guest": ("How to enable insecure guest logons in SMB2 and SMB3", ML + "windows-server/storage/file-server/enable-insecure-guest-logons-smb2-and-smb3"),
    "smb_set": ("Set-SmbServerConfiguration (parameters)", ML + "powershell/module/smbshare/set-smbserverconfiguration?view=windowsserver2025-ps"),
    "smb_sec": ("Secure SMB traffic in Windows Server", ML + "windows-server/storage/file-server/smb-secure-traffic"),
    "aum": ("What is Azure Update Manager?", ML + "azure/update-manager/overview"),
    "aum_arg": ("Azure Update Manager operations data in Azure Resource Graph", ML + "azure/update-manager/query-logs"),
    "mdvm": ("Microsoft Defender Vulnerability Management", ML + "defender-vulnerability-management/defender-vulnerability-management"),
    "depr": ("Features removed or no longer developed in Windows Server 2025 (WSUS)", ML + "windows-server/get-started/removed-deprecated-features-windows-server-2025"),
    "hotfix": ("Get-HotFix", ML + "powershell/module/microsoft.powershell.management/get-hotfix"),
    "auditpol": ("auditpol get", ML + "windows-server/administration/windows-commands/auditpol-get"),
    "cmdline": ("Command line process auditing (event 4688)", ML + "windows-server/identity/ad-ds/manage/component-updates/command-line-process-auditing"),
    "ps_gpo": ("about_Group_Policy_Settings (PowerShell script block logging, transcription)", ML + "powershell/module/microsoft.powershell.core/about/about_group_policy_settings?view=powershell-5.1"),
    "ps_log": ("about_Logging_Windows (event 4104, protected event logging)", ML + "powershell/module/microsoft.powershell.core/about/about_logging_windows"),
    "ev_sec": ("Set event log security locally or via Group Policy", ML + "troubleshoot/windows-server/group-policy/set-event-log-security-locally-or-via-group-policy"),
    "ev1102": ("1102(S): The audit log was cleared", ML + "previous-versions/windows/it-pro/windows-10/security/threat-protection/auditing/event-1102"),
    "appl": ("Appendix L: Events to monitor", ML + "windows-server/identity/ad-ds/plan/appendix-l--events-to-monitor"),
    "wef": ("Use Windows Event Forwarding to help with intrusion detection", ML + "windows/security/operating-system-security/device-management/use-windows-event-forwarding-to-assist-in-intrusion-detection"),
    "sentinel": ("Windows Security Events via AMA connector for Microsoft Sentinel", ML + "azure/sentinel/data-connectors/windows-security-events-via-ama"),
    "tls_dep": ("TLS 1.0 and TLS 1.1 deprecation in Windows (re-enabling, registry values)", ML + "windows/win32/secauthn/tls-10-11-deprecation-in-windows"),
    "tls_prot": ("Protocols in TLS/SSL (Schannel SSP): protocol support per Windows version", ML + "windows/win32/secauthn/protocols-in-tls-ssl--schannel-ssp-"),
    "tls_reg": ("Transport Layer Security (TLS) registry settings", ML + "windows-server/security/tls/tls-registry-settings"),
    "tls_cs": ("TLS cipher suites in Windows Server 2025 and later", ML + "windows/win32/secauthn/tls-cipher-suites-in-windows-server-2025"),
    "tlscs_cmd": ("Get-TlsCipherSuite", ML + "powershell/module/tls/get-tlsciphersuite"),
    "bl_ops": ("BitLocker operations guide (status, key protectors, backup to AD/Entra, suspend/resume)", ML + "windows/security/operating-system-security/data-protection/bitlocker/operations-guide"),
    "bl_rec": ("BitLocker recovery overview", ML + "windows/security/operating-system-security/data-protection/bitlocker/recovery-overview"),
    "bl_plan": ("BitLocker planning guide", ML + "windows/security/operating-system-security/data-protection/bitlocker/planning-guide"),
    "bl_srv": ("Install BitLocker on Windows Server", ML + "windows/security/operating-system-security/data-protection/bitlocker/install-server"),
    "bl_cfg": ("Configure BitLocker (recovery-information policies)", ML + "windows/security/operating-system-security/data-protection/bitlocker/configure"),
    "bl_vol": ("Get-BitLockerVolume", ML + "powershell/module/bitlocker/get-bitlockervolume"),
    "wbver": ("wbadmin get versions", ML + "windows-server/administration/windows-commands/wbadmin-get-versions"),
    "wbsum": ("Get-WBSummary", ML + "powershell/module/windowsserverbackup/get-wbsummary"),
    "wbss": ("wbadmin start systemstatebackup", ML + "windows-server/administration/windows-commands/wbadmin-start-systemstatebackup"),
}

PHASES = [
 {"id": "role", "title": "Start with the role: profile, exceptions and a way back in", "time": "2–3 days per server role", "deep": False,
  "goal": "Each server role has a written profile, one owner of its settings, and an emergency path that still works after you restrict the network.",
  "steps": [
   {"t": "Write the role profile and secure the emergency path",
    "check": "Per role there is a one-page profile (roles, features, agents, listening ports, admin groups, settings authority) and a console or out-of-band recovery path that was tested this quarter",
    "do": ["Protects against: hardening that is generic where it should be role-specific, and lock-outs caused by your own controls. The source post frames every technique the same way: apply it by role, test against representative workloads, document approved exceptions, and keep tested console and recovery access in case a control breaks management or compatibility.",
           "Build the profile from the running server, not from the design document: installed roles and features, services and agents, listening ports and owning processes, local and domain admin groups, and which dependencies (backup, monitoring, patching, identity) need to keep working.",
           "Name one management authority per setting group: OSConfig locally, Azure Policy through Azure Arc, Windows Admin Center, or Group Policy. OSConfig's documentation warns that configuring the same setting by two methods causes conflicts and, with drift control, settings that keep flipping between sources, so remove one source when values differ.",
           "Record how you get in when the network path is closed: hypervisor console, out-of-band management or a documented break-glass procedure that does not depend on the firewall rules, RDP gateway or identity services you are about to change.",
           "Rollback: nothing to roll back, but this step defines the rollback of every later one. If you cannot name the recovery path for a server, do not start Layer 1 on it."],
    "pit": ["A profile copied from another role hides dependencies. A file server and a domain controller share a baseline family but not the same exceptions.",
            "The emergency path is only real if someone has used it recently. Test sign-in on the console with the break-glass account, not just that the account exists."],
    "code": [("Inventory what the server really runs (read-only)", r"""# Installed roles and features
Get-WindowsFeature | Where-Object Installed | Select-Object Name, DisplayName

# Listening TCP ports with the owning process
Get-NetTCPConnection -State Listen |
  Select-Object LocalAddress, LocalPort,
    @{n='Process'; e={ (Get-Process -Id $_.OwningProcess -ErrorAction SilentlyContinue).Name }} |
  Sort-Object LocalPort, LocalAddress"""),
             ("Local administrators (compare with the role profile)", r"""Get-LocalGroupMember -Group 'Administrators'""")],
    "rec": [], "src": S("blog", "osc_base", "gwf", "netconn"), "marker": "official"},
  ]},

 {"id": "host", "title": "Layer 1 – Build a trusted host", "time": "1–2 weeks", "deep": False,
  "goal": "The server boots into a verified chain, runs only the roles it needs, and is held to a role-matched baseline whose drift is detected and corrected.",
  "steps": [
   {"t": "Secured-core platform: TPM 2.0, Secure Boot, VBS and kernel protections",
    "check": "On supported hardware or VMs, Get-Tpm, Confirm-SecureBootUEFI and Win32_DeviceGuard show TPM ready, Secure Boot on, and the VBS-backed services you expect running, with evidence stored per server",
    "do": ["Protects against: bootkits, firmware tampering, malicious or vulnerable kernel drivers, DMA attacks during boot and runtime, and credential extraction from the OS. Microsoft separates a recommended baseline (TPM 2.0 and Secure Boot, both required for Windows Server hardware certification, plus VBS and HVCI) from Secured-core, which adds Boot DMA protection (IOMMU) and System Guard Secure Launch (DRTM-capable Intel or AMD hardware, since Windows Server 2022).",
           "Enable TPM 2.0, UEFI Secure Boot, virtualization extensions and IOMMU/DMA protection in firmware, update firmware, TPM firmware and drivers first, then apply the OSConfig Secured-core scenario and restart.",
           "Verify the running state rather than the assigned policy. In Win32_DeviceGuard, SecurityServicesRunning contains 1 for Credential Guard, 2 for memory integrity, 3 for System Guard Secure Launch and 5 for kernel-mode hardware-enforced stack protection (6 means audit mode).",
           "Rollback: Remove-OSConfigDesiredConfiguration -Scenario SecuredCore, then restart. Microsoft states that on removal OSConfig cannot guarantee settings return to their pre-managed values, so take a checkpoint or backup before the pilot."],
    "pit": ["Incompatible kernel drivers can stop VBS or HVCI from activating or affect boot reliability. Test older drivers on the pilot server before you enforce.",
            "VBS adds a workload-dependent performance cost and needs a hypervisor that exposes the features to the guest. A VM that passes the Secure Boot check can still fail the VBS check.",
            "OSConfig baselines initially enable some protections, such as kernel shadow stacks, in audit mode. Do not report them as enforced until the running-state check shows it."],
    "code": [("Verify the platform (elevated PowerShell)", r"""Get-Tpm | Select-Object TpmPresent, TpmReady, TpmEnabled, TpmActivated
Confirm-SecureBootUEFI   # True = enabled; 'Cmdlet not supported on this platform' = BIOS boot or no Secure Boot support

Get-CimInstance -ClassName Win32_DeviceGuard -Namespace root\Microsoft\Windows\DeviceGuard |
  Select-Object SecurityServicesConfigured, SecurityServicesRunning, AvailableSecurityProperties, RequiredSecurityProperties"""),
             ("Apply and check the OSConfig Secured-core scenario", r"""Install-Module -Name Microsoft.OSConfig -Scope AllUsers -Force
Set-OSConfigDesiredConfiguration -Scenario SecuredCore -Default
# restart, then:
Get-OSConfigDesiredConfiguration -Scenario SecuredCore |
  ft Name, @{ Name = 'Status'; Expression = { $_.Compliance.Status } }, @{ Name = 'Reason'; Expression = { $_.Compliance.Reason } } -AutoSize -Wrap""")],
    "rec": [], "src": S("blog", "sc", "osc_base", "hvci", "tpm", "sboot"), "marker": "official"},
   {"t": "Server Core, with only the roles, features and agents the workload needs",
    "check": "The install-option decision is recorded per workload before deployment, and the server has only its listed roles, features and agents installed",
    "do": ["Protects against: exploitation of code you do not need, interactive misuse and browsing from servers, and the patch load of unused components. Microsoft recommends Server Core unless a workload needs the Desktop Experience; Server Core has a greatly reduced attack surface and is managed with PowerShell, SConfig, Windows Admin Center, RSAT or Server Manager remotely.",
           "Confirm that the application vendor supports Server Core before you build. Windows Server 2025 cannot convert between Server Core and Desktop Experience after installation, so the wrong choice means a clean reinstall.",
           "Install only the roles, features and agents from the role profile. Remove unused ones only after dependency testing, and keep web browsing off servers. Where practical, dedicate a server to one security or workload role.",
           "Rollback: removing a feature is reversible by reinstalling it (Install-WindowsFeature), possibly with a restart. The install option itself is not reversible in place, so the only rollback is a rebuild: keep the build automation current."],
    "pit": ["Some roles and features are not available on Server Core. Some can be added through the App Compatibility Feature on Demand, which also adds back management consoles, so treat it as an exception with an owner.",
            "Administrators who only know the GUI will fall back to RDP and local consoles. Make remote management, SConfig and your automation the documented path before cut-over.",
            "Uninstalling features or disabling services on dependency guesses breaks monitoring, backup or recovery agents. Check each against the role profile first."],
    "code": [("Review what is installed and remove what the profile does not list", r"""Get-WindowsFeature | Where-Object Installed | Select-Object Name, DisplayName

# Review first with -WhatIf, then remove; a restart may be required
Uninstall-WindowsFeature -Name <FeatureName> -WhatIf
Uninstall-WindowsFeature -Name <FeatureName>"""),
             ("Services and listeners that remain", r"""Get-Service | Where-Object Status -eq 'Running' | Sort-Object DisplayName | Select-Object Name, DisplayName
Get-NetTCPConnection -State Listen | Select-Object LocalPort, OwningProcess | Sort-Object LocalPort -Unique""")],
    "rec": [], "src": S("blog", "core", "gwf", "uwf", "netconn"), "marker": "official"},
   {"t": "OSConfig security baseline matched to the role, with drift control",
    "check": "Each server has the baseline scenario for its role applied and restarted, compliance reviewed, exceptions recorded centrally, and local administrator passwords changed where the baseline requires it",
    "do": ["Protects against: insecure defaults, legacy protocols, inconsistent admin choices and configuration drift. Microsoft groups the baseline into network exposure, credential theft resistance, lateral movement prevention, persistence and tamper blocking, and auditing. The current baseline has 344 settings for member servers, 347 for domain controllers and 319 for workgroup members.",
           "Pick the scenario by role: SecurityBaseline/WindowsServer/2025/MemberServer, /DomainController or /WorkgroupMember. Companion scenarios exist for Defender Antivirus, Windows LAPS (member servers only) and Secured-core. Apply the baseline first to a representative test server, then in rings. Applying or removing a baseline requires a restart.",
           "After applying the member server or workgroup baselines you must change the local administrator password to meet the baseline policy (minimum 14 characters, local accounts only). The baseline also enforces SMB 3.0 minimum and TLS 1.2 minimum, and disables copy and paste of files from RDP sessions, so expect these in your pilot findings.",
           "Drift control is on once a scenario is applied: OSConfig detects and corrects deviations through a refresh task. Intentional changes must therefore go through OSConfig (Set-OSConfigDesiredConfiguration -Setting ... -Value ...), otherwise they are reverted. If you manage the same setting with Group Policy or Intune, remove one source.",
           "Updating: update the Microsoft.OSConfig module, then reapply the scenario. A newer baseline version fully replaces the older one, and you are prompted to remove the previous version first.",
           "Rollback: Remove-OSConfigDesiredConfiguration -Scenario <name> and restart. Reversion to the exact pre-baseline state is not guaranteed, so use checkpoints or backups in the pilot and roll back per server, not by disabling drift control broadly. On Azure Arc, if the server role changes after connecting, delete and reapply the assignment so Azure Policy machine configuration detects the new role."],
    "pit": ["Legacy applications, authentication methods, network flows or management tools that rely on weaker settings fail after the baseline. Record each as a named exception with the OSConfig setting, not as a reason to weaken the whole baseline.",
            "Drift control reverses emergency changes made outside the owning authority. Put the break-glass procedure in the runbook, including how to change a setting through OSConfig.",
            "OSConfig supports Windows Server 2025 only. Earlier servers need a different baseline mechanism (Group Policy, Intune or a security compliance toolkit)."],
    "code": [("Apply, verify and customise (member server shown)", r"""Install-Module -Name Microsoft.OSConfig -Scope AllUsers -Force
Get-Module -ListAvailable -Name Microsoft.OSConfig        # module (= baseline) version

Set-OSConfigDesiredConfiguration -Scenario SecurityBaseline/WindowsServer/2025/MemberServer -Default
# restart, then:
Get-OSConfigDesiredConfiguration -Scenario SecurityBaseline/WindowsServer/2025/MemberServer |
  ft Name, @{ Name = 'Status'; Expression = { $_.Compliance.Status } }, @{ Name = 'Reason'; Expression = { $_.Compliance.Reason } } -AutoSize -Wrap

# Count results by status without assuming the status strings
Get-OSConfigDesiredConfiguration -Scenario SecurityBaseline/WindowsServer/2025/MemberServer |
  Group-Object { $_.Compliance.Status } | Select-Object Name, Count

# Documented customisation pattern (example setting from Microsoft's article)
Set-OSConfigDesiredConfiguration -Scenario SecurityBaseline/WindowsServer/2025/MemberServer -Setting AuditDetailedFileShare -Value 3"""),
             ("Update to a newer baseline, or remove", r"""Update-Module -Name Microsoft.OSConfig
Set-OSConfigDesiredConfiguration -Scenario SecurityBaseline/WindowsServer/2025/MemberServer -Default   # confirm the prompt to remove the old version; restart

Remove-OSConfigDesiredConfiguration -Scenario SecurityBaseline/WindowsServer/2025/MemberServer          # restart afterwards""")],
    "rec": [], "tools": ["hardeningkitty"], "guides": ["windows-11-cis-hardening"], "src": S("blog", "osc_over", "osc_base"), "marker": "official"},
  ]},

 {"id": "run", "title": "Layer 2 – Control what can run", "time": "3–6 weeks (mostly audit-mode observation)", "deep": True,
  "goal": "Only trusted, observed code runs: antivirus and EDR are active and tamper-protected, ASR rules and network protection have moved from audit to block per workload, and an App Control allowlist is enforced.",
  "steps": [
   {"t": "Defender Antivirus in real-time mode, tamper protection and Defender for Endpoint onboarding",
    "check": "Get-MpComputerStatus shows the antivirus service, real-time protection and tamper protection on with current signatures, the Sense service runs, and every manual exclusion has an owner and a review date",
    "do": ["Protects against: malware, ransomware, web and network-delivered payloads, suspicious process behaviour and credential theft that signatures alone miss. Run Defender Antivirus in active mode unless a documented, tested architecture needs another product (passive mode can only be confirmed once the Defender for Endpoint sensor is running).",
           "Use the OSConfig Defender/Antivirus/WindowsServer/2025 scenario as the Server 2025 starting point, or an equivalent centrally managed policy. Enable real-time, behaviour monitoring, cloud-delivered protection, sample submission and frequent intelligence updates, and onboard to Defender for Endpoint or Defender for Servers. Windows Server 2019 and later have the antivirus and the EDR sensor built in.",
           "Tamper protection is supported on Windows Server 2016 and later. Enable it centrally, and review Microsoft's built-in, automatic server-role and workload-specific exclusions before adding a manual one. Keep exclusions narrow; broad path, process or extension exclusions are places for malware to hide.",
           "Rollback: remove or narrow a manual exclusion with Remove-MpPreference, or Remove-OSConfigDesiredConfiguration -Scenario Defender/Antivirus/WindowsServer/2025. Treat a performance exclusion as a time-boxed exception: measure first, then exclude."],
    "pit": ["High-throughput workloads (file, database, build servers) can see CPU and I/O overhead. The remedy is a tested, narrow exclusion from Microsoft's workload guidance, not turning real-time protection off.",
            "Cloud-delivered protection and telemetry need outbound connectivity and may have privacy or data-residency implications. Confirm proxy and licensing before onboarding.",
            "Another vendor's antivirus as primary product puts Defender into passive mode. Verify that state on purpose; do not discover it during an incident."],
    "code": [("Verify protection state and exclusions", r"""Get-MpComputerStatus |
  Select-Object AMServiceEnabled, AMRunningMode, RealTimeProtectionEnabled, BehaviorMonitorEnabled,
                IsTamperProtected, AntivirusSignatureLastUpdated

sc.exe query Windefend
sc.exe query sense          # Defender for Endpoint sensor; should be RUNNING after onboarding

Get-MpPreference | Select-Object ExclusionPath, ExclusionExtension, ExclusionProcess"""),
             ("Apply the Server 2025 antivirus scenario", r"""Set-OSConfigDesiredConfiguration -Scenario Defender/Antivirus/WindowsServer/2025 -Default
Get-OSConfigDesiredConfiguration -Scenario Defender/Antivirus/WindowsServer/2025 |
  ft Name, @{ Name = 'Status'; Expression = { $_.Compliance.Status } }, @{ Name = 'Reason'; Expression = { $_.Compliance.Reason } } -AutoSize -Wrap""")],
    "rec": [], "src": S("blog", "osc_base", "mde_srv", "tamper", "mpstat", "mdav_excl"), "marker": "official"},
   {"t": "Attack surface reduction rules in audit before block, plus network protection",
    "check": "Each server role has a rule-by-rule decision, rules ran in audit mode through a full business cycle, exclusions are narrow and documented, and applicable rules are in block mode by ring",
    "do": ["Protects against: high-risk behaviours rather than specific files: ransomware techniques, credential theft, malicious scripts, abuse of trusted tools, vulnerable signed drivers and executable content. Network protection blocks processes from reaching malicious or untrusted destinations, which limits command-and-control and payload delivery.",
           "Decide per role. Microsoft's ASR reference lists which rules apply to which Windows Server version, and the source post warns against reusing a generic workstation profile. Start in audit (or warn) mode, review events for legitimate dependencies, add narrow exclusions, then move rules to block mode on a schedule.",
           "ASR rule actions are 0 or Disabled, 1 or Enabled (block), 2 or AuditMode, 5 or NotConfigured and 6 or Warn. Note that Set-MpPreference overwrites all existing rules and modes with what you specify; use Add-MpPreference to add one rule safely.",
           "Network protection is opt-in on Windows Server: set AllowNetworkProtectionOnWinServer to true before applying the policy, otherwise Defender ignores it. Start in AuditMode, review events 1125 (audit) and 1126 (block), then enable.",
           "Rollback: set the single rule back to AuditMode or Disabled (Add-MpPreference with the same rule ID and a new action), or Remove-MpPreference -AttackSurfaceReductionRules_Ids <id> to remove it; set -EnableNetworkProtection back to AuditMode or Disabled. Move one rule per change so a regression has one suspect."],
    "pit": ["ASR can block legitimate automation, admin tools, installers, scripts or line-of-business software. Audit mode generates telemetry volume; plan collection and review, not just the setting.",
            "Broad exclusions undermine the rule. Scope them to the exact path or process that was seen in the audit events, and review them with the exception register.",
            "Using Set-MpPreference where you meant Add-MpPreference wipes the other rules. Always dump the current rule table before and after a change."],
    "code": [("Audit one rule and review (replace the placeholder with a rule GUID from the ASR reference)", r"""Add-MpPreference -AttackSurfaceReductionRules_Ids <RuleGuid> -AttackSurfaceReductionRules_Actions AuditMode

# Current rules and their actions
$p = Get-MpPreference
0..([math]::Min($p.AttackSurfaceReductionRules_Ids.Count,$p.AttackSurfaceReductionRules_Actions.Count)-1) |
  % { [pscustomobject]@{ Id=$p.AttackSurfaceReductionRules_Ids[$_]; Action=$p.AttackSurfaceReductionRules_Actions[$_] } } | Format-Table -AutoSize

# 1121 = fired in block mode, 1122 = fired in audit mode, 1129 = warn override, 5007 = settings changed
Get-WinEvent -FilterHashtable @{ LogName='Microsoft-Windows-Windows Defender/Operational'; Id=1121,1122,1129,5007 } -MaxEvents 100 |
  Select-Object TimeCreated, Id, Message"""),
             ("Network protection on Windows Server 2019 or later", r"""Set-MpPreference -AllowNetworkProtectionOnWinServer $true -EnableNetworkProtection AuditMode
Get-MpPreference | Select-Object EnableNetworkProtection, AllowNetworkProtectionOnWinServer, AllowNetworkProtectionDownLevel, AllowDatagramProcessingOnWinServer
# 1125 = audit, 1126 = block
Get-WinEvent -FilterHashtable @{ LogName='Microsoft-Windows-Windows Defender/Operational'; Id=1125,1126 } -MaxEvents 50 | Select-Object TimeCreated, Id, Message""")],
    "rec": [], "src": S("blog", "asr_enable", "asr_ref", "asr_evt", "np", "np_main"), "marker": "official"},
   {"t": "App Control for Business: audit event 3076, enforce the tested allowlist, watch event 3077",
    "check": "The default policy and blocklist ran in audit mode, supplemental policies cover every required application, enforcement is staged by ring, and event 3077 and policy health are monitored",
    "do": ["Protects against: unknown malware, ransomware, unauthorised admin utilities, malicious scripts, unapproved drivers and opportunistic payloads that antivirus has not classified. It changes the model from 'run everything except known bad' to 'run only what the policy allows'.",
           "Prerequisite: a production-signed Windows Server 2025 build. Microsoft warns that flight-signed binaries are not permitted and a violation can leave the device unable to start. OSConfig ships a default policy and an application blocklist, each with an Audit and an Enforce scenario.",
           "Audit first: apply both Audit scenarios and look for event 3076 in Microsoft-Windows-CodeIntegrity/Operational (the file would have been blocked if enforced). Export the events as .evtx, create supplemental policies with the App Control Wizard on a client, and apply them with OSConfig. Move to the Enforce scenarios in rings, then monitor event 3077 (file did not pass policy and was blocked).",
           "Remove policies with OSConfig, not manually. If you remove them by hand or with citool, OSConfig drift control reestablishes them after the refresh period (four hours by default). Signing policies adds tamper resistance but makes them intentionally hard to remove, including in recovery, so sign only after you have tested policy servicing, certificate lifecycle and offline recovery.",
           "Rollback: Remove-OSConfigDesiredConfiguration for the Enforce scenarios, restart if required, and confirm with citool that no WS2025 policy remains. Keep offline recovery steps for the case where a policy blocks boot-critical code."],
    "pit": ["Poorly designed policies can block legitimate applications, updates, scripts, drivers or boot-critical components and cause a severe outage. Test application updates, not only the installed state.",
            "Allowlists need an owner. Frequently changing software (build agents, patched line-of-business apps) creates continuous policy work, and approved tools can still be misused, so App Control complements, not replaces, ASR and EDR.",
            "The post mentions a community GUI tool for policy creation. Treat any third-party tooling as code you are about to allow and review it like any other."],
    "code": [("Audit mode with Microsoft's default policy and blocklist", r"""Set-OSConfigDesiredConfiguration -Scenario AppControl\WS2025\DefaultPolicy\Audit -Default
Set-OSConfigDesiredConfiguration -Scenario AppControl\WS2025\AppBlockList\Audit -Default

citool -lp | findstr /I "WS2025"       # audit: BlockUMCI_Microsoft_WS2025_Audit and AllowMicrosoft_WS2025_Audit

# 3076 = would have been blocked (audit); 3077 = blocked (enforced); 3089 = signature details
Get-WinEvent -FilterHashtable @{ LogName='Microsoft-Windows-CodeIntegrity/Operational'; Id=3076 } -MaxEvents 200 |
  Select-Object TimeCreated, Id, Message"""),
             ("Supplemental policy, enforcement and removal", r"""# After building the supplemental policy XML with the App Control Wizard (see Microsoft's article for the full ID/version steps)
Set-OSConfigDesiredConfiguration -Scenario AppControl -Name Policies -Value $policyPath

# Enforce in rings
Set-OSConfigDesiredConfiguration -Scenario AppControl\WS2025\DefaultPolicy\Enforce -Default
Set-OSConfigDesiredConfiguration -Scenario AppControl\WS2025\AppBlockList\Enforce -Default

# Policies that are in effect
(Get-OSConfigDesiredConfiguration -Scenario AppControl).Value.PSObject.Properties |
  ForEach-Object { $_.Value.PolicyInfo } | Where-Object { $_.IsEffective -eq $true }

# Rollback
Remove-OSConfigDesiredConfiguration -Scenario AppControl\WS2025\DefaultPolicy\Enforce
Remove-OSConfigDesiredConfiguration -Scenario AppControl\WS2025\AppBlockList\Enforce""")],
    "rec": [], "src": S("blog", "osc_ac", "ac_events", "ac_audit"), "marker": "official"},
  ]},

 {"id": "priv", "title": "Layer 3 – Limit privileged access", "time": "3–5 weeks", "deep": True,
  "goal": "Administrators use separate, constrained identities; local admin and service credentials are unique and managed; credentials in memory are isolated; and legacy authentication is on a retirement schedule.",
  "steps": [
   {"t": "Separate daily and admin accounts, with JEA or time-limited elevation",
    "check": "No person uses one account for daily work and administration, standing membership of powerful groups is minimal and reviewed, routine tasks run through JEA or time-limited elevation, and emergency accounts are separate and monitored",
    "do": ["Protects against: phishing and token or password theft that lands on an admin account, malicious insiders, vulnerable admin tools, and privilege escalation from lower-trust devices.",
           "Give administrators standard accounts for routine work and separate privileged accounts for administration. Minimise membership of local Administrators, Domain Admins, Enterprise Admins and other powerful groups, review it regularly, and prevent high-privilege identities from signing in to lower-trust servers and workstations. The tiered model in our companion guide shows how to enforce the sign-in boundary.",
           "Delegate tasks instead of rights: Just Enough Administration endpoints run as a virtual account or a group managed service account and expose only named commands. Windows Admin Center role-based access control and time-limited elevation (Microsoft Entra PIM for Entra roles; the AD Privileged Access Management feature gives time-bound group membership on Windows Server 2016 or later) cover the rest.",
           "Keep separately protected emergency accounts for identity-service outages, and monitor their use.",
           "Rollback: Unregister-PSSessionConfiguration removes a JEA endpoint (new sessions stop immediately). Restore a removed group membership from the change record, and keep the previous role-capability file until the new one has passed a duty test."],
    "pit": ["Overly narrow JEA roles slow incident response. Test each role against real duties, including troubleshooting, and document how to escalate.",
            "A second account with the same password pattern or the same sign-in locations is not separation. Enforce the sign-in restrictions, not just the naming convention.",
            "Role design, approval flows and reviews are ongoing engineering. Budget for them."],
    "code": [("Review who has power and what a JEA role can do", r"""Get-LocalGroupMember -Group 'Administrators'
Get-ADGroupMember -Identity 'Domain Admins' -Recursive | Select-Object Name, SamAccountName, objectClass

Get-PSSessionConfiguration | Select-Object Name, Permission
Get-PSSessionCapability -ConfigurationName <JeaEndpoint> -Username '<DOMAIN\user>'   # what that user can run in the endpoint

# Rollback: remove the endpoint
Unregister-PSSessionConfiguration -Name <JeaEndpoint>""")],
    "rec": [], "guides": ["tiered-windows-ad-hardening"], "src": S("blog", "jea", "jea_reg", "jea_cap", "wac_ua", "pam", "pim"), "marker": "official"},
   {"t": "Windows LAPS: unique, rotated local administrator passwords with restricted, audited retrieval",
    "check": "Every server has policy-managed local admin password rotation, retrieval rights sit with a small approved group, retrieval is audited, and a test recovery worked",
    "do": ["Protects against: password reuse, pass-the-hash with a shared local admin credential, credential dumping and broad lateral movement from one compromised local account.",
           "Backup destination depends on join state: AD-only devices back up to AD only, Entra-only devices to Entra ID only, and hybrid-joined devices to either one but not both. Configure length, complexity, age, history and post-authentication actions by policy or the OSConfig LAPS scenario (LAPS/WindowsServer/2025/MemberServer, member servers only). On domain controllers, use LAPS for the Directory Services Restore Mode password where appropriate.",
           "Workgroup servers: LAPS for Azure Arc is documented by Microsoft as a preview feature, so evaluate the support implications before adopting it.",
           "Directory work for AD: Update-LapsADSchema once per forest, Set-LapsADComputerSelfPermission on the computer OU, Set-LapsADReadPasswordPermission for the small retrieval group, and Set-LapsADAuditing so reads of the password attributes are audited. Retrieval itself is Get-LapsADPassword.",
           "Rollback: remove the policy or the OSConfig scenario, then immediately confirm what the local administrator password is and replace it through your own process. Do not assume the last managed value is documented anywhere other than the directory."],
    "pit": ["Overly broad read permission turns the directory into a new privileged credential store. Audit retrieval and review the group.",
            "Scripts and applications that rely on a fixed local password fail, and rotation can disrupt active sessions or automation. Use post-authentication actions deliberately.",
            "The member server and workgroup baselines force a local admin password change. Coordinate that with LAPS so the two do not fight each other."],
    "code": [("Verify on the server and in the directory", r"""Invoke-LapsPolicyProcessing           # process policy now instead of waiting
Get-LapsDiagnostics                   # collects logs and tracing for troubleshooting

# 10018 = AD password updated, 10029 = Entra ID password updated, 10020 = local account updated, 10031 = external password change blocked
Get-WinEvent -FilterHashtable @{ LogName='Microsoft-Windows-LAPS/Operational'; Id=10018,10029,10020,10031 } -MaxEvents 20 |
  Select-Object TimeCreated, Id, Message"""),
             ("Directory permissions and auditing (Windows Server AD)", r"""Update-LapsADSchema                                   # one-time, forest-wide
Set-LapsADComputerSelfPermission -Identity '<ServerOU>'
Set-LapsADReadPasswordPermission -Identity '<ServerOU>' -AllowedPrincipals @('<DOMAIN\LapsPasswordReaders>')
Find-LapsADExtendedRights -Identity '<ServerOU>'      # who currently holds the extended rights
Set-LapsADAuditing -Identity '<ServerOU>' -AuditedPrincipals '<principal or group to audit>' -AuditType Success

Get-LapsADPassword -Identity '<ServerName>' -AsPlainText    # retrieval: restricted and audited
Reset-LapsPassword                                          # force rotation on the local machine""")],
    "rec": [], "src": S("blog", "laps", "laps_ad", "laps_evt", "laps_ps", "laps_aud", "laps_diag", "laps_arc", "osc_base"), "marker": "official"},
   {"t": "Managed service accounts: gMSA for services, dMSA for supported migrations",
    "check": "Every service account that can be a gMSA is one, password-retrieval scope is limited to the hosts that run the service, and any dMSA migration has a recorded start date, rollback and a Windows Server 2025 domain controller",
    "do": ["Protects against: stolen, reused, weak or script-embedded service passwords, and kerberoasting of long-lived service credentials. A gMSA's password is managed by AD; a dMSA goes further and binds authentication to machine identity, with randomised keys held by the DC and the original account's password disabled.",
           "gMSA prerequisites include a KDS root key in the domain. Limit the hosts that may retrieve each password to the security group of the hosts that run the service, assign only the logon rights, permissions and SPNs it needs, prohibit interactive sign-in, do not nest service accounts in privileged groups, and remove obsolete ones.",
           "dMSA requires a discoverable Windows Server 2025 domain controller. You cannot migrate a managed service account or a gMSA to a dMSA, only a traditional service account. Learn advises waiting at least two ticket lifetimes (14 days) after the security descriptor change before completing, and keeping a service in the start state for four ticket lifetimes (28 days). Every machine that uses the account must support dMSA before you complete the migration.",
           "Rollback: Undo-ADServiceAccountMigration reverses the migration steps; Reset-ADServiceAccountMigration returns the account to an inactive or unlinked state. Never delete the original service account when you complete the migration, because you may need to revert.",
           "Defensive note: CVE-2025-53779 (Kerberos elevation of privilege, fixed in August 2025 updates) shows that write access to dMSA attributes is a privilege boundary. Install current updates on all domain controllers and review who can create or modify dMSA objects and their link attributes."],
    "pit": ["Not every application, installer or cross-platform workload supports managed accounts. Migration can involve SPN, delegation, permission and cluster changes.",
            "Unconstrained delegation stops working after a dMSA migration if the old account used it. Find that before you complete.",
            "The dMSA event log (Microsoft-Windows-Security-Kerberos/Operational, events 307 to 309) is disabled by default. Enable it for the migration window."],
    "code": [("gMSA: create, install on a host, test", r"""Get-KdsRootKey                                  # a KDS root key must exist
New-ADServiceAccount -Name <gMSAName> -DNSHostName <gMSAName>.<domain> -PrincipalsAllowedToRetrieveManagedPassword <HostGroup>
Install-ADServiceAccount -Identity <gMSAName>   # on the host that runs the service
Test-ADServiceAccount -Identity <gMSAName>      # True = this host can retrieve the password
Get-ADServiceAccount -Identity <gMSAName> -Properties PrincipalsAllowedToRetrieveManagedPassword"""),
             ("dMSA migration lifecycle (Windows Server 2025 DC)", r"""Start-ADServiceAccountMigration    -Identity <dMSAName> -SupersededAccount '<DN of old service account>'
Get-ADServiceAccount -Identity <dMSAName> -Properties 'msDS-DelegatedMSAState'    # 1 = migration started, 2 = completed
Complete-ADServiceAccountMigration -Identity <dMSAName> -SupersededAccount '<DN of old service account>'

# Rollback options
Undo-ADServiceAccountMigration  -Identity <dMSAName> -SupersededAccount '<DN of old service account>'
Reset-ADServiceAccountMigration -Identity <dMSAName> -SupersededAccount '<DN of old service account>'""")],
    "rec": [], "guides": ["tiered-windows-ad-hardening"], "src": S("blog", "gmsa", "dmsa", "dmsa_set", "cve53779"), "marker": "official"},
   {"t": "Credential Guard, LSA protection, Kerberos AES and an NTLM audit before any phase-out",
    "check": "Credential Guard and LSA protection are verified as running where supported, NTLM clients and services are inventoried from audit events, every NTLM exception has an owner and date, and service accounts that need RC4 are explicit exceptions",
    "do": ["Protects against: credential theft from memory, pass-the-hash and pass-the-ticket, NTLM relay, downgrade attacks and cracking of obsolete password material.",
           "Credential Guard is on by default in Windows Server 2025 on domain-joined, non-domain-controller systems that meet the hardware requirements, but verify it, and enforce centrally where required. Microsoft does not recommend enabling it on domain controllers and does not support it on Exchange Server. LSA protection (RunAsPPL) has an audit mode: set AuditLevel 8 under the Image File Execution Options key for LSASS.exe and look for events 3065 and 3066 before enforcing.",
           "Use Negotiate with Kerberos and AES. For accounts without an explicit msDS-SupportedEncryptionTypes value, the KDC default moved to AES-SHA1 (0x18) with the April 2026 updates. Microsoft's KB for CVE-2026-20833 says updates from July 2026 remove support for the RC4DefaultDisablementPhase rollback value, so the supported way to keep RC4 for a service is to set it explicitly in that account's bitmask as a documented exception. Monitor KDCSVC events 201 to 209 in the System log of DCs.",
           "NTLM: NTLMv1 is removed in Windows Server 2025. For NTLMv2, enable auditing first. The enhanced events are 4020 and 4021 (outbound, client) and 4022 and 4023 (inbound, server) in Microsoft-Windows-NTLM/Operational. The Restrict NTLM audit policies produce events 8001 to 8004. Retire dependencies in stages and give every remaining NTLMv2 exception an owner and an end date.",
           "Rollback: for NTLM restrictions go back to audit mode or add a named server exception. For Credential Guard, remember the UEFI-lock option needs a documented removal procedure (choose 'enabled without lock' if you want to turn it off remotely). For RC4, never re-enable it domain-wide; add it per account."],
    "pit": ["VBS-based credential protection needs compatible hardware and drivers and has workload-dependent compatibility and performance effects. Microsoft lists applications that require Kerberos unconstrained delegation, DES, TGT extraction or NTLMv1 as ones that break under Credential Guard, so test them first.",
            "Disabling NTLM without complete audit data causes widespread authentication failures. An audit run that does not include month-end or quarterly jobs is not complete.",
            "Third-party appliances or older line-of-business apps that cannot do Kerberos or AES are the usual long-lived exceptions. Track them, do not weaken the domain for them."],
    "code": [("Verify Credential Guard and LSA protection", r"""# 1 in the result = Credential Guard running, 2 = memory integrity running
(Get-CimInstance -ClassName Win32_DeviceGuard -Namespace root\Microsoft\Windows\DeviceGuard).SecurityServicesRunning

# WinInit event 12: 'LSASS.exe was started as a protected process with level: 4'
Get-WinEvent -FilterHashtable @{ LogName='System'; Id=12 } -MaxEvents 20 | Where-Object { $_.ProviderName -match 'wininit' } | Select-Object TimeCreated, Message

Get-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Control\Lsa' -Name RunAsPPL -ErrorAction SilentlyContinue   # 1 = with UEFI variable, 2 = without"""),
             ("NTLM audit events and Kerberos encryption types", r"""Get-WinEvent -FilterHashtable @{ LogName='Microsoft-Windows-NTLM/Operational'; Id=4020,4021,4022,4023 } -MaxEvents 200 |
  Select-Object TimeCreated, Id, Message

# Service accounts: explicit encryption types (blank = KDC default applies)
Get-ADUser -Filter 'ServicePrincipalName -like "*"' -Properties ServicePrincipalName, 'msDS-SupportedEncryptionTypes' |
  Select-Object SamAccountName, 'msDS-SupportedEncryptionTypes'

# On a domain controller: KDCSVC audit events
Get-WinEvent -FilterHashtable @{ LogName='System'; Id=201..209 } -MaxEvents 200 | Where-Object { $_.ProviderName -match 'kdc' } | Select-Object TimeCreated, Id, Message""")],
    "rec": ["ntlm-signing-phase2-readiness"], "guides": ["tiered-windows-ad-hardening"], "src": S("blog", "cg", "cg_cfg", "hvci", "lsa", "kb_rc4", "kerb_enc", "ntlm_kb", "ntlm_evt", "ntlm_in"), "marker": "official"},
  ]},

 {"id": "net", "title": "Layer 4 – Restrict network access", "time": "2–4 weeks", "deep": False,
  "goal": "Only the ports, services and sources the role needs can reach the server, remote administration is brokered and multi-factor protected, and SMB is signed, current and scoped.",
  "steps": [
   {"t": "Windows Defender Firewall on every profile, with role-scoped allow rules",
    "check": "The firewall is enabled on Domain, Private and Public, unsolicited inbound is blocked by default, every allow rule is scoped by program or service, port, remote address and profile, and local rule merging is a deliberate decision",
    "do": ["Protects against: service exploitation, scanning, lateral movement, remote administration abuse, command-and-control traffic and accidentally published listeners, even when upstream network controls are missing or bypassed.",
           "Enable all three profiles, keep the default block on inbound, and create only rules the role profile justifies. Scope by program or service, protocol, local port, remote address, interface and profile, rather than broad port or any-source exceptions. Decide per profile whether locally created rules may merge with centrally deployed ones, and verify the effective policy on a representative server.",
           "Log dropped packets and successful connections where operationally appropriate (the default log is %windir%\\system32\\logfiles\\firewall\\pfirewall.log with a 4,096 KB default size, so size it for your volume and forward it), monitor policy changes and review stale rules. On high-value servers consider explicit outbound restrictions to a short list of update, identity, management and application endpoints.",
           "Rollback: disable or remove the one rule or policy change that broke traffic (Disable-NetFirewallRule, or revert the Group Policy object). Do not turn the profile off as a rollback; that removes the control for every service on the host."],
    "pit": ["Wrong rules interrupt application, cluster, domain, backup and management traffic and are hard to diagnose. Test each of those flows in the pilot, including failover.",
            "Detailed logging uses disk and CPU, and outbound restriction needs ongoing maintenance as service endpoints change. Do not enable it without an owner.",
            "A rule that looks scoped in the GUI can be any-source in the effective policy. Check the active store, not just the policy object you edited."],
    "code": [("Profiles, effective allow rules and any-source exposure", r"""Get-NetFirewallProfile -All |
  Format-Table Name, Enabled, DefaultInboundAction, DefaultOutboundAction, AllowLocalFirewallRules, LogAllowed, LogBlocked, LogFileName, LogMaxSizeKilobytes -AutoSize

# Enabled inbound allow rules that accept any remote address (candidates for scoping)
Get-NetFirewallRule -PolicyStore ActiveStore -Direction Inbound -Action Allow -Enabled True | ForEach-Object {
    $a = $_ | Get-NetFirewallAddressFilter; $p = $_ | Get-NetFirewallPortFilter
    [pscustomobject]@{ Rule=$_.DisplayName; Profile=$_.Profile; Protocol=$p.Protocol; LocalPort=($p.LocalPort -join ','); RemoteAddress=($a.RemoteAddress -join ',') }
  } | Where-Object RemoteAddress -eq 'Any' | Sort-Object LocalPort | Format-Table -AutoSize"""),
             ("Enforce the baseline settings and logging", r"""Set-NetFirewallProfile -Profile Domain,Private,Public -Enabled True -DefaultInboundAction Block
Set-NetFirewallProfile -Profile Domain,Private,Public -LogBlocked True -LogAllowed True -LogMaxSizeKilobytes 16384
# Rollback of a single bad rule
Disable-NetFirewallRule -DisplayName '<Rule display name>'""")],
    "rec": [], "src": S("blog", "osc_base", "fw_prof", "fw_rule", "fw_port", "fw_rec", "fw_log"), "marker": "official"},
   {"t": "Remote Desktop off when unused, otherwise VPN or RD Gateway with MFA and NLA",
    "check": "RDP is off on servers that do not need it, any remaining RDP sits behind a VPN or RD Gateway with MFA and NLA from restricted sources, and TCP 3389 is not reachable from the internet (verified from outside)",
    "do": ["Protects against: brute force, credential theft, session hijacking and exploitation of exposed remote-administration services.",
           "Turn RDP off where it is not required. Where it is, use a VPN or Remote Desktop Gateway with multifactor authentication (Microsoft documents an RD Gateway, NPS and Entra MFA design), require Network Level Authentication, restrict source networks and authorised groups, use trusted TLS certificates, set idle and disconnected-session limits, and disable clipboard, drive, printer and device redirection unless the need outweighs the data-transfer risk.",
           "Credential isolation: Remote Credential Guard works only for direct RDP to an AD-joined target with Kerberos, and is not supported through RD Gateway or RD Connection Broker. For helpdesk access to a host that may be compromised, Microsoft points to Restricted Admin mode instead. Do not store privileged credentials in the RDP client on ordinary admin workstations.",
           "Never publish TCP 3389 to the internet. Check from a vantage point outside your network, and check the edge firewall and any cloud security rules as well as the host.",
           "Rollback: restore access through the break-glass path from step 0.1 (console or out-of-band), then fix the gateway or MFA dependency. Keep the emergency path independent of the gateway and the MFA service."],
    "pit": ["Gateways, VPNs and MFA services add licence, infrastructure and support dependencies, and an outage blocks legitimate administration. That is why the emergency path matters.",
            "Redirection restrictions hit support workflows. The OSConfig baseline disables file copy and paste in RDP sessions; decide whether to carve out an exception for specific admin hosts.",
            "NLA and Remote Credential Guard have delegation and compatibility limits. Test them with the tools admins really use."],
    "code": [("Check whether RDP listens and NLA is required", r"""Get-NetTCPConnection -LocalPort 3389 -State Listen -ErrorAction SilentlyContinue    # no output = nothing listening on 3389

Get-CimInstance -Namespace root\cimv2\TerminalServices -ClassName Win32_TSGeneralSetting |
  Select-Object TerminalName, UserAuthenticationRequired, SecurityLayer"""),
             ("Inbound rules that publish 3389", r"""Get-NetFirewallPortFilter -Protocol TCP | Where-Object LocalPort -eq 3389 | Get-NetFirewallRule |
  Where-Object { $_.Enabled -eq 'True' -and $_.Direction -eq 'Inbound' } |
  Select-Object DisplayName, Profile, Action""")],
    "rec": [], "src": S("blog", "rcg", "rds_mfa", "tsgen", "osc_base", "netconn", "fw_port"), "marker": "official"},
   {"t": "SMB: remove SMBv1 and guest access, require signing, limit TCP 445, encrypt sensitive traffic",
    "check": "SMBv1 is absent, guest logons are off, inbound and outbound signing are required, TCP 445 is scoped to approved peers, and encryption is enabled where the data or the network path justifies it",
    "do": ["Protects against: protocol downgrade, relay and on-path tampering, brute-force authentication, guest access, data disclosure and exploitation of obsolete implementations such as SMBv1.",
           "Windows Server 2025 requires signing for all inbound and outbound SMB connections by default, includes an SMB authentication rate limiter (2-second delay after each failed NTLM or Local KDC Kerberos attempt) and does not install SMBv1 by default. Keep those defaults. Treat any relaxed signing for an incompatible third-party device as an isolated, documented, time-bound exception on that server only.",
           "Audit before enforcing encryption or signing for old clients: Set-SmbServerConfiguration has AuditSmb1Access (event 3000 in the Microsoft-Windows-SMBServer/Audit log for each SMBv1 attempt), AuditClientDoesNotSupportSigning, AuditClientDoesNotSupportEncryption and AuditInsecureGuestLogon.",
           "Restrict TCP 445 to approved clients and servers in the firewall, apply share and NTFS permissions by least privilege, enable access-based enumeration where appropriate and audit access to sensitive shares. Do not publish classic SMB to the internet; SMB over QUIC (TLS 1.3, UDP 443 by default) is Microsoft's option for untrusted networks.",
           "Rollback: relax one setting on the affected server (Set-SmbServerConfiguration -RequireSecuritySignature $false, or EncryptData back to $false) and record the exception. Re-enabling SMBv1 should not be a rollback option; fix or isolate the device."],
    "pit": ["Signing and encryption cost CPU and can reduce throughput or raise latency on demanding file workloads. Pilot with high-throughput jobs and older clients.",
            "Storage appliances, scanners and some third-party clients do not support modern SMB requirements. Find them with the audit settings, not with a Monday-morning outage.",
            "Over-restricting port 445 or permissions can break Group Policy, administration or backup. Test those paths."],
    "code": [("Current state", r"""Get-SmbServerConfiguration |
  Select-Object EnableSMB1Protocol, RequireSecuritySignature, EnableSecuritySignature, EncryptData, RejectUnencryptedAccess,
                AuditSmb1Access, AuditClientDoesNotSupportSigning, AuditClientDoesNotSupportEncryption, AuditInsecureGuestLogon, InvalidAuthenticationDelayTimeInMs
Get-SmbClientConfiguration | Select-Object RequireSecuritySignature, EnableInsecureGuestLogons

# Rules that expose TCP 445 and the sources they allow
Get-NetFirewallPortFilter -Protocol TCP | Where-Object LocalPort -eq 445 | Get-NetFirewallRule |
  Where-Object { $_.Enabled -eq 'True' -and $_.Direction -eq 'Inbound' } |
  ForEach-Object { [pscustomobject]@{ Rule=$_.DisplayName; Profile=$_.Profile; Remote=(($_ | Get-NetFirewallAddressFilter).RemoteAddress -join ',') } }"""),
             ("Enforce and audit (server side)", r"""Set-SmbServerConfiguration -EnableSMB1Protocol $false -Force
Set-SmbServerConfiguration -AuditSmb1Access $true -AuditClientDoesNotSupportSigning $true -AuditClientDoesNotSupportEncryption $true -Force
Get-WinEvent -LogName 'Microsoft-Windows-SMBServer/Audit' -MaxEvents 50 | Select-Object TimeCreated, Id, Message

# Encrypt all shares on this server (clients without SMB encryption support will fail)
Set-SmbServerConfiguration -EncryptData $true -Force""")],
    "rec": [], "src": S("blog", "smb_hard", "smb_sign", "smb1", "smb_guest", "smb_set", "smb_sec", "fw_port"), "marker": "official"},
  ]},

 {"id": "weak", "title": "Layer 5 – Find and fix weaknesses", "time": "3–6 weeks", "deep": True,
  "goal": "Patching is driven by risk and confirmed, auditing captures what an investigation needs, and alerts leave the host so an intruder cannot erase the evidence.",
  "steps": [
   {"t": "Patch by risk: prioritise, deploy in rings and confirm each fix",
    "check": "There is an inventory of OS, application, driver, firmware and agent versions, remediation deadlines by exposure, a ring plan with rollback, and evidence that each fix removed the vulnerability",
    "do": ["Protects against: remote-code execution, privilege escalation, ransomware, vulnerable drivers and compromised third-party components that attackers exploit soon after disclosure.",
           "Azure Update Manager assesses and orchestrates updates for Azure VMs and Azure Arc-enabled servers; Microsoft Defender Vulnerability Management (or an equivalent) discovers exposures, prioritises by exploitability and business impact and lets you verify the fix. Patching Windows while internet-facing applications, drivers or firmware stay old is not hardening.",
           "Define remediation deadlines by exposure and exploitation status, allow out-of-band security updates, schedule coordinated reboots, monitor pending restarts, and keep a documented exception path for temporary deferrals. WSUS remains available, but Microsoft lists it as no longer actively developed, so treat it as a legacy option for new designs.",
           "Update Manager writes assessment and installation results to Azure Resource Graph (tables patchassessmentresources and patchinstallationresources, retained 30 days), including a rebootPending flag. Use it for fleet-wide evidence.",
           "Rollback: per ring, restore from the checkpoint or backup taken before the ring, stop later rings and record the update as an exception with an owner. Our weekend-waves guide shows a ring design for Arc servers."],
    "pit": ["Updates bring reboots, driver regressions and performance changes. A rollout without a ring that mirrors production hides all three.",
            "Scanners and agents cost CPU and memory and produce false positives. Plan the maintenance window and a risk-based deferral process.",
            "Confirming that an update installed is not confirming that the vulnerability is gone. Use the vulnerability platform's recheck, or an equivalent test, for each fix."],
    "code": [("On the server: what is installed, how recently", r"""Get-HotFix | Sort-Object InstalledOn -Descending | Select-Object -First 10 HotFixID, Description, InstalledOn
# Compare the result with the update record of your ring, not with a calendar date"""),
             ("Fleet view in Azure Resource Graph (assessment summaries per machine)", r"""patchassessmentresources
| where type endswith 'patchassessmentresults'
| project id, rebootPending = tostring(properties.rebootPending), properties
| take 50""")],
    "rec": [], "guides": ["azure-update-manager-enterprise-patching", "arc-update-manager-weekend-waves"], "src": S("blog", "aum", "aum_arg", "mdvm", "depr", "hotfix"), "marker": "official"},
   {"t": "Advanced auditing, command-line and PowerShell logging, protected local logs",
    "check": "Advanced audit policy covers sign-ins, privilege and group changes, process creation with command line and policy changes, PowerShell script block logging is on, log sizes match measured volume, and clearing or editing logs is restricted and alerted",
    "do": ["Protects against: unseen brute force, credential misuse, privilege escalation, persistence, defence evasion and tampering with configuration or logs. Auditing does not prevent anything; it makes the other layers testable.",
           "Apply advanced audit policy through OSConfig or Group Policy: logon and credential validation, account and group management, sensitive privilege use, process creation with command line, policy changes, removable storage, file shares and firewall activity as the role requires. Microsoft's baseline captures Success and Failure for nearly all subcategories, forces per-subcategory settings and sizes the Security log to at least 192 MB.",
           "Command lines in event 4688 are enabled by the policy 'Include command line in process creation events'. For PowerShell enable the 'Turn on PowerShell Script Block Logging' policy (events 4104 in Microsoft-Windows-PowerShell/Operational), and use protected event logging where logged content can contain secrets. Synchronise time to a trusted source.",
           "Restrict who can read, clear or modify logs: each log's access is controlled by a security descriptor, set through the Event Log Service policy 'Configure log access' (or the CustomSD registry value). For the Security log only Read and Clear can be changed. Alert on event 1102 (audit log cleared) and 4719 (audit policy changed).",
           "Rollback: revert the audit policy through the owning authority. If volume is the problem, filter by subcategory and by server role instead of switching auditing off, and resize the logs from measured rates."],
    "pit": ["Detailed auditing generates volume and noise. Measure during a representative pilot before sizing logs and forwarding.",
            "Command-line and PowerShell logs can contain credentials. Treat the log store as sensitive, and consider protected event logging.",
            "Undersized logs overwrite evidence. Local logs are not the record of truth; step 5.3 moves a copy off the host."],
    "code": [("Audit policy, log sizes and recent high-signal events", r"""auditpol /get /category:*
auditpol /get /subcategory:"Process Creation"

Get-WinEvent -ListLog Security, 'Microsoft-Windows-PowerShell/Operational' |
  Select-Object LogName, IsEnabled, LogMode, MaximumSizeInBytes, RecordCount

# 1102 = audit log cleared, 4719 = audit policy changed
Get-WinEvent -FilterHashtable @{ LogName='Security'; Id=1102,4719 } -MaxEvents 20 -ErrorAction SilentlyContinue | Select-Object TimeCreated, Id, Message

# 4104 = script block logging (protected events need the decryption certificate)
Get-WinEvent -FilterHashtable @{ LogName='Microsoft-Windows-PowerShell/Operational'; Id=4104 } -MaxEvents 5 -ErrorAction SilentlyContinue | Select-Object TimeCreated, Message""")],
    "rec": [], "src": S("blog", "osc_base", "auditpol", "cmdline", "ps_gpo", "ps_log", "ev_sec", "ev1102", "appl"), "marker": "official"},
   {"t": "Centralised alerts: forward the evidence off the host and test the detections",
    "check": "Security, System, Defender, PowerShell, Code Integrity, Firewall and LAPS logs reach a protected collector or SIEM, alert rules exist for the listed activities, and each rule fired in a test",
    "do": ["Protects against: distributed attacks and an intruder erasing local evidence. Forwarding also shortens response time for credential attacks, lateral movement, persistence, defence evasion and destructive actions.",
           "Choose Windows Event Forwarding, Azure Monitor, Microsoft Defender, a SIEM such as Microsoft Sentinel, or a combination (the Sentinel Windows Security Events via AMA connector is the documented route for Security events). Define use cases and retention first, then channels. Include Security, System, Windows Defender, PowerShell, Code Integrity, Windows Firewall, Windows LAPS and role-specific logs.",
           "WEF minimum client steps: configure the collector URI, start WinRM, and add the Network Service account to the Event Log Readers group so it can read secured channels such as Security.",
           "Alert on: repeated authentication failures, new or changed administrators, unexpected service or scheduled-task creation, security-control changes, Defender detections, App Control blocks, log clearing, unusual remote administration and backup deletion. Useful Windows event IDs from Microsoft's list: 1102 (audit log cleared), 4719 (audit policy changed), 4672 (special privileges assigned), 4697 (service installed), 4698 (scheduled task created), 4728, 4732 and 4756 (group membership changes).",
           "Test every rule once on a lab or pilot server: for example clear a test log, or add and remove a test account in a local group, and confirm the alert reaches the right queue. Restrict access to the collectors and retention systems so a compromised server cannot reach its own evidence.",
           "Rollback: remove or disable the subscription or rule, not the local auditing. Keep local logging unchanged while the pipeline is repaired."],
    "pit": ["Collection without alert rules is storage, not monitoring. Collector failures are silent visibility gaps; alert on missing heartbeat from servers, not only on events.",
            "Central stores concentrate sensitive operational data. Lock down access and retention as strictly as the servers.",
            "Ingestion, bandwidth and licence costs grow with verbosity. Tie channel and level to a use case."],
    "code": [("Confirm a test event arrived locally and prove the pipeline end to end", r"""# On the lab/pilot server only: generate an event that your rule must catch (group membership change = 4732)
Add-LocalGroupMember -Group 'Administrators' -Member '<TestAccount>'
Remove-LocalGroupMember -Group 'Administrators' -Member '<TestAccount>'
Get-WinEvent -FilterHashtable @{ LogName='Security'; Id=4732 } -MaxEvents 3 | Select-Object TimeCreated, Id, Message
# Then confirm the same event and your alert in the collector or SIEM within your target latency.""")],
    "rec": [], "src": S("blog", "wef", "sentinel", "appl", "ev1102"), "marker": "official"},
  ]},

 {"id": "data", "title": "Layer 6 – Protect and restore data", "time": "3–5 weeks", "deep": True,
  "goal": "Data in transit and at rest is protected with managed keys and certificates, and recovery is proven from copies an attacker with domain credentials cannot delete.",
  "steps": [
   {"t": "TLS 1.2 or newer (prefer 1.3), protected private keys and automated certificate renewal",
    "check": "An external scan confirms TLS 1.0 and 1.1 are off on each listener, certificates come from a trusted CA with monitored expiry and automated renewal, and private-key access is reviewed",
    "do": ["Protects against: eavesdropping, man-in-the-middle, downgrade, weak-crypto attacks and impersonation with invalid or compromised certificates.",
           "Require TLS 1.2 or later and prefer 1.3 where the stack supports it (TLS 1.3 in Schannel starts with Windows Server 2022). Microsoft's TLS 1.0 and 1.1 deprecation article says they are disabled by default in the Windows Server preview releases from 2024 and later, and the OSConfig baseline sets a TLS 1.2 minimum, but see the pitfall below: confirm the effective state on each host instead of trusting the default.",
           "Disable weak protocols and cipher suites through a tested baseline, not ad hoc registry edits. Inventory old agents, middleware and appliances first so they can be upgraded rather than becoming permanent exceptions.",
           "Use certificates from a trusted public or enterprise CA, restrict access to private keys, choose appropriate key sizes and algorithms, alert on expiry and automate enrolment and renewal. After a dependency review remove expired, untrusted and orphaned certificates from the stores.",
           "Rollback: Microsoft documents DWORD values under HKLM\\SYSTEM\\CurrentControlSet\\Control\\SecurityProviders\\SCHANNEL\\Protocols\\TLS 1.0 and TLS 1.1 (Client or Server, value Enabled) to re-enable them, and deleting those values reverts. Use it per server, with an owner and an end date, never as a fleet default."],
    "pit": ["Microsoft's protocol-support table on Learn still lists Windows Server 2025 as Enabled for TLS 1.0 and 1.1 while the deprecation article and the source post say they are off by default. The documentation disagrees with itself, so scan the real listeners.",
            "Legacy clients, monitoring agents, middleware and network appliances break when old protocols or ciphers go. Expired or wrongly deployed certificates cause full outages, so monitor expiry before you tighten anything.",
            "Registry-based protocol changes are not validated by Windows and are easy to get wrong. Prefer the baseline or Group Policy."],
    "code": [("Local view: Schannel overrides, cipher suites and certificate expiry", r"""# Missing keys mean the Windows defaults apply
Get-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Control\SecurityProviders\SCHANNEL\Protocols\TLS 1.0\Server' -ErrorAction SilentlyContinue
Get-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Control\SecurityProviders\SCHANNEL\Protocols\TLS 1.1\Server' -ErrorAction SilentlyContinue

Get-TlsCipherSuite | Select-Object Name

Get-ChildItem Cert:\LocalMachine\My |
  Select-Object Subject, NotAfter, HasPrivateKey, Thumbprint | Sort-Object NotAfter"""),
             ("External view: scan your own listeners from another host", r"""# See the testssl.sh tool page on this site; run it from a separate host against servers you own
testssl.sh --protocols <server-fqdn>:443""")],
    "rec": [], "tools": ["testssl-sh"], "src": S("blog", "tls_dep", "tls_prot", "tls_reg", "tls_cs", "tlscs_cmd", "osc_base"), "marker": "official"},
   {"t": "BitLocker on OS and data volumes, with recovery keys escrowed and unlocking tested",
    "check": "OS and data volumes are encrypted with protectors that match the threat model, recovery passwords are escrowed before enforcement, access to them is limited and audited, and a recovery was tested on a representative system",
    "do": ["Protects against: data theft from lost or stolen servers, removed drives, decommissioned hardware, offline copies, offline password-reset attacks and booting another OS to read files.",
           "On Windows Server BitLocker is a feature that must be installed (restart required). Use TPM-backed protectors, add startup authentication only where the physical threat model justifies it, and use virtual TPMs and supported host or cloud protections for VMs.",
           "Escrow before you enforce: configure the recovery-information policy so BitLocker is not enabled until recovery information is stored (the Group Policy setting 'Do not enable BitLocker until recovery information is stored to AD DS' exists for OS and fixed drives), add a recovery password protector, back it up to AD DS or Microsoft Entra ID (Backup-BitLockerKeyProtector or BackuptoAAD-BitLockerKeyProtector with the protector ID in quotation marks and braces) and verify the backup before the pilot moves on. Limit who can read recovery keys, audit retrieval and include recovery in incident procedures.",
           "For firmware or boot-chain maintenance use an approved procedure that suspends protection (Suspend-BitLocker) and verifies that it resumes (Resume-BitLocker).",
           "Rollback: Suspend-BitLocker temporarily for planned changes. Permanent removal means decrypting the volume with Disable-BitLocker, which is slow and needs a documented approval. Recovery material that is lost can make data permanently inaccessible, so never remove the escrow before the volume is decrypted."],
    "pit": ["Firmware, TPM, boot or hardware changes can trigger recovery unexpectedly. A startup PIN conflicts with unattended reboot requirements, so choose protectors by the server's availability needs.",
            "Encryption adds some CPU and I/O overhead. Include it in the pilot's performance check for storage-heavy workloads.",
            "Enforcing without a tested recovery turns a confidentiality control into an availability risk."],
    "code": [("Install, enable, escrow and verify", r"""Install-WindowsFeature BitLocker -IncludeAllSubFeature -IncludeManagementTools -Restart

# With the policy 'Do not enable BitLocker until recovery information is stored to AD DS' in force, Enable-BitLocker only succeeds once the backup works.
Enable-BitLocker -MountPoint 'C:' -TpmProtector
Add-BitLockerKeyProtector -MountPoint 'C:' -RecoveryPasswordProtector
Get-BitLockerVolume -MountPoint 'C:' | Select-Object -ExpandProperty KeyProtector      # note the recovery protector ID

Backup-BitLockerKeyProtector -MountPoint $env:SystemDrive -KeyProtectorId '{<ProtectorId>}'      # to Active Directory
# BackuptoAAD-BitLockerKeyProtector -MountPoint $env:SystemDrive -KeyProtectorId '{<ProtectorId>}' # to Microsoft Entra ID

Get-BitLockerVolume | Select-Object MountPoint, VolumeType, VolumeStatus, ProtectionStatus, EncryptionPercentage, KeyProtector
manage-bde -status"""),
             ("Planned maintenance and rollback", r"""Suspend-BitLocker -MountPoint 'C:' -RebootCount 1
# ... firmware or boot-chain change, approved procedure ...
Resume-BitLocker -MountPoint 'C:'
Get-BitLockerVolume -MountPoint 'C:' | Select-Object ProtectionStatus""")],
    "rec": [], "src": S("blog", "bl_ops", "bl_rec", "bl_plan", "bl_cfg", "bl_srv", "bl_vol"), "marker": "official"},
   {"t": "Isolated, tested backups: offline or immutable copy, separate credentials, restore tests against RTO and RPO",
    "check": "Each server class has a defined RPO and RTO, one backup copy is offline or immutable and out of reach of server and domain admin credentials, backup administration uses separate identities, and restore tests produced dated evidence",
    "do": ["Protects against: ransomware, destructive administrators, compromised backup credentials, accidental deletion, hardware failure and attacks that remove both systems and recovery data. Hypervisor snapshots alone are not an adequate backup strategy.",
           "Keep multiple protected copies, including one that is offline, immutable or otherwise isolated from normal server and domain administrator credentials. Use separate backup administration identities, multifactor authorisation for destructive operations, encryption, soft delete or immutability, and alerts for policy changes or mass deletion.",
           "Back up application data and configuration, and system state or bare-metal data where the role needs it. Domain controllers, certificate authorities and other identity infrastructure need workload-aware recovery procedures, not just a restored disk; see the tiered-network guide for the AD side.",
           "Test file, application, system-state and full-server restores on a schedule, in an isolated network, and record the evidence against RTO and RPO. Application consistency counts, not only 'the files came back'.",
           "Rollback: keep the previous backup schedule and target until the new job has a verified restore. Changing retention or deleting old copies is a change that needs the same approval as production changes."],
    "pit": ["A backup is false confidence when it is incomplete, stale, infected or untested. Restore validation matters as much as the job.",
            "Immutable storage, long retention and restore exercises cost storage, network, licensing and staff time. Fund them before the incident, not after.",
            "Separating backup credentials slows routine work. That friction is the point; document the break-glass route."],
    "code": [("Windows Server Backup evidence (if you use it for system state)", r"""wbadmin get versions
Get-WBSummary | Format-List
# System state backup to a separate volume (example; adjust target and your approved tooling)
wbadmin start systemstatebackup -backupTarget:<VolumeLetter>:""")],
    "rec": [], "guides": ["tiered-windows-ad-hardening"], "src": S("blog", "wbver", "wbsum", "wbss"), "marker": "official"},
  ]},

 {"id": "rollout", "title": "Rollout: pilot, rings, verify on the server, track exceptions", "time": "ongoing; first role in 6–8 weeks", "deep": False,
  "goal": "Each control reaches production through a pilot and rings, is proven on the server itself, and any exception has an owner, a review date and a drift watch.",
  "steps": [
   {"t": "Pilot the workload: dependencies and emergency console access",
    "check": "A representative pilot server ran every layer in audit or test mode for a full business cycle, dependencies were recorded, and console recovery was exercised",
    "do": ["Pick a pilot server that runs the real workload, not an empty build. Apply layers in order and record, per control, what the audit or test mode showed (ASR 1122 events, App Control 3076 events, NTLM 4020 to 4023 events, SMB audit events, firewall drops).",
           "Run the full business cycle, including month-end and backup windows, before any control moves from audit to enforce.",
           "Exercise the emergency path from step 0.1 on the pilot: sign in on the console, restore a file and a system state, and prove you can reverse the riskiest control.",
           "Rollback: the pilot is the rollback test. If a control cannot be reversed on the pilot without a rebuild, redesign the rollout before it reaches ring 1."],
    "pit": ["A pilot without the real workload only proves the OS boots. Dependencies are in the application, the agents and the batch jobs.",
            "Skipping the business cycle is how an ASR rule or an NTLM restriction passes the pilot and fails on the first of the month."],
    "rec": [], "src": S("blog", "osc_base", "asr_evt", "ac_events", "ntlm_kb"), "marker": "official"},
   {"t": "Deploy in rings with restarts and a rollback per ring",
    "check": "A ring plan (pilot, early, broad, critical) with dates, restart windows and a documented rollback exists, and promotion between rings needs evidence from the previous ring",
    "do": ["Order the rings by blast radius, with domain controllers, certificate authorities and other identity servers last and with role-specific baselines. Applying or removing an OSConfig baseline requires a restart, so schedule it, and for Azure Arc servers use the OSConfig or Azure Policy machine configuration route you chose in step 0.1.",
           "Promote only on evidence: compliance output, event review and a service-owner sign-off. Hold the ring if a control produced unexplained failures.",
           "Keep the rollback commands from each step in the change record, tested on the pilot. Roll back per server or per ring, never by weakening the baseline for the whole estate.",
           "Rollback: stop the ring, apply the documented reverse step for the failing control (for example Remove-OSConfigDesiredConfiguration for the scenario, or the single-rule revert from the step), restart if needed and keep the exception on the register."],
    "pit": ["Different management authorities that touch the same setting cause conflicts and flipping values once drift control is on.",
            "Restarts and reboots during a ring need a maintenance window the service owner agreed to, with the console path available."],
    "rec": [], "guides": ["arc-update-manager-weekend-waves"], "src": S("blog", "osc_base", "osc_over"), "marker": "official"},
   {"t": "Verify on the server: evidence from the running host, not the assigned policy",
    "check": "For each server there is a dated evidence file showing the running state of platform security, Defender, firewall, SMB, BitLocker and the OSConfig scenario compliance",
    "do": ["Microsoft's own guidance for Secured-core is to record evidence of the hardware capabilities and the running protections rather than only the assigned policy. Apply the same rule to every layer.",
           "Run one read-only evidence script per server (below), save the output with the date and server name, and compare with the role profile. Anything that differs is either an exception or a defect.",
           "Evidence for controls that cannot be read from the host (external TLS scan, 3389 reachability from the internet, alert tests, restore tests) lives with the change record, linked from the server's file."],
    "pit": ["A green policy report with a failed VBS or Credential Guard state is a common finding. Check the running state.",
            "Evidence files contain configuration detail. Store them with the same care as the logs."],
    "code": [("Read-only evidence collection (extend with your role-specific checks)", r"""$out = [ordered]@{
  Computer        = $env:COMPUTERNAME
  Collected       = (Get-Date).ToString('s')
  Tpm             = (Get-Tpm | Select-Object TpmPresent, TpmReady)
  SecureBoot      = try { Confirm-SecureBootUEFI } catch { 'n/a' }
  DeviceGuard     = (Get-CimInstance -ClassName Win32_DeviceGuard -Namespace root\Microsoft\Windows\DeviceGuard | Select-Object SecurityServicesConfigured, SecurityServicesRunning)
  Defender        = (Get-MpComputerStatus | Select-Object AMRunningMode, RealTimeProtectionEnabled, IsTamperProtected, AntivirusSignatureLastUpdated)
  Firewall        = (Get-NetFirewallProfile -All | Select-Object Name, Enabled, DefaultInboundAction)
  Smb             = (Get-SmbServerConfiguration | Select-Object EnableSMB1Protocol, RequireSecuritySignature, EncryptData)
  BitLocker       = (Get-BitLockerVolume | Select-Object MountPoint, VolumeStatus, ProtectionStatus)
  AppControl      = (citool -lp | findstr /I "WS2025")
}
$out | ConvertTo-Json -Depth 4 | Set-Content -Path ".\evidence-$($env:COMPUTERNAME)-$(Get-Date -Format yyyyMMdd).json" """)],
    "rec": [], "tools": ["hardeningkitty"], "src": S("blog", "sc", "hvci", "mpstat", "bl_vol", "osc_ac"), "marker": "official"},
   {"t": "Track exceptions: owner, review date and drift",
    "check": "Every exception is in one register with owner, reason, compensating control, review date and the setting or rule it applies to, and the register is reviewed on a fixed schedule",
    "do": ["Record each approved deviation where it is applied: the OSConfig setting, the ASR exclusion, the App Control supplemental policy, the firewall rule, the SMB signing exception, the TLS re-enable, the NTLM or RC4 exception. The source post says to manage exceptions centrally rather than weakening the baseline broadly.",
           "Set a review date on each one and close it when the dependency is fixed. An exception with no owner or date is a permanent weakness with a paperwork alibi.",
           "Watch drift: OSConfig's drift control corrects deviations from the applied scenario, so exceptions must be entered through the owning authority to survive. Compare the register with the evidence files from step 7.3 every cycle.",
           "Rollback: expiring an exception is the rollback; the control returns to the baseline value on the review date unless the owner re-approves."],
    "pit": ["Exceptions that are only in an email thread are lost. Keep one register.",
            "Review dates without a calendar owner pass silently. Assign the review to a role, not a person who changes team."],
    "code": [("Register template (CSV columns)", r"""Server,Control,Setting_or_rule,Reason,Owner,Compensating_control,Approved_by,Approved_on,Review_by,Status""")],
    "rec": [], "src": S("blog", "osc_over", "osc_base"), "marker": "official"},
  ]},
]
