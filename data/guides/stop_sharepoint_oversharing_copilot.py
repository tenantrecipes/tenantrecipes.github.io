"""Technical guide DRAFT: Stop SharePoint and Teams oversharing before a Microsoft 365 Copilot rollout.
Data access governance reports, EEEU reporting, Restricted SharePoint Search retirement, Restricted Content Discovery, restricted site access control, sensitivity labels, default labels, sharing link settings and remediation options were checked against the linked Microsoft Learn pages on 28 December 2026; nothing was lab-tested.
Security content describes defensive configuration only.
Text in backticks renders as <code>. 'rec' = recipe ids, 'tools' = /tools/ ids, 'guides' = other guide slugs, 'apps' = interactive Tenant Recipes tools."""

SLUG = "stop-sharepoint-teams-oversharing-copilot"
TIER = "technical"
PUBLISHED = "2026-12-28"
VERIFIED = "2026-12-28"
UPDATED = "2026-12-28"
TITLE = "Stop SharePoint & Teams oversharing before Microsoft 365 Copilot rollout"
SHORT = "Stop SharePoint oversharing before Copilot"
DESC = (
    "Find and fix SharePoint and Teams oversharing before Microsoft 365 Copilot: Data access governance reports, "
    "Everyone except external users (EEEU), Restricted Content Discovery, restricted site access, sensitivity labels and sharing links. "
    "Verified against Microsoft Learn; not lab-tested."
)
BADGE = "documentation verified against Microsoft Learn (SharePoint Advanced Management, Purview & Copilot docs); not lab-tested"
SRC_LABEL = "Official sources"
TAGS = ("copilot", "sharepoint", "teams", "oversharing", "purview", "sensitivity-labels", "ai-governance")
RELATED = ("secure-copilot-rollout", "enterprise-ai-governance", "purview-dlp-exchange-teams-simulation-to-block")
HASHTAGS = ("Microsoft365Copilot", "SharePoint", "Purview", "AIGovernance")
TIME_NOTE = (
    "Time estimates are Tenant Recipes planning figures for a mid-size tenant preparing for a phased Microsoft 365 Copilot rollout. "
    "Permission clean-up depends on site owners, so allow calendar time for site owners to review permissions, not only admin time."
)
CTA_FIRST = "Start by discovering open sharing →"

NOTICE = {
    "title": "What is not verified",
    "text": (
        "Nothing on this page has been lab-tested by Tenant Recipes; Data access governance reports, EEEU reporting, the Restricted SharePoint Search retirement notice, "
        "Restricted Content Discovery, restricted site access control, sensitivity label behaviour with Copilot, default labels, sharing link settings and remediation options were checked against the "
        "linked Microsoft Learn pages on 28 December 2026. Steps marked Practical insight are our operational recommendations, "
        "not Microsoft guidance. SharePoint admin center and Microsoft Purview portal labels change regularly; prefer the linked Microsoft Learn articles if a label differs."
    ),
}

INTRO = [
    "Microsoft 365 Copilot grounds its answers in the content the signed-in user already has permission to access. If a salary sheet or a board folder is shared with 'Everyone except external users', Copilot doesn't create a new permission, but it makes that old, forgotten access easy to find.",
    "Oversharing clean-up is therefore a governance task before it is a licensing task. SharePoint Advanced Management helps govern access and secure the environment against risks like oversharing, especially in environments using Microsoft Copilot, and Microsoft Purview adds sensitivity labels, data loss prevention and auditing.",
    "This guide walks through five phases: discover broad sharing with Data access governance reports, apply short-term protection with Restricted Content Discovery and restricted site access, use sensitivity labels and default labels, tighten guest and sharing-link settings, and set up ownership and review routines that decision makers can track.",
]

NAMING = (
    "Scope: Microsoft 365 tenants preparing to roll out Microsoft 365 Copilot, using SharePoint, Teams and OneDrive. "
    "SharePoint Advanced Management capabilities are available when at least one user has a Microsoft Copilot license, with the SharePoint Advanced Management Plan 1 add-on, or with Microsoft 365 E7. "
    "Tenant Recipes is not affiliated with Microsoft. Test restrictions on a few sites before you apply them widely."
)

HISTORY = [
    ("2026-12-28", "Published technical guide: discover SharePoint and Teams oversharing, apply short-term protection, use sensitivity labels, clean up guest and link sharing, and govern access before a Microsoft 365 Copilot rollout."),
]


def S(*keys):
    return [L[k] for k in keys]


