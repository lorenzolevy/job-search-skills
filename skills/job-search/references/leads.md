# Lead discovery and connections

## Start with the job seeker

Check the [accomplishments bank](accomplishments.md) for evidence of the candidate's actual skills when ranking roles or drafting introductions. Keep stories, source notes and identifying details local. Send only the public board token to a board provider.

Use the user's profile, including preferred titles, related roles, geographic eligibility, transferable experience, seniority, salary constraints and deal breakers. A preferred skill is different from a mandatory license or a fixed number of years. Avoid converting preferences into absolute filters. Search current public listings on request and confirm the strongest matches on the employer's site. Keep names, résumé content, contact lists, salary history and private notes out of web queries.

The optional Python 3.10+ helper in `scripts/leads.py` reads public [Ashby](https://developers.ashbyhq.com/docs/public-job-posting-api) and [Greenhouse](https://developers.greenhouse.io/job-board.html) boards. For employers outside these boards or when Python or network access is unavailable, use normal research or postings supplied by the user. An empty board list is a cue to find relevant companies, never evidence that no jobs exist.

Edit the private `search.json` with confirmed preferences and board tokens found on actual employer career pages. Titles are alternatives. Locations are ordered soft preferences. Skills are literal phrases in a description. Only put user-confirmed exclusions in exclude_titles. Map alternate company names to canonical names in aliases. Example using fictional employers:

```json
{
  "titles": ["Buyer", "Procurement Specialist"],
  "skills": ["vendor relations", "forecasting"],
  "locations": ["Remote", "Chicago"],
  "exclude_titles": ["Intern"],
  "boards": {"ashby": {"Sample Mills": "sample-mills"}, "greenhouse": {}},
  "aliases": {"Sample Mills Inc.": "Sample Mills"}
}
```

Run from the installed skill directory. Use local paths approved by the job seeker.

```sh
python scripts/leads.py "/path/to/search.json"
python scripts/leads.py "/path/to/search.json" --connections "/path/to/Connections.csv"
python scripts/leads.py "/path/to/search.json" --offline "/path/to/snapshot.json"
```

Use `--snapshot FILE` on a live run to save a new file with public postings only. Offline results require fresh verification. The helper prints JSON for local review. It does not update the tracker or reach out. If a board fails, report incomplete coverage. Verify remote jurisdiction, location, pay bands, posting age and role requirements before recommending anything. Check the tracker for previous applications and exclusions. Offer a small, varied shortlist with links and reasons. Save only requested updates to Leads. Keep unrequested leads and rejected matches out of Activity.

## Find a person

Use only a Connections.csv the user selected for matching. Read names and companies locally. Never use email addresses from the export or upload contacts. No LinkedIn scraping, bulk outreach or guessing private contact details. Ask before researching a specific person. Prefer a known teammate, then a credible referral, hiring manager, team lead or recruiter. Verify current affiliation and the relationship to this opening. Label unverified connections explicitly.

Respect Hold and Do not contact. Check for prior conversations and drafts. A useful draft gives one specific reason for the approach and one relevant, verified example. Never imply someone knows the candidate or is hiring without evidence. Present one practical next step. Every send requires separate approval, including after edits.
