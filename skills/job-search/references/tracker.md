# Private workspace

Use one private folder per person, outside any Git checkout, shared drive and skill installation. Confirm the person and folder before opening candidate files. Check all destination names and the layout of any existing tracker before writing. Stop for links, occupied directories or an unfamiliar workbook. With no Python, copy `assets/tracker.xlsx` as `Job Search Tracker.xlsx`, `assets/profile-template.md` as `profile.md`, `assets/accomplishments-template.md` as `accomplishments.md` and `assets/search-template.json` as `search.json`. Never overwrite a populated file. The instructions and initial assets belong in the skill. The personal copies belong only in the chosen private folder.

Use [the accomplishments bank](accomplishments.md) for work history and evidence. Recording or correcting a career story is not an application or a completed work-search event.

## Workspace controls

For a new workspace run `python scripts/setup_search.py "<folder>" --label "sample" --optional-step deferred` from the installed skill. Choose the person's actual label and choice. For an existing workspace, omit the optional flag to keep the saved choice. On manual setup, preflight all files including workspace.json, create only missing files and undo only your new copies on failure. Keep this equivalent local workspace.json for a new v2 tracker, with the confirmed label and choice.

```json
{"version":1,"label":"sample","optional_step":"deferred","paused":false,"tracker":"core-v2"}
```

Use `unasked`, `deferred`, `skipped` or `enabled`. An enabled choice alone grants no permission for portal access. A label mismatch requires identifying the right folder. Never relabel a different person's files to bypass this check.

On request to pause, run setup with the matching label and `--paused` or set paused to true by hand. Stop search updates, prompts and scheduled reviews. Pause any associated scheduler as authorized and verify it separately. If unavailable, explain which external schedules remain active. Each scheduled task must check paused before doing any work. Resume only on request with `--no-paused` and confirm which schedules to restart.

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

`Date | Employer | Role | Action | Details | Method | Outcome | Location | Posting ID | Contact | Evidence | Action ID | Completion | Contact type | Business phone | Business address`

Set Completion to Review, Scheduled, Completed, Canceled or Excluded. Mark Completed only after confirming the event. Set Contact type to Direct, Other or Review. For a direct contact, include the posting ID or both business phone and address. Use the same employer spelling for different openings. Keep the A:P table separate from the Q helper formulas. Count once flags reused IDs for reconciliation. The overview counts dated, uniquely identified, completed applications and interviews. It cannot assess weekly eligibility. The formulas and dropdowns support 5,000 data rows. Extend both before exceeding row 5001.

A companion can read these events without changing the job tracker. Keep earnings, benefits records and unrelated personal information outside this file. If a legacy tracker has different headings, map and verify a copy first. Never assume an absent field means zero.

## Upgrades

Setup identifies core-v1 (the original Activity columns through Action ID), core-v2 (the four new fields above) or combined-v1 (a separate Work search log and an application timeline). Preserve older files. Continue with the appropriate reader or request a copy-only upgrade. Never run a combined-workbook writer against a portable tracker.

With the Codex Node runtime that includes `@oai/artifact-tool`, use `node scripts/migrate.mjs "<original.xlsx>" "<new private folder>/Job Search Tracker.xlsx"` after the user selects an empty private destination outside Git. Create the destination folder first. The helper refuses existing output files, verifies imported values and row totals, and checks the original bytes. Run setup on the new folder afterward. Reconnect the correct private profile, bank and preferences with the user's permission. Without the runtime, map into a new blank tracker manually and compare counts, dates, evidence and restrictions before using it.

Keep the original. The new tracker contains mapped fields, with old timeline rows retained as excluded context. Check supplemental notes and links against the source. Benefit and pay sheets stay in the original. Confirm classifications and completion before counting imported Review rows. Do not silently switch active workspaces.