ML = "https://learn.microsoft.com/en-us/"
L = {
    "samreq": ("Prerequisites for SharePoint Advanced Management", ML + "sharepoint/sharepoint-advanced-management-prerequisites"),
    "dag": ("Data access governance reports for SharePoint sites", ML + "sharepoint/data-access-governance-reports"),
    "eeeu": ("Sites and files shared via special SharePoint groups (EEEU and Everyone)", ML + "sharepoint/data-access-governance-detailed-eeeu-everyone-permissions-report"),
    "rss": ("Restricted SharePoint Search (retiring)", ML + "sharepoint/restricted-sharepoint-search"),
    "rcd": ("Restrict discovery of SharePoint sites and content", ML + "sharepoint/restricted-content-discovery"),
    "rac": ("Restrict SharePoint site access with Microsoft 365 groups and Entra security groups", ML + "sharepoint/restricted-access-control"),
    "labels": ("Learn about sensitivity labels", ML + "purview/sensitivity-labels"),
    "contlabels": ("Use sensitivity labels to protect collaborative workspaces (groups and sites)", ML + "purview/sensitivity-labels-teams-groups-sites"),
    "labelscop": ("Microsoft Purview data security and compliance protections for Microsoft 365 Copilot", ML + "purview/ai-m365-copilot-considerations"),
    "sharing": ("Manage sharing settings for SharePoint and OneDrive", ML + "sharepoint/turn-external-sharing-on-or-off"),
    "tr_assess": ("Tenant Recipes interactive tool: Microsoft 365 Security Self-Assessment", "https://tenantrecipes.com/tools/m365-self-assessment/"),
}

