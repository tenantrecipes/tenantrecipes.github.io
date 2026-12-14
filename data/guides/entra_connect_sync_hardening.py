"""Technical guide DRAFT: Microsoft Entra Connect Sync and Cloud Sync hygiene: protect the sync server, its accounts and the tenant-side sync features.
Procedures were checked against Microsoft Learn (Entra Connect prerequisites and hardening, accounts and permissions, application-based authentication, AD DS Connector account permissions, sync service features, accidental deletes, version history and upgrade, Cloud Sync overview and accidental deletes) on 14 December 2026, linked per step; nothing was lab-tested.
Security content describes what is exposed and how to protect it; it never describes how to exploit anything.
Text in backticks renders as <code>. 'rec' = recipe ids, 'tools' = /tools/ ids, 'guides' = other guide slugs."""

SLUG = "entra-connect-sync-hardening"
TIER = "technical"
PUBLISHED = "2026-12-14"  # draft date; set real publish date on approval
VERIFIED = "2026-12-14"
TITLE = "Entra Connect and Cloud Sync hygiene: protect the sync server, its accounts and soft and hard matching"
SHORT = "Entra Connect sync hygiene"
DESC = ("Treat the Microsoft Entra Connect server as a control plane (Tier 0) asset, keep it on a supported 2.x version, move the Entra connector to application-based authentication, "
        "restrict the AD DS Connector account, clean up Directory Synchronization Accounts, block soft matching and hard-match takeover, and keep accidental-delete protection on in Connect Sync and Cloud Sync. "
        "Documentation verified; not lab-tested.")
BADGE = "documentation verified against Microsoft Learn; not lab-tested"
SRC_LABEL = "Primary sources"
TAGS = ("entra-connect", "cloud-sync", "hybrid-identity", "tier-0", "active-directory")
RELATED = ("tiered-windows-ad-hardening", "cloud-native-ad-decommission", "entra-pim-admin-roles-just-in-time")
HASHTAGS = ("EntraConnect", "HybridIdentity", "ActiveDirectory")
TIME_NOTE = ("Time estimates are our planning figures, not Microsoft numbers. Upgrades and permission changes should go through a staging server or a change window.")
CTA_FIRST = "Start with the server →"

NOTICE = {"title": "What is not verified",
          "text": ("Nothing on this page has been lab-tested by Tenant Recipes; procedures were checked against the linked Microsoft Learn pages on 14 December 2026. "
                   "Learn's hardening list says to disable hard match takeover, and the property BlockCloudObjectTakeoverThroughHardMatchEnabled is documented in the Microsoft Graph onPremisesDirectorySynchronizationFeature resource ('used to block cloud object takeover via source anchor hard match if enabled') and appears in the tenant feature list. The sync features page only shows a full update example for BlockSoftMatchEnabled; that the same Update-MgDirectoryOnPremiseSynchronization -Features pattern works for the hard-match flag is our inference from the Graph resource, so test it on a lab tenant first. "
                   "Learn also describes newer hard-match security enforcement in Entra ID; how it interacts with the takeover flag in your tenant is not something we verified. "
                   "Version support dates change with every release; read the version history page for your version. Cloud Sync is covered only for accidental-delete protection.")}

INTRO = [
    "Learn is direct about the risk: if an attacker gets control of the Microsoft Entra Connect server, they can manipulate users in Microsoft Entra ID, for example reset a user's password through sync. That is why Microsoft recommends hardening the server as a control plane (formerly Tier 0) asset, like a domain controller.",
    "Most sync servers were installed years ago with express settings and have not been looked at since. This guide checks the server, the accounts it uses on both sides, the tenant-wide sync features that decide whether a synced object can take over a cloud account, and the safety net against mass deletions.",
]

NAMING = ("Scope: Microsoft Entra Connect Sync 2.x and Microsoft Entra Cloud Sync for one or more AD forests. "
          "Tenant Recipes is not affiliated with Microsoft.")


def S(*keys):
    return [L[k] for k in keys]


