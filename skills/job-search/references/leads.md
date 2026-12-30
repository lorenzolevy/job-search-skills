# Lead discovery and connections

## Start with the job seeker

Check the [accomplishments bank](accomplishments.md) for evidence of the candidate's actual skills when ranking roles or drafting introductions. Keep stories, source notes and identifying details local. Send only the public board token to a board provider.

Use the user's profile, including preferred titles, related roles, geographic eligibility, transferable experience, seniority, salary constraints and deal breakers. A preferred skill is different from a mandatory license or a fixed number of years. Avoid converting preferences into absolute filters. Search current public listings on request and confirm the strongest matches on the employer's site. Keep names, résumé content, contact lists, salary history and private notes out of web queries.

## Compare responsibilities across tools

1. Identify the main work and the exact wording of the qualifications. Search for the work itself and common alternatives. Use broad enough titles to find teams with different tools. Keep the candidate's location, pay and other hard constraints in force.
2. Find a supported example of the candidate doing that work. Compare the task, scale and responsibility. A shared language, industry or product category alone is weak evidence. If needed, ask what they personally delivered. Do this even if there are no matching keywords.
3. Put strong examples near the top when an employer accepts alternatives or only prefers a tool. Explain what transfers, give a usable sentence grounded in the example, and flag anything that needs checking. A specific mandatory license, product, depth or duration requires direct evidence. If a hard condition is clearly unmet, say so and deprioritize the role. Keep unknowns distinct from confirmed gaps.

| Candidate evidence | Opening | How to assess it |
| --- | --- | --- |
| Built a room availability calendar for hotel guests in Marko | React, Vue or a comparable frontend framework | The candidate can say “I used Marko, a JavaScript frontend framework, to build a calendar that showed guests which rooms were available.” Check React tenure separately if asked. |
| Built pipeline reports and routed leads in Salesforce | Manage HubSpot pipeline reporting | Reporting and lead routing are relevant. Verify any required HubSpot certification. |
| Implemented checkout variants for A/B tests | Product experimentation in Adobe Target | Pitch implementation of the variants. Check who designed the experiment, evaluated outcomes and used the named platform. |
| Developed volunteer onboarding workshops | Customer training specialist | Compare the audience, lesson design and delivery. Check for required domain knowledge. |

## Optional local preview

The optional Python 3.10+ helper in `scripts/leads.py` reads public [Ashby](https://developers.ashbyhq.com/docs/public-job-posting-api) and [Greenhouse](https://developers.greenhouse.io/job-board.html) boards. For employers outside these boards or when Python or network access is unavailable, use normal research or postings supplied by the user. An empty board list is a cue to find relevant companies, never evidence that no jobs exist.

Edit the private `search.json` with confirmed preferences and board tokens found on actual employer career pages. The helper reads only the skills supplied in this file. Include supported tasks as well as tools in `skills`. Keep untried alternatives out. Titles are alternatives. Locations are ordered soft preferences. Use `exclude_locations` and `exclude_titles` only for confirmed hard exclusions. Use `eligible_regions` for jurisdiction checks. Inspect `review_location` results and verify restrictions manually, including mixed-location postings. Map alternate company names to canonical names in `aliases`.

This fictional example adds a custom group for purchasing tools.

```json
{
  "titles": ["Buyer", "Procurement Specialist"],
  "skills": ["vendor relations", "forecasting", "Coupa"],
  "include_related": true,
  "skill_groups": {"Purchasing": ["Coupa", "SAP Ariba"]},
  "locations": ["Remote", "Chicago"],
  "exclude_titles": ["Intern"],
  "eligible_regions": ["United States"],
  "exclude_locations": [],
  "blocked_contacts": [],
  "boards": {"ashby": {"Sample Mills": "sample-mills"}, "greenhouse": {}},
  "aliases": {"Sample Mills Inc.": "Sample Mills"}
}
```

Related matching defaults to on, including for existing configurations. Built-in groups cover web interfaces, UI state management, CRM, experimentation, spreadsheets and cloud platforms. Use `skill_groups` for other fields. Supply at least two distinct names per group. A custom group replaces a built-in group with the same name and takes precedence for its members. List each skill only once across custom groups. Only configured skills can start a match. Set `include_related` to `false` to use just direct terms and spelling variants in the helper.

Read the preview as a set of leads to verify.

- `matched_skills` shows configured terms found in the posting, including common aliases such as React.js for React.
- `transferable_skills` shows the group, the candidate's source skills and the posting's related terms. A suggested connection needs a concrete example from the candidate.
- `review_requirements` flags wording near a matched term about years, depth, credentials or mandatory skills. Read the whole listing. These English phrase checks can miss requirements or misread preferences and alternatives.

The helper ranks location and reviewed contacts first. It counts each group once, favors direct mentions and gives related skills less weight. A flagged tool earns no related credit on its own. Confirm the evidence before recommending a role. A keyword match cannot establish eligibility.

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