PHASES = [
    {
        "id": "discover",
        "title": "Discover open sharing: Data access governance reports and EEEU",
        "time": "2–5 days",
        "deep": True,
        "goal": "Know which SharePoint and OneDrive sites are broadly shared, which items are shared with Everyone except external users or Everyone, and who owns each risky site.",
        "steps": [
            {
                "t": "Confirm licensing and roles for SharePoint Advanced Management",
                "check": "The tenant meets the SharePoint Advanced Management prerequisites, and the admins who run item-level reports have the SharePoint Advanced Management Administrator role",
                "do": [
                    "Check the base subscription requirement: Office 365 E3, E5 or A5; Microsoft 365 E1, E3, E5 or A5; or Microsoft 365 GCC, GCC-High or DoD.",
                    "SharePoint Advanced Management capabilities for a Copilot deployment are available when at least one user has a Microsoft Copilot license, when the SharePoint Advanced Management Plan 1 add-on is purchased on a supported subscription, or with Microsoft 365 E7.",
                    "Use the SharePoint Administrator role for general administration. The SharePoint Advanced Management Administrator role adds viewing metadata across SharePoint content and removing permissions at scale.",
                    "Install the latest SharePoint Online Management Shell if you plan to run the PowerShell reports.",
                ],
                "pit": [
                    "Microsoft 365 E5 IT administrators can access Data access governance reporting without the other SharePoint Advanced Management features, but those reports don't provide snapshot reports or remedial actions, and activity reports can return only up to 10,000 sites.",
                ],
                "apps": [("M365 Security Self-Assessment", "tools/m365-self-assessment/")],
                "rec": [],
                "src": S("samreq", "dag", "tr_assess"),
                "marker": "official",
            },
            {
                "t": "Run the snapshot reports for site permissions",
                "check": "The 'Site permissions across your organization' report has been generated, and the sites with the broadest access are listed with an owner",
                "do": [
                    "In the SharePoint admin center, expand `Reports` and select `Data access governance`.",
                    "Run `Site permissions across your organization`. It gives a snapshot of permissions across all SharePoint and OneDrive sites and helps identify sites with thousands of users, external guests, or 'Everyone except external users' permissions.",
                    "Microsoft recommends starting with snapshot reports to understand the baseline, and running them quarterly.",
                    "Use `Site permissions for users or groups` to list the sites a specific user or group can access. SharePoint groups aren't supported as inputs for that report.",
                ],
                "pit": [
                    "Reports might not work if the organization shows nonpseudonymized report data. A Global Administrator can clear `Display concealed user, group, and site names in all reports` in the Reports setting of the Microsoft 365 admin center.",
                ],
                "rec": ["purview-oversharing-assessment"],
                "src": S("dag"),
                "marker": "official",
            },
            {
                "t": "Find items shared with 'Everyone except external users' and 'Everyone'",
                "check": "The item-level EEEU and Everyone reports are downloaded, and each affected item has a remediation decision",
                "do": [
                    "EEEU is a built-in SharePoint group that includes all internal users but excludes external guests. Microsoft describes unresolved EEEU permissions as a top oversharing risk, because content shared with these groups is visible to every internal user and surfaces in Microsoft Copilot search results.",
                    "Under `Snapshot reports`, open `Sites and files shared via special SharePoint groups` and run the report for `Everyone except external users` and for `Everyone`. The report lists each site, folder and file these groups can access, and how access was granted.",
                    "Before the first run, generate the site permissions for your organization report at least once. A Global Administrator must assign the SharePoint Advanced Admin role, reports capture data from up to 48 hours before generation, and you can run reports again every 30 days.",
                    "Follow up with the activity reports `Sharing links` and `Shared with 'Everyone except external users'`, which track potential oversharing in the last 28 days. Microsoft suggests running activity reports monthly.",
                ],
                "pit": [
                    "The EEEU and Everyone report doesn't include permissions granted to those groups for system files and system groups, such as the Everyone group inside Style Resource Readers on classic publishing sites. Don't treat every row as a mistake without checking.",
                    "Without SharePoint Advanced Management, data collection for activity reports must be enabled first; reports become available 24 hours later and contain only data collected from then on.",
                ],
                "rec": [],
                "src": S("eeeu", "dag"),
                "marker": "official",
            },
        ],
    },
    {
        "id": "short-term",
        "title": "Short-term protection: Restricted Content Discovery and restricted site access",
        "time": "1–3 days",
        "deep": True,
        "goal": "Reduce exposure of high-risk sites while owners review permissions, using controls that are current, and understand what Restricted SharePoint Search still means.",
        "steps": [
            {
                "t": "Check Restricted SharePoint Search and plan for its retirement",
                "check": "You know whether Restricted SharePoint Search is enabled in the tenant, and no plan depends on enabling it for the first time",
                "do": [
                    "Restricted SharePoint Search is retiring. Microsoft states that starting 31 July 2026, new enablement is blocked, and points to Restricted Content Discovery for content discoverability.",
                    "Where it is already enabled, treat it as temporary. It uses an allow list of up to 100 SharePoint sites, isn't a security boundary, doesn't change permissions, and limits search results even for users who don't use Copilot.",
                    "Microsoft's recommended path is to use SharePoint Advanced Management to identify and remediate oversharing, use Microsoft Purview for sensitivity labels, DLP and auditing, and disable Restricted SharePoint Search after permissions and governance controls are validated.",
                ],
                "pit": [
                    "Don't build a new Copilot readiness plan around turning on Restricted SharePoint Search: new enablement has been blocked since 31 July 2026.",
                ],
                "rec": ["sharepoint-restricted-content-discovery"],
                "src": S("rss", "rcd"),
                "marker": "official",
            },
            {
                "t": "Apply Restricted Content Discovery to high-risk sites",
                "check": "High-risk sites under review have Restricted Content Discovery turned on, and each one has an owner and a date to review removing it",
                "do": [
                    "Restricted Content Discovery limits discovery of content from specific SharePoint sites, including recently interacted files, in organization-wide search and Microsoft Copilot responses while reviews take place. It also removes AI entry points such as the Copilot button from those sites.",
                    "In the SharePoint admin center, go to `Sites` > `Active sites`, select the site, open the `Settings` tab, turn `Restrict content from Microsoft Copilot` on, and select `Save`.",
                    "It doesn't change permissions: users who already have access can still open the content directly. It applies only to SharePoint sites, not OneDrive.",
                    "Restricted Content Discovery is intended for Copilot deployment scenarios and requires a Microsoft Copilot license, and eligibility depends on SharePoint Advanced Management being available.",
                    "Use it selectively. Microsoft cautions that excessive use can reduce the content available to search and Copilot and affect the completeness of results.",
                ],
                "code": [
                    ["Turn Restricted Content Discovery on or off for a site (SharePoint Online PowerShell)", "Set-SPOSite -Identity <site-url> -RestrictContentOrgWideSearch $true\nGet-SPOSite -Identity <site-url> | Select-Object RestrictContentOrgWideSearch\nSet-SPOSite -Identity <site-url> -RestrictContentOrgWideSearch $false"],
                ],
                "pit": [
                    "Changes can take time to propagate. For sites with more than 500,000 items, an update can take more than a week to be fully reflected in search and Copilot.",
                ],
                "rec": ["sharepoint-restricted-content-discovery"],
                "src": S("rcd", "rss"),
                "marker": "official",
            },
            {
                "t": "Restrict site access to specific groups for the most sensitive sites",
                "check": "Sensitive sites such as HR, finance or legal are restricted to named groups, and shared and private channel sites are configured separately",
                "do": [
                    "Restricted site access control limits access to a site and its content to users in specified Microsoft 365 groups or Microsoft Entra security groups. Users outside those groups can't access the site or its content, even if they had prior permissions or a shared link.",
                    "Enable it for the organization first: in the SharePoint admin center, go to `Policies` > `Access control` > `Site-level access restriction`, select `Allow access restriction` and save. It can take up to one hour to take effect.",
                    "For a site, open `Sites` > `Active sites`, select the site, and on the `Settings` tab select `Edit` under `Restricted site access`. Select the restriction check box, add up to 10 groups, and save.",
                    "A user needs both permission to the content and membership in the control group. Adding someone to the control group doesn't grant permission by itself.",
                    "Search and Copilot honor the policy, but search index updates can take longer on larger sites.",
                ],
                "code": [
                    ["Enable restricted access control and apply it to one site (SharePoint Online PowerShell)", "Set-SPOTenant -EnableRestrictedAccessControl $true\nSet-SPOSite -Identity <site-url> -RestrictedAccessControl $true\nSet-SPOSite -Identity <site-url> -AddRestrictedAccessControlGroups <comma-separated-group-GUIDs>\nGet-SPOSite -Identity <site-url> | Select-Object RestrictedAccessControl, RestrictedAccessControlGroups"],
                ],
                "pit": [
                    "Policies on a team-connected site don't automatically apply to its shared or private channel sites. Configure those sites separately.",
                    "Unlike Restricted Content Discovery, restricted site access blocks access itself. Test it with a pilot user before applying it to a busy site.",
                ],
                "rec": [],
                "src": S("rac", "dag"),
                "marker": "official",
            },
        ],
    },
    {
        "id": "labels",
        "title": "Purview sensitivity labels, container labels and default labels",
        "time": "1–3 weeks",
        "deep": True,
        "goal": "Use sensitivity labels to classify content and protect teams and sites, set a sensible default label, and understand how labels and encryption affect Copilot.",
        "steps": [
            {
                "t": "Protect teams and sites with container labels",
                "check": "Sensitivity labels with the Groups & sites scope are enabled for containers and published, and sensitive teams and sites have a label that sets privacy and external sharing",
                "do": [
                    "Sensitivity labels can protect containers: Microsoft Teams sites, Microsoft 365 groups, SharePoint sites, Viva Engage communities and Loop workspaces. Container settings include privacy (public or private), external user access, external sharing from SharePoint sites, and access from unmanaged devices.",
                    "Enable sensitivity labels for containers once, following the Microsoft Entra instructions, then synchronize labels with `Execute-AzureAdLabelSync` in Security & Compliance PowerShell.",
                    "When you create or edit a label, select `Groups & sites` for the label's scope to configure group and site settings.",
                    "Items in a container don't inherit the container label. To let users label documents in SharePoint and Teams sites, enable sensitivity labels for Office files in SharePoint and OneDrive.",
                ],
                "pit": [
                    "Some container label settings let site owners change external sharing or authentication context options by changing the label. Don't configure those settings if site owners shouldn't be able to make those changes.",
                    "Copilot doesn't show container labels on items, because items don't inherit them.",
                ],
                "rec": ["purview-sensitivity-labels-copilot"],
                "src": S("contlabels", "labelscop"),
                "marker": "official",
            },
            {
                "t": "Set a default label and understand encryption and Copilot",
                "check": "A default label policy sets a base label for documents and emails, the default label doesn't apply encryption unless that is a deliberate decision, and label behaviour with Copilot is understood",
                "do": [
                    "A label policy can specify a default label for unlabeled documents and Loop components and pages, emails and meeting invites, new containers, and Power BI content. Users can change the default label.",
                    "Microsoft notes that a default label sets a base level of protection, but without user training and other controls it can result in inaccurate labeling. It's usually not a good idea to select a label that applies encryption as the default label for documents.",
                    "Mandatory labeling can require users to apply a label before they save files, send emails, or create groups or sites.",
                    "For Copilot: if encrypted content grants a user VIEW but not EXTRACT usage rights, Copilot won't summarize it but can reference it with a link. Copilot and agents can't access content protected by Double Key Encryption.",
                    "Copilot and agents can't access unopened documents in SharePoint and OneDrive that are labeled and encrypted with user-defined permissions, with the exceptions Microsoft documents.",
                ],
                "pit": [
                    "A label alone doesn't fix broad permissions. Use labels together with the permission clean-up in phases 1 and 2.",
                ],
                "rec": ["purview-sensitivity-labels-copilot", "purview-dlp-copilot-location"],
                "guides": ["secure-copilot-rollout"],
                "src": S("labels", "labelscop"),
                "marker": "official",
            },
        ],
    },
    {
        "id": "links",
        "title": "Guest and sharing-link hygiene",
        "time": "1–2 days",
        "deep": False,
        "goal": "Make the default sharing link restrictive, control external sharing and guest access, and review recent sharing links.",
        "steps": [
            {
                "t": "Set restrictive default sharing links and review external sharing",
                "check": "The organization default link type is 'Specific people' or another agreed restrictive option, external sharing levels are documented, and sensitive sites have stricter site-level settings",
                "do": [
                    "In the SharePoint admin center, go to `Policies` > `Sharing` to set organization-level sharing for SharePoint and OneDrive. The OneDrive setting can be more restrictive than SharePoint, but not more permissive.",
                    "Under `File and folder links`, choose the default link type. `Specific people` is the most restrictive option and impedes broad internal sharing. `Only people in your organization` links work for anyone in the organization if forwarded.",
                    "If you allow `Anyone` links, you can require them to expire within a number of days and limit them to View permission.",
                    "Review guest options: limit external sharing by domain, allow only specific security groups to share externally, and set guest access expiration.",
                ],
                "pit": [
                    "If you turn off external sharing and later turn it back on, guests regain access. Turn off external sharing for specific sites first if guests shouldn't regain access there.",
                    "Site-level sharing settings must be the same as or more restrictive than the organization setting.",
                ],
                "rec": ["sharepoint-otp-retirement-b2b"],
                "guides": ["entra-guest-access-cross-tenant-settings"],
                "src": S("sharing", "contlabels"),
                "marker": "official",
            },
            {
                "t": "Review recent sharing links and delegate reviews to site owners",
                "check": "Sites with the most new sharing links in the last 28 days are reviewed, and each flagged site has an owner and a remediation decision",
                "do": [
                    "Use the `Sharing links` activity report to find sites where users recently created the most sharing links, including 'Anyone', 'People in the organization' and 'Specific people' links.",
                    "For collaborative remediation, Microsoft lists the Site access review feature, which requests that site owners review and update permissions.",
                    "When deciding which remediation to use, consider the sensitivity of the exposed content, the amount of content at risk, and the potential disruption to users and workflows.",
                    "For immediate action, Microsoft lists Restricted access control to limit access to a specific group, and the 'Change history' report to identify recent permission changes that might have led to oversharing.",
                ],
                "pit": [
                    "A report that nobody acts on doesn't reduce exposure. Give each flagged site an owner and a remediation decision.",
                ],
                "rec": [],
                "src": S("dag"),
                "marker": "official",
            },
        ],
    },
    {
        "id": "governance",
        "title": "Governance before and during the AI rollout",
        "time": "Ongoing",
        "deep": False,
        "goal": "Give decision makers a repeatable way to track oversharing risk, remove temporary restrictions when reviews are done, and keep permissions clean as Copilot expands.",
        "steps": [
            {
                "t": "Agree ownership, reporting cadence and exit criteria for temporary controls",
                "check": "Each high-risk site has an owner, snapshot and activity reports have a review cadence, and temporary restrictions have a removal decision",
                "do": [
                    "Microsoft's Data access governance guidance lists Restricted access control for immediate action and site access reviews for collaborative remediation with site owners.",
                    "Run snapshot reports quarterly and activity reports monthly, as Microsoft suggests, and report the number of broadly shared sites and open EEEU items to stakeholders.",
                    "Remove Restricted Content Discovery from a site after its permissions review is complete, so search and Copilot can use the content again.",
                    "If Restricted SharePoint Search is still enabled, disable it after permissions and governance controls are validated, and tell Copilot agent owners and IT that responses can change.",
                ],
                "pit": [
                    "Temporary restrictions that are never removed reduce what Copilot and search can find. Track them like exceptions, with an owner and an end date.",
                ],
                "rec": ["copilot-readiness-checklist", "purview-oversharing-assessment"],
                "guides": ["secure-copilot-rollout", "enterprise-ai-governance"],
                "apps": [("M365 Security Self-Assessment", "tools/m365-self-assessment/")],
                "src": S("dag", "rcd", "rss", "tr_assess"),
                "marker": "practical",
            },
        ],
    },
]