H = "https://learn.microsoft.com/en-us/entra/identity/hybrid/"
L = {
    "prereq": ("Microsoft Entra Connect prerequisites (Harden your Microsoft Entra Connect server)", H + "connect/how-to-connect-install-prerequisites"),
    "accts": ("Microsoft Entra Connect: accounts and permissions", H + "connect/reference-connect-accounts-permissions"),
    "appauth": ("Authenticate to Microsoft Entra ID by using application identity", H + "connect/authenticate-application-id"),
    "perms": ("Configure AD DS Connector account permissions", H + "connect/how-to-connect-configure-ad-ds-connector-account"),
    "graphfeat": ("onPremisesDirectorySynchronizationFeature resource type (Microsoft Graph)", "https://learn.microsoft.com/en-us/graph/api/resources/onpremisesdirectorysynchronizationfeature"),
    "feat": ("Microsoft Entra Connect Sync service features (BlockSoftMatch and other tenant flags)", H + "connect/how-to-connect-syncservice-features"),
    "deletes": ("Prevent accidental deletes (Connect Sync)", H + "connect/how-to-connect-sync-feature-prevent-accidental-deletes"),
    "history": ("Microsoft Entra Connect: version release history and retirement", H + "connect/reference-connect-version-history"),
    "upgrade": ("Upgrade Microsoft Entra Connect (in-place and swing migration)", H + "connect/how-to-upgrade-previous-version"),
    "cs": ("What is Microsoft Entra Cloud Sync?", H + "cloud-sync/what-is-cloud-sync"),
    "csdel": ("Cloud Sync accidental delete prevention", H + "cloud-sync/how-to-accidental-deletes"),
}

