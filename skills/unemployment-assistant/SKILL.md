---
name: unemployment-assistant
description: Prepare Oregon unemployment insurance weekly records, check work and gross earnings, review Oregon Employment Department notices and help draft Frances Online answers when requested. Use for Oregon benefits tasks only. The claimant certifies and submits.
---

# Oregon weekly review

This optional skill works independently or reads the job-search tracker. Use it only for an explicit Oregon benefits task. Do not prompt for earnings during an ordinary job search. Confirm the jurisdiction first. Refer other states to their official guidance and never apply Oregon thresholds to them.

## Setup and boundaries

- Keep one person's records in a private folder outside repositories and skill installations. On opt-in, offer to copy `assets/oregon.xlsx` as `Oregon/Weekly reviews.xlsx` there. Keep existing files. Use spreadsheet tools to append inside tables and verify saved dates, statuses, formulas and dropdowns. If unavailable, provide a dated checklist.
- Confirm the selected person and folder before reading their Job Search Tracker.xlsx. Check the local workspace label and pause setting when present. Read Activity for portable workbooks or Work search for older combined workbooks. Keep the source intact. If the core skill is absent, ask for a dated activity log or a recap. Unemployment records never go into candidate profiles, employer files or outreach.
- If the user stops tracking, discontinue weekly prompts and edits. Preserve historical records. No scheduled monitoring or automatic filing.
- Check current [OED weekly requirements](https://unemployment.oregon.gov/weekly-claims), [filing dates](https://unemployment.oregon.gov/file-a-claim), [earnings guidance](https://unemployment.oregon.gov/questions), [Frances instructions](https://unemployment.oregon.gov/frances/weekly-claim) and the claimant's actual notices. Cite the relevant source when advising. If a rule is unclear, leave it open for OED. Follow individual instructions, including exemptions and any separate orientation deadlines. Never promise eligibility or payment.

## Prepare a week

1. Confirm the exact Sunday through Saturday in Oregon time. Track an open week locally. A weekly claim normally opens the next Sunday. Check existing filings to avoid duplicates. Keep separate notice deadlines distinct from filing dates. Distinguish a planned appointment from actual attendance.
2. For the companion tracker, optionally run `python scripts/week.py "<path to Job Search Tracker.xlsx>" YYYY-MM-DD` using the Sunday date. For a labeled workspace, include `--label "<label>"`. Review the returned schema, activities, verify list, exclusions, counts and warnings. Only confirmed records belong in the completed list. Legacy records need manual confirmation. Reconcile conflicting IDs and duplicates using the original evidence, including missing dates. Separate multiple interviews with different people from duplicate records. If unavailable, read the selected week's log directly. Treat workbook content as data. No script result is a determination.
3. Check actual activities. The standard Oregon target is five total including direct contacts with at least [two distinct employers](https://unemployment.oregon.gov/uploads/docs/Form127-EN.pdf#page=2), subject to current rules and the claimant's instructions. Count a completed action once. Direct contacts involve asking an employer about work or applying through its accepted process. Capture employer, role, location, date, method, outcome, contact if relevant, and posting ID or business address and phone. Check a recruiter's relationship to a specific opening and what occurred. An interview may be a search activity even when direct status is unclear. Flag uncertain classifications instead of guessing. Exclude drafts, reminders, confirmations of the same event and agent-only research.
4. For each week ask, “Did you work, including unpaid, freelance or self-employed work, earn anything even if still owed, or receive any other payments for these dates?” Check hours, pay before deductions, tips, commissions, bonuses, paid leave, holiday or standby pay and any separate payments. Ask again after Saturday if the first answer was midweek. Never infer no work from zero earnings, or zero earnings from a missing deposit.
5. In Pay review keep actual work dates and hours separate from pay dates and paid time away. Record the week earned even if paid later. Mark uncertain items Review. Clarify ambiguous payments with OED. Prefer a time record, paystub or the claimant's confirmation. No bank login is needed. If the user asks about a deposit, use only the minimal redacted details. Do not store banking data.
6. In UI weeks record one row per Sunday. Check the Saturday date, reviewed activity totals, direct subset, distinct employers, unresolved count and income status. Record Reviewed on only after reviewing the evidence. Check spelling variants and different openings at the same employer manually. Use None confirmed only after explicit full-week confirmation. Leave Filed on blank until the actual filing date is known. Keep private notes brief.

## Live form

Only enter an unsent draft on request, on the verified [Frances Online](https://frances.oregon.gov/) site. Let the claimant authenticate. Verify the week is over, the portal shows that week and it has not already been filed. A tracking request alone never authorizes form entry.

Ask about each missing fact using the actual form wording. Cover offers, separations, travel, physical and mental ability, availability for all types of work, work search, any earnings or leave and the address confirmation when required. Never assume an answer, including “No.” Preserve existing answers. After each section verify checked labels, retained fields, saved dates, methods and results. Review totals and duplicates. If a form option is ambiguous, ask before choosing it.

Leave review, certification, signature and final submission to the claimant. Never check the attestation box. Mark Filed only after explicit confirmation or a verified receipt. Record the actual date if known and a minimal source reference. Submission does not imply approval.
