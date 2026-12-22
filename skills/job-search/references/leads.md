# Lead discovery and connections

## Start with the job seeker

Check the [accomplishments bank](accomplishments.md) for evidence of the candidate's actual skills when ranking roles or drafting introductions. Keep stories, source notes and identifying details local. Send only the public board token to a board provider.

Use the user's profile, including preferred titles, related roles, geographic eligibility, transferable experience, seniority, salary constraints and deal breakers. A preferred skill is different from a mandatory license or a fixed number of years. Avoid converting preferences into absolute filters. Search current public listings on request and confirm the strongest matches on the employer's site. Keep names, résumé content, contact lists, salary history and private notes out of web queries.

The optional Python 3.10+ helper in `scripts/leads.py` reads public [Ashby](https://developers.ashbyhq.com/docs/public-job-posting-api) and [Greenhouse](https://developers.greenhouse.io/job-board.html) boards. For employers outside these boards or when Python or network access is unavailable, use normal research or postings supplied by the user. An empty board list is a cue to find relevant companies, never evidence that no jobs exist.

Edit the private `search.json` with confirmed preferences and board tokens found on actual employer career pages. Titles are alternatives. Locations are ordered soft preferences. Skill matches are keyword hints. Read the requirements and check negation, transferable experience and years separately. Use exclude_locations only for hard exclusions. Use eligible_regions for jurisdiction checks. Inspect review_location results and verify any restrictions manually, including mixed-location postings. Only put user-confirmed exclusions in exclude_titles. Map alternate company names to canonical names in aliases. Example using fictional employers:

```json
{
  "titles": ["Buyer", "Procurement Specialist"],
  "skills": ["vendor relations", "forecasting"],
  "locations": ["Remote", "Chicago"],
  "exclude_titles": ["Intern"],
  "eligible_regions": ["United States"],
  "exclude_locations": [],
  "blocked_contacts": [],
  "boards": {"ashby": {"Sample Mills": "sample-mills"}, "greenhouse": {}},
  "aliases": {"Sample Mills Inc.": "Sample Mills"}
}
```

Run from the installed skill directory. Use the confirmed label and private paths. A paused workspace requires an explicit resume.

```sh
python scripts/leads.py "/path/to/search.json" --label "sample"
python scripts/leads.py "/path/to/search.json" --label "sample" --connections "/path/to/Connections.csv"
python scripts/leads.py "/path/to/search.json" --label "sample" --offline "/path/to/snapshot.json"
```

Use `--snapshot FILE` on a live run to save a new file with public postings only. Offline results require fresh verification. The helper prints JSON for local review. It does not update the tracker or reach out. If a board fails, report incomplete coverage. Verify remote jurisdiction, location, pay bands, posting age and role requirements before recommending anything. Check the tracker for previous applications and exclusions. Offer a small, varied shortlist with links and reasons. Save only requested updates to Leads. Keep unrequested leads and rejected matches out of Activity.

## Find a person

Use only a Connections.csv the user selected for matching. Read names and companies locally. Never use email addresses from the export or upload contacts. No LinkedIn scraping, bulk outreach or guessing private contact details. Ask before researching a specific person. Prefer a known teammate, then a credible referral, hiring manager, team lead or recruiter. Verify current affiliation and the relationship to this opening. Label unverified connections explicitly.

Before displaying names or giving a ranking boost, match the employer and name to an explicit Open preference in Network. A matching Hold, Do not contact, Declined or blocked_contacts entry takes precedence. Leave names out when preferences are missing or uncertain. Resolve conflicting restrictions with the candidate before changing any decision. Verify posting IDs and check Leads and Opportunities for previous decisions. Keep output containing names out of shared logs. Open only allows a local suggestion. Check for prior conversations and drafts. A useful draft gives one specific reason for the approach and one relevant, verified example. Never imply someone knows the candidate or is hiring without evidence. Present one practical next step. Every send requires separate approval, including after edits.