PHASES = [
 {"id": "server", "title": "The server: Tier 0 and supported", "time": "1–2 days", "deep": False,
  "goal": "The sync server is administered like a domain controller, runs a supported 2.x version, and the Entra connector uses application-based authentication.",
  "steps": [
   {"t": "Harden the server as a control plane asset",
    "check": "Only a tightly controlled group can administer the server, admins use dedicated accounts from privileged access workstations, NTLM is denied, LAPS manages the local admin password, and MFA protects all privileged accounts",
    "do": ["Protects against: an attacker who reaches the sync server using it to change or take over cloud accounts.",
           "Learn's hardening list: harden as a control plane (Tier 0) asset; restrict admin access to domain administrators or other tightly controlled groups; dedicated accounts for privileged staff; deny NTLM to the server; unique local admin passwords with Windows LAPS; privileged access workstations; MFA for everyone with privileged access in Entra ID or AD.",
           "Learn's explanation for MFA: an attacker who controls the server could reset a user's password through sync, but MFA stops them from passing the second factor."],
    "pit": ["The members of ADSyncAdmins and local Administrators on the server are effectively Tier 0. Review them like Domain Admins."],
    "rec": [], "guides": ["tiered-windows-ad-hardening", "windows-laps-intune"], "src": S("prereq", "accts"), "marker": "official"},
   {"t": "Stay on a supported version and move to application-based authentication",
    "check": "The installed version is not past its end-of-support date on Learn's version history, and View or export current configuration shows an application (client) ID with certificate details",
    "do": ["Learn: all Connect Sync 1.x versions are unsupported and synchronization does not function. 2.x versions retire 12 months after a newer version is released (policy since 15 March 2023). New versions are only available from the Microsoft Entra Connect pane in the Entra admin center.",
           "Application-based authentication replaces the username and password of the Microsoft Entra Connector account with an application using the OAuth 2.0 client credential flow and a certificate. Learn lists version 2.5.3.0 or later for manual onboarding and 2.5.76.0 or later for automatic onboarding, at least Hybrid Identity Administrator, and highly recommends TPM 2.0 for the private key.",
           "For a risky upgrade or an OS change, Learn recommends a swing migration: upgrade a staging server, compare, then switch."],
    "pit": ["Learn warns that the Application Administrator role can add credentials to an application, including the Connect Sync application, and impersonate it. Treat that role as privileged too."],
    "rec": [], "src": S("history", "appauth", "upgrade"), "marker": "official"},
  ]},

 {"id": "accounts", "title": "The accounts on both sides", "time": "half a day", "deep": False,
  "goal": "The AD DS Connector account has only the permissions it needs, unused sync service accounts are removed, and the Hybrid Identity Administrator used at setup is no longer standing.",
  "steps": [
   {"t": "Restrict the AD DS Connector account and clean up cloud sync accounts",
    "check": "Set-ADSyncRestrictedPermissions has been applied to the AD DS Connector account, Directory Synchronization Accounts contains only accounts for existing sync servers, and the setup admin's role was lowered",
    "do": ["Find the AD DS Connector account with Get-ADSyncADConnectorAccount. Learn's ADSyncConfig module includes Set-ADSyncRestrictedPermissions, which sets the permissions on the connector account itself, and per-feature cmdlets such as Set-ADSyncPasswordHashSyncPermissions. Learn says modifying AdminSDHolder with -IncludeAdminSdHolders is not recommended.",
           "Each Connect server (including staging servers) has its own cloud service account in the Directory Synchronization Accounts role. Learn shows how to list them with Microsoft Graph PowerShell and remove unused ones; the tenant limit is 20.",
           "Learn: the Hybrid Identity Administrator role is not required after initial setup. Rather than deleting that account, lower its role (or make it eligible in PIM) so the wizard can be run again later."],
    "pit": ["Removing a Directory Synchronization Accounts member that a live or staging server still uses stops that server's sync. Match accounts to servers by name first."],
    "code": [("Read-only checks (Connect server and Microsoft Graph PowerShell)", r"""# On the Entra Connect server
Import-Module ADSync
Get-ADSyncADConnectorAccount
Get-ADSyncScheduler
# Microsoft Graph PowerShell: members of Directory Synchronization Accounts
Connect-MgGraph -Scopes 'Directory.Read.All'
$role = Get-MgDirectoryRole | Where-Object { $_.DisplayName -eq 'Directory Synchronization Accounts' }
Get-MgDirectoryRoleMember -DirectoryRoleId $role.Id |
  Select-Object Id, @{n='UPN';e={$_.AdditionalProperties.userPrincipalName}}""")],
    "rec": [], "guides": ["entra-pim-admin-roles-just-in-time"], "src": S("perms", "accts"), "marker": "official"},
  ]},

 {"id": "tenant", "title": "Tenant-side sync features and deletion safety", "time": "half a day", "deep": False,
  "goal": "Soft matching and hard-match takeover are blocked unless you are actively migrating, and both Connect Sync and Cloud Sync stop before mass deletions.",
  "steps": [
   {"t": "Block soft matching and hard-match takeover",
    "check": "Get-MgDirectoryOnPremiseSynchronization shows BlockSoftMatchEnabled True and BlockCloudObjectTakeoverThroughHardMatchEnabled True, with a documented procedure for temporarily turning them off during a planned migration",
    "do": ["Learn's hardening list: disable soft matching if you don't need it, and disable hard match takeover. Learn explains that once Connect takes over a cloud object, the AD object's values overwrite the cloud data, including the password hash if Password Hash Sync is on.",
           "BlockSoftMatch: Learn encourages customers to enable it and keep it enabled until soft matching is needed again, and to re-enable it after the matching is done. The example uses Update-MgDirectoryOnPremiseSynchronization with BlockSoftMatchEnabled = true.",
           "Hard match: the Graph resource describes BlockCloudObjectTakeoverThroughHardMatchEnabled as the flag that blocks cloud object takeover via source anchor hard match. Learn does not show an update example for it; the sync features page shows the pattern only for BlockSoftMatch (see the notice at the top).",
           "Read the current flags first with the read-only command below."],
    "pit": ["Learn: with BlockSoftMatch enabled, new hybrid-joined devices can get an InvalidSoftMatch error when the synced computer object is merged with the device registered in the cloud. Plan device joins around it or turn the block off temporarily."],
    "code": [("Read the tenant sync feature flags (read-only, Microsoft Graph PowerShell)", r"""Connect-MgGraph -Scopes 'OnPremDirectorySynchronization.Read.All'
Get-MgDirectoryOnPremiseSynchronization | Select-Object -ExpandProperty Features |
  Format-List BlockSoftMatchEnabled, BlockCloudObjectTakeoverThroughHardMatchEnabled, SoftMatchOnUpnEnabled""")],
    "rec": [], "src": S("prereq", "feat", "graphfeat"), "marker": "official"},
   {"t": "Keep accidental-delete protection on, in Connect Sync and Cloud Sync",
    "check": "Connect Sync's export deletion threshold is set for your size and Cloud Sync configurations have 'Prevent accidental deletions' checked with a monitored notification email",
    "do": ["Connect Sync: the default threshold is 500 objects; Learn says to set it to fit your organization with Enable-ADSyncExportDeletionThreshold. When exceeded, the export stops before deleting anything and an email is sent from MSSecurity-noreply@microsoft.com.",
           "Cloud Sync: Entra ID > Entra Connect > Cloud sync > your configuration > Properties > Basics: notification email, 'Prevent accidental deletions' and a threshold (at least Hybrid Identity Administrator).",
           "Typical triggers in Learn: an OU or domain removed from filtering, all objects in an OU moved or deleted, or an OU renamed so its children fall out of scope."],
    "pit": ["Send notifications to a shared mailbox someone reads. A stopped export that nobody notices means changes stop syncing."],
    "rec": [], "src": S("deletes", "csdel", "cs"), "marker": "official"},
  ]},
]
