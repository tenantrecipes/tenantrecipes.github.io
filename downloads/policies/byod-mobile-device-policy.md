# BYOD and Mobile Device Policy

> **Template, not legal advice. Adapt it with your legal and HR teams before you adopt it.**

| | |
|---|---|
| Purpose | Explains how personal and company-owned phones, tablets and laptops may access {{COMPANY}} information, and what protection those devices need. |
| Audience | Everyone who reads company email, files or chats on a mobile device or personal computer, and the IT team that manages devices. |
| Review | Every 12 months, and when the device management platform changes. |
| Owner | {{OWNER}} |
| Approved by | {{APPROVER}} |
| Effective | {{EFFECTIVE_DATE}} |
| Next review | {{REVIEW_DATE}} |

## 1. Purpose

Mobile and personal devices make flexible work possible, but they are easy to lose and harder to control. This policy balances your privacy with the need to protect company data.

## 2. Scope

It covers company-owned devices and personal devices (BYOD) used to access company email, Microsoft 365 apps, files or business systems.

## 3. Minimum requirements for any device

- A supported operating system that receives security updates, kept up to date. IT sets a minimum security patch level in the compliance policy; devices below it lose access to company data until they are updated.
- The operating system version must also be one that current releases of the company's business apps support. When a vendor raises its minimum (for example new Microsoft Teams and Viva Engage mobile releases requiring iOS/iPadOS 18 from December 2026 to January 2027), IT announces the date, and devices that stay below it may lose access to company data.
- A screen lock with a PIN, password or biometrics, and automatic locking after a short idle time.
- Device encryption switched on.
- No jailbroken or rooted devices.
- Apps installed only from the official app stores.

## 4. Company-owned devices

- Company devices are enrolled in {{MDM_TOOL}} and fully managed by IT.
- IT can apply settings, install apps, locate the device and wipe it if it is lost, stolen or returned.

## 5. Personal devices (BYOD)

- Company data on personal devices stays inside approved apps protected by app protection policies (for example Outlook, Teams and OneDrive).
- Copying company data to personal apps or storage, or taking screenshots of restricted information, may be blocked.
- IT can remove company data and accounts from the device, but does not wipe your personal content and does not see your personal photos, messages or browsing.
- Access may be limited to web or approved apps if the device does not meet the requirements above.
- On personal computers, company files may be opened in a web browser only. Downloads, printing and sync can be blocked or monitored for devices that are not managed, and a notice tells you when a session is monitored.

## 6. Loss, theft and leaving

- Report a lost or stolen device to {{IT_SERVICE_DESK}} as soon as possible, and no later than the same working day.
- When you leave {{COMPANY}} or replace a device, company data is removed from it and company devices are returned.

## 7. Privacy

{{COMPANY}} only collects the device information needed to check compliance and protect company data. What is visible to IT is described in the employee privacy notice.

## 8. Exceptions

Exceptions must be requested in writing, explain the business reason and the risk, include compensating measures, and have an end date. {{OWNER}} approves or rejects them and keeps a record.

## 9. Compliance

Breaches of this policy may lead to access being removed and to action under employment or contract terms. Report suspected breaches to {{SECURITY_CONTACT}}.

## 10. Ownership and review

Policy owner: {{OWNER}}. Approved by: {{APPROVER}}. Effective from: {{EFFECTIVE_DATE}}. Next review: {{REVIEW_DATE}}.

## Framework references

Indicative mapping prepared by Tenant Recipes; confirm against your own statement of applicability.

- **ISO/IEC 27001:2022 Annex A theme:** Organizational controls (clause 5)
- **ISO/IEC 27001:2022 Annex A theme:** People controls (clause 6)
- **ISO/IEC 27001:2022 Annex A theme:** Technological controls (clause 8)
- **NIST CSF 2.0:** Protect · PR.AA Identity Management, Authentication, and Access Control
- **NIST CSF 2.0:** Protect · PR.DS Data Security
- **NIST CSF 2.0:** Protect · PR.PS Platform Security
- **CIS Controls v8:** Control 1: Inventory and Control of Enterprise Assets
- **CIS Controls v8:** Control 3: Data Protection
- **CIS Controls v8:** Control 4: Secure Configuration of Enterprise Assets and Software

## Placeholders to replace

- `{{COMPANY}}`: Your organization's legal or trading name
- `{{OWNER}}`: Role that owns this policy, e.g. Head of IT or CISO
- `{{APPROVER}}`: Who approved it, e.g. Management team
- `{{EFFECTIVE_DATE}}`: Date the policy takes effect
- `{{REVIEW_DATE}}`: Next planned review date
- `{{SECURITY_CONTACT}}`: Where to report security issues, e.g. security@yourcompany.example
- `{{MDM_TOOL}}`: Your device management tool, e.g. Microsoft Intune
- `{{IT_SERVICE_DESK}}`: How to reach the IT service desk

---

Template from Tenant Recipes (https://tenantrecipes.com/policies/). Free to adapt for use in your organization.
Independent and not affiliated with Microsoft, ISO, NIST or CIS.
