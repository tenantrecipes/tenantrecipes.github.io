# Content tiers: Pillar guides, Technical guides, Recipes

Every piece of content on Tenant Recipes is exactly **one** of three levels. The tier is shown as a coloured badge on the page,
groups the cards on `/guides/` (with a filter) and appears as a "Three levels" strip under the task hubs on the homepage.
`build_tiers.py` holds the labels; the build **fails** when a guide or recipe has no valid tier.

| Tier | Where it lives | What it is | Typical size | Must have |
|---|---|---|---|---|
| **Pillar guide** (`pillar`) | `data/guides/<module>.py`, `TIER = "pillar"` | An end-to-end programme for a whole area (e.g. Copilot rollout, Windows 11 CIS, Azure Arc, Update Manager, Entra Private Access). Ties many recipes, tools and technical guides together. | 7–12 phases, 20–45 steps | Phases with goals and time estimates, per-step sources, printable checklist + PDF, troubleshooting and rollback phase. |
| **Technical guide** (`technical`) | `data/guides/<module>.py`, `TIER = "technical"` | A deep dive into one specific task or component (e.g. packaging Admin By Request with IntuneWinAppUtil.exe, a pre-flight check list). Links up to its pillar guide. | 1–9 phases, exact commands and verification | Prerequisites and permissions, exact commands, expected result, verification, troubleshooting, sources. |
| **Recipe** (`recipe`) | `data/recipes/<id>.json`, `"tier": "recipe"` | One short, concrete fix for one real problem. | 3–10 steps | Problem, steps, pitfalls, done-when, sources (schema in RECIPES.md). |

Rule of thumb: *If it needs phases, it is a guide. If it spans a whole area, it is a pillar. If it answers one question, it is a recipe.*

## Required module fields for a guide

```python
SLUG = "my-guide"            # URL: guides/my-guide.html
TIER = "pillar"              # "pillar" | "technical"  (required; build fails otherwise)
PUBLISHED = "2026-11-03"     # first publication date (required)
VERIFIED = "2026-11-03"      # last full fact-check against the sources (shown as "Last verified")
UPDATED = "2026-11-10"       # optional: last content change; defaults to VERIFIED
HISTORY = [("2026-11-10", "Added a rollback step for ring 3.")]   # optional per-page version notes
TITLE, SHORT, DESC, INTRO, NAMING, PHASES ...   # as in the existing modules
```

Optional: `TAGS = ("azure-arc", "patching")` and `RELATED = ("other-slug",)` — used, together with a topic table in
`build_ux.py`, to pick the Related guides section (2–4 links) on each guide page. The build also uses step-level
`guides` links, `PILLAR`, shared tags and shared recipes, and falls back to recently published guides.

Register the module in `build_site.py` (`GUIDES = [...]`). Version history on the page is assembled automatically from
`PUBLISHED`, `UPDATED`/`VERIFIED`, `HISTORY` and every `data/changelog.json` entry whose `url` points to the page,
so older guides need no manual history.

**Every new page must have its own OG image.** The build does this automatically (`tools/make_page_og.py`, cached per page,
layout in `DESIGN.md`): run `python3 build.py` and commit the new `assets/og/p/*.jpg` and `assets/og/p/manifest.json` together with the page.
A pillar or technical guide may get a hand-made card instead (add it to `og_specs()` in `tools/make_shareables.py` and `og_image()`/`OG_PAGES`
in `build_ux.py`). `tools/check_meta.py` warns about any page that still falls back to a generic image.

Current assignments (2026-11-14): Pillar = secure-copilot-rollout, enterprise-ai-governance, windows-11-cis-hardening, cloud-hardening-adversary-emulation, azure-update-manager-enterprise-patching, azure-arc-onboarding-enterprise-scale, admin-by-request-endpoint-privilege (zero-to-production programme), entra-private-access-vpn-replacement, adcs-hardening-tier0, purple-team-hybrid-identity, external-attack-surface-osint, azure-devops-hardening-key-eater, pivot-lateral-movement-segmented, secure-your-website. Technical = admin-by-request-intune-win32-packaging, smtp-auth-basic-retirement, mdca-session-control-unmanaged-devices, enterprise-ai-service-approval, arc-update-manager-weekend-waves, patch-azure-devops-server-25h2, copilot-license-checks (quick guide). All 54 recipes = Recipe.

## Code Library (`data/code/<id>.json` → `/code/`)

