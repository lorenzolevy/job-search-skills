# Private workspace

Use the same folder on every run for one person. With no Python, copy `assets/tracker.xlsx` as `Job Search Tracker.xlsx`, `assets/profile-template.md` as `profile.md`, `assets/accomplishments-template.md` as `accomplishments.md` and `assets/search-template.json` as `search.json`. Never overwrite a populated file. The instructions and initial assets belong in the skill. The personal copies belong only in the chosen private folder.

Use [the accomplishments bank](accomplishments.md) for work history and evidence. Recording or correcting a career story is not an application or a completed work-search event.

## Tracker

Use available spreadsheet tools to edit a copy and check the result before replacing the file. Respect open or locked workbooks. Preserve user changes, formulas, dropdowns, tables, filters and formatting. If editing is unavailable, give the user exact rows to add. Never overwrite the template in the installation. Store imported content as literal text, including strings beginning with a formula character.

- **Opportunities** holds one record per employer and opening. Match employer plus posting ID or canonical URL. When those are missing, compare title, location and posting date before merging. Keep applications in Draft until submission is confirmed. Add the submission date, next step, suggested or promised follow-up and source link. Never change an inactive status from a lead scan.
- **Activity** is the shared history. Use one row per distinct action. Choose a stable unique Action ID such as `event-001` and keep it when correcting a row. Confirm the actual date in the candidate's local time. Store it as an Excel date or ISO YYYY-MM-DD. If unknown, leave it blank and flag it in Details. For employer contacts include employer, role, method, outcome, location, posting ID or business contact details, person if relevant and a short evidence reference. Use the dropdown action names. A recruiter screen for a specific employer is an Interview. Name the hiring employer and record the recruiter in Contact. A confirmation email corroborates an application and does not create another application.
- **Leads** is a shortlist. Preserve Passed, Hold, Applied and Closed decisions. Record a human-readable reason for fit, uncertainties and last verification date. Unavailable feeds do not establish closure.
- **Network** stores minimal, permissioned referral information. Record the source, relationship and any contact restrictions. Keep contact exports private. Respect Hold and Do not contact everywhere.
- **Outreach** distinguishes drafts, actual sends and replies. Keep one open draft per role and recipient. Verify the address or profile before presenting a send for approval. A status in a sheet cannot authorize sending.

Append inside each table. Expand table ranges, number formats and validations when adding rows. Verify the saved rows, date formats, unchanged history and any changes in the summary. Never use the current date as a substitute for an unknown event date.

## Interoperability

The Activity sheet header is row 1. Preserve these exact names, even if you reorder the columns.

`Date | Employer | Role | Action | Details | Method | Outcome | Location | Posting ID | Contact | Evidence | Action ID`

A companion can read these completed events without changing the job tracker. Keep earnings, benefits records and unrelated personal information outside this file. If a legacy tracker has different headings, map and verify a copy first. Never assume an absent field means zero.