Copy-ready snippets built by `build_code.py`. Each snippet must come from an existing guide step, recipe or interactive tool page on this site
(condensed, never copied from external sites) and link back to it. Fields: `id` (= file name), `status`, `title`,
`lang` (`powershell` | `azcli` | `shell` | `bicep` | `kql` | `json` | `http` | `yaml`), `tags`, `summary`, `code`,
`notes` (before-you-run warnings), `source` (`{"kind": "guide", "slug", "anchor", "label"}`, `{"kind": "recipe", "id", "label"}` or `{"kind": "tool", "path", "label"}` for an interactive tool page from `build_apps.py`),
`refs` (official references, https), `created`, `last_verified`. The build fails on an unknown language, guide slug or recipe id.
Use `<placeholders>` for tenant-specific values and never include secrets.

## Project-guide queue (evening routine state)

The evening routine writes one project guide per run in the order **1 → 2 → 3 → 5** (4 is already covered by the Entra Private Access guide).
Before writing, check this table and `data/guides/` so nothing is written twice; after publishing, mark the row done and move "Next".

| # | Project guide | Status | Module / slug |
|---|---|---|---|
| 1 | AD CS hardening as Tier 0 | **Done 2026-10-31** (written ahead of the evening run) | `adcs_hardening_tier0.py` / `adcs-hardening-tier0` |
| 2 | Internal purple team: network listening to compromised hybrid identity | **Done 2026-11-02** | `purple_team_hybrid_identity.py` / `purple-team-hybrid-identity` |
| 3 | Map your entire external attack surface: OSINT to verified exposure | **Done 2026-11-03** | `external_attack_surface_osint.py` / `external-attack-surface-osint` |
| 5 | Pivot and lateral movement in a segmented network – post-exploitation end-to-end | **Done 2026-11-04** | `pivot_lateral_movement_segmented.py` / `pivot-lateral-movement-segmented` |

All five project guides (1, 2, 3, 4-via-Entra-Private-Access, 5) are now **COMPLETE** as of 2026-11-04. The evening routine no longer writes a new project guide each run; instead deepen existing guides via `HISTORY` when sources change, and keep growing breadth (new /tools/ or /code/ pages) and height (troubleshooting, detections, internal links).

## Priority editorial queue (state updated 2026-11-10)

- **Done 2026-11-05:** Azure DevOps hardening / Key Eater expert pillar (`azure_devops_hardening_key_eater.py`, `azure-devops-hardening-key-eater`), related source-qualified news, new service-connection trust-review method, and workload-CA troubleshooting depth in the cloud-hardening guide. Documentation verified; no lab testing claimed.
- **Done 2026-11-06:** Enterprise AI governance pillar for Copilot and third-party enterprise LLMs (`enterprise_ai_governance.py`, `enterprise-ai-governance`): approved inventory, shadow AI, SSO/CA, data boundaries/retention, Purview/DLP, AI Act/NIS2 hooks, link to secure Copilot rollout. Documentation verified; no lab testing claimed. Deploy AI homepage hub updated; dedicated `/ai/` hub page deferred.
- **Done 2026-11-06:** Dedicated `/ai/` hub page (editorial Enterprise AI hub + homepage feature, vendor-neutral AI service approval guide/checklist, AI link directory) — commits `eba47ca` / `fb91ea8`. The earlier "Next = /ai/ hub" item is closed.
- **Evening 2026-11-07:** breadth (`garak` LLM vulnerability scanner tool, `graph-copilot-usage-csv` code snippet), height (enterprise-ai-governance: Defender local AI agent/MCP discovery + garak pre-scale gate; copilot-usage-graph D28/v2 fix), 4 news, 2 KEV entries. Interactive AI-införandekoll NOT started (by design).
- **Evening 2026-11-08:** 4 news (Entra Agent ID lifecycle preview, Entra guest lifecycle preview, Intune EPM network settings, SharePoint `.agent` → Copilot Agent Builder), 2 KEV backlog items (Cisco SEG CVE-2026-76461 with the 3 November advisory update, WSO2 CVE-2026-5430), breadth (`locksmith` AD CS scanner, `invoke-locksmith-mode2` snippet), height (enterprise-ai-governance Agent ID lifecycle; AD CS guide now links the Locksmith tool page), policy updates (access-management + offboarding for agent identities). CISA KEV catalog version 2026.11.06 — no new additions since 6 November. Interactive AI-införandekoll NOT started (by design; preview first).
- **Done 2026-11-09:** Secure your website pillar (`secure_your_website.py`, `secure-your-website`): accounts, DNS/TLS, headers, CI hardening, third parties, privacy, monitoring and prioritised checklist. Documentation verified; no lab testing claimed.
- **Done 2026-11-09:** SMTP AUTH Basic retirement technical guide (`smtp_auth_basic_retirement.py`, `smtp-auth-basic-retirement`): timeline, inventory, OAuth/Graph/HVE/relay alternatives and checklist. Documentation verified; no lab testing claimed.
- **Evening 2026-11-09:** 5 news (Purview DSPM partner integrations retire 7 Dec, EWS cross-tenant calendar sharing via XTAP slips to 23 Nov, label-protected PDF annotation in SPO/OneDrive, Copilot Chat App Blocks GA, Entra My Sign-ins passkey registration UX), 3 KEV items (OpenSSH CVE-2026-123158 and GPUStack CVE-2026-102895 added 9 Nov; LiteLLM CVE-2026-59822 from the 2 Sep backlog), breadth (`ssh-audit` tool, recipe `exchange-ews-cross-tenant-sharing-inventory` + snippet `exo-ews-cross-tenant-sharing-inventory`), height (enterprise-ai-governance: self-hosted AI gateways/model-serving/MCP hosts as an inventory class), policy refresh (patch-management, ai-copilot-use). Interactive AI-införandekoll still NOT published (preview first).
- **Done 2026-11-10:** MDCA session control technical guide (`mdca_session_control_unmanaged_devices.py`, `mdca-session-control-unmanaged-devices`): monitored-session notice and Download blocked message on unmanaged devices, CA + Conditional Access App Control, session policies by device/extension/label, SharePoint app-enforced alternative, gaps, testing, rollback. Approved by the site owner 2026-11-10 17:34; documentation verified against Learn, not lab-tested; unverified items stay in the 'What is not verified' box; no editor screenshots used.
- **Evening 2026-11-10:** Patch Tuesday November 2026 summary (`patch-tuesday-2026-11`: 1,095 Microsoft CVEs, Outlook CVE-2026-124194 exploited/KEV), 3 more KEV items (Barracuda ESG CVE-2026-116606 + CVE-2026-111560, Cisco BroadWorks CVE-2026-20320, Starlette CVE-2026-48710 from the 2 Sep backlog), 4 news (Claude default-on in UK Copilot 9 Dec, Power BI standalone Copilot retirement, Teams Free off-network invitations retirement, Teams auto-recording policy alignment), breadth (`msrc-security-updates-api` tool), height (troubleshooting/rollback on `copilot-teams-meeting-transcription`, Patch Tuesday build verification on `intune-deploy-m365-apps-channel`), policy refresh (ai-copilot-use, byod-mobile-device). KEV still open from Sep backlog: Kestra, JFrog Artifactory x3, Sangoma, Chromium x2, Adobe Commerce x2, MikroTik x3, GitLab, Pixel, Acronis, Linux kernel x3, Zyxel, Arista VeloCloud; plus FreeSwitch and IBM Aspera Faspex (9 Nov) and Openwave + Chromium (10 Nov).
- **Evening 2026-11-11:** 4 news (MDO recipient conditions AND→OR MC1546447, Copilot Chat content source filters MC1548004, Edge for Business DLP connector enforcement RM579894, Teams policy for who can record/transcribe RM579860), 2 KEV items (Chromium CVE-2026-125350 — Chrome fixed, Edge fix still pending on 11 Nov; IBM Aspera Faspex CVE-2026-123218), breadth (`orca` MDO configuration analyzer tool, recipe + snippet `mdo-recipient-conditions-or-audit`), height (enterprise-ai-governance DLP phase: Edge DLP connectors + connector approval for content source filters), policy refresh (patch-management: downstream-vendor rule). CISA KEV catalog 2026.11.10 — nothing new on 11 Nov. Uncommitted MDCA guide revision (no screenshots, 2026-11-11) deliberately NOT included; it awaits the site owner's approval. KEV still open: Sep backlog (see 10 Nov list) plus FreeSwitch (9 Nov) and Openwave (10 Nov).
- **Evening 2026-11-12:** 5 news (Windows NTLM signing by default / phase 2 May 2027 — KB5135557, CVE-2026-118737; Copilot scheduled prompts move to native scheduling, Power Platform version retires 31 Dec — MC1550533; Teams events recording-access option follows CsTeamsEventsPolicy — MC1550542; new Outlook enforces Default/Anonymous folder sharing restrictions — RM579185; Cross-Tenant Orchestrated Migration — RM576273), eMudhra news updated (emSign roots leave Edge/WebView2 16 Nov), 3 KEV items (FreeSWITCH CVE-2026-116779 from 9 Nov; Kestra CVE-2026-49869 and GitLab CVE-2026-85706 from the Sep backlog), breadth (`ldaprelayscan` tool, recipe `ntlm-signing-phase2-readiness` + snippet `ntlm-unsigned-clients-audit`), height (purple-team-hybrid-identity remediation: NTLM-layer signing + per-DC LDAP signing/channel binding check), policy refresh (password-mfa: legacy network authentication; third-party: CA distrust + platform defaults). CISA KEV catalog 2026.11.10 — nothing new on 11–12 Nov. KEV still open: Sep backlog minus Kestra/GitLab (JFrog Artifactory x3, Sangoma, Chromium x2, Adobe Commerce x2, MikroTik x3, Pixel, Acronis, Linux kernel x3, Zyxel, Arista VeloCloud) plus Openwave (10 Nov). MDCA revision files left uncommitted for its own routine.
- **Done 2026-11-14:** Patch Azure DevOps Server 25H2 technical guide (`patch_azure_devops_server_25h2.py`, `patch-azure-devops-server-25h2`): check the current build, back up, install the latest documented cumulative security patch (Patch 9 as of 12 November 2026), verify and roll back from backup. Also published: tool `sandbox-mcp` and recipe `intune-win32-install-test-windows-sandbox`, cross-linked. Documentation verified against linked primary sources; not lab-tested; unverified items stay in the 'What is not verified' box.
- **Done 2026-11-11:** Arc + Update Manager weekend waves technical guide (`arc_update_manager_weekend_waves.py`, `arc-update-manager-weekend-waves`): Arc-enable servers on any platform into a governed landing zone and patch in Friday–Monday waves by criticality, with Policy-enforced tags, a Resource Graph overview, a redundant-pair check and a Monday health gate on Sunday side A. Documentation verified against linked Microsoft Learn sources; the wave model is a practical design, not lab-tested.
- **Next:** Interactive **AI-införandekoll** tool (approved by the site owner 2026-11-07): runs locally in the visitor's browser, asks about usage/data/permissions and produces a customised checklist. **Must be shown to the site owner as a readable draft or working preview before it goes live** — do not build-and-publish it inside an evening run.
- **Then:** Develop guides into interactive workflows (mark steps, save progress locally on the visitor's device, export an implementation plan) with recurring editorial boxes: "Why we recommend this", "When to choose something else", "Not verified". No invented experiences; author identity not revealed yet.
- **Ongoing:** breadth (new /tools/ or /code/ pages) + height (troubleshooting, detections, internal links) each evening, and the ordinary fact-check / KEV backlog. This queue update does not modify the scheduled routine itself.
- **Evening 2026-11-13:** 5 news (Entra risk-based Arkose CAPTCHA before SMS/voice MFA — MC1551151; DC LDAP SPN verification breaks NetApp ONTAP/ANF with session security none — KB5134907/MC1551001; SharePoint/OneDrive tempauth URL retirement 1 Apr 2027 incl. Power Platform — MC1551122/MC1492958; RD Web Access XSLT fix in the November Windows Server update — KB5130994/MC1491832; Copilot Workspaces agentic chat replaces standalone agent selection — MC1550540), 2 new KEV items added 13 Nov (UnrealIRCd CVE-2026-114713, Check Point Gaia DynamicCLI CVE-2026-123039 chained with PHP2Shell), breadth (`testssl-sh` tool), height (`ntlm-signing-phase2-readiness`: LDAP SPN verification troubleshooting/pitfall; `sms-voice-mfa-retirement-2027` CAPTCHA update), policy refresh (password-mfa: egress must not break IdP sign-in safeguards; patch-management: time-boxed security-check workarounds). CISA KEV catalog 2026.11.13. KEV still open: Sep backlog (JFrog Artifactory x3, Sangoma, Chromium x2, Adobe Commerce x2, MikroTik x3, Pixel, Acronis, Linux kernel x3, Zyxel, Arista VeloCloud) plus Openwave (10 Nov).
