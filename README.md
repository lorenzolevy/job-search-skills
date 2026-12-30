# Job Search Skills for Codex

Turn a résumé and a few preferences into a shortlist, tailored applications and a private Excel tracker. Works across professions. The Oregon unemployment companion is optional.

## Get started

Open Codex and paste this message. No cloning required.

```text
Install the job-search skill from https://github.com/lorenzolevy/job-search-skills/tree/main/skills/job-search
```

Then ask Codex to start your search.

```text
Use $job-search to help me find a job. Walk me through setup, ask about my preferences and help me compare three openings.
```

If the skill is missing, restart Codex. You can attach your résumé or describe your experience. Pick a private folder **outside this repository**. You can skip optional setup questions and change preferences later.

[Download just Job Search](https://github.com/lorenzolevy/job-search-skills/releases/latest/download/job-search.zip) · [How Codex skills work](https://developers.openai.com/codex/skills/)

## What you can ask

| Try saying | What happens |
| --- | --- |
| “I'm a museum educator moving into curriculum design. What fits?” | Compare current openings to your actual experience and identify gaps. |
| “I built sales reports in Salesforce. Should I apply to a team that uses HubSpot?” | Compare the reporting work, explain how to pitch it and flag any HubSpot credentials the employer requires. |
| “Compare this posting with my résumé.” | Review the requirements, tailor a copy and prepare application answers. |
| “Who in my network works at these companies?” | Match your chosen local export to reviewed contact preferences. |
| “Draft a note to the hiring manager.” | Check the person's role and draft an introduction for your review. |
| “I applied yesterday. What should I follow up on?” | Record the submission once and review upcoming follow-ups. |
| “Help me rehearse my interview.” | Practice one question at a time with examples from your background. |
| “I forgot to mention I revised our volunteer training checklist.” | Add the example to your private accomplishments bank and explore its impact. |

The tracker includes an overview, opportunities, activity history, leads, network and outreach. [Preview the blank tracker](skills/job-search/assets/tracker.xlsx). A saved draft never authorizes a send. You approve each recipient and message separately, and review each application before submission.

## Tell your story once

Share a rough anecdote, a résumé, project notes or feedback during your search. Codex keeps a private `accomplishments.md` beside your profile, asks about the most useful missing details and reuses relevant examples in applications, outreach and interview practice. Corrections update the same story. You can say “don't save this” or ask to review the bank at any time.

For example, “I helped design it, but my teammate ran the rollout” narrows the claim in future drafts. Numbers are optional. The [accomplishments guide](skills/job-search/references/accomplishments.md) explains how to handle incomplete evidence.

Already using an earlier version? After updating the skill, point Codex to your existing private folder and say “Build my accomplishments bank from my profile and résumé.” Setup adds missing files and preserves existing ones. No background service reads your conversations.

## Find roles that use different tools

Describe what you did and which tools you used. Codex can look beyond product names, explain the overlap and suggest a sentence you can use in an application. For example, if you ran checkout A/B tests, a product experimentation role is worth a look. If the form asks how long you used Adobe Target, only time with that product counts.

This works in conversation across professions. The optional [local matching helper](skills/job-search/references/leads.md) also recognizes groups of related tools and methods. It works with existing searches. You can add groups for your field or turn related matches off in your private settings.

## Keeping your existing search

Pick a short label for each person's folder. The local `workspace.json` remembers that label, whether to revisit optional setup, which tracker format was detected and whether your search is paused. Ask Codex to pause or resume. If you have scheduled reviews, check their scheduler separately. No schedule is installed by default.

| Feature | Current portable skill | Earlier portable tracker | Older combined workspace |
| --- | --- | --- | --- |
| Job tracking | Separate tracker, profile and bank | Existing files preserved | Keep using its original writer |
| Weekly review | Explicit completion and contact type | Confirm older rows manually | Read the separate Work search log for review |
| Referrals | Public boards, selected local export and reviewed Open contacts | Review preferences before displaying names | Existing local scripts and settings stay separate |
| Upgrade | No conversion needed | Optional new portable copy | Optional job-only copy, original retains benefit history |

Ask “Check my tracker version and show me what would transfer.” The optional [copy-only migration](skills/job-search/references/tracker.md) requires the Codex Node spreadsheet runtime or manual mapping. It leaves the original in place. Verify counts, dates, evidence, decisions and links before using a new tracker. The ZIPs contain the portable skills and empty templates. They exclude private workspaces and custom local automation.

## Optional Oregon companion

Only install this if you want help preparing Oregon unemployment records. You can add it later and reuse your existing Activity history.

```text
Install the unemployment-assistant skill from https://github.com/lorenzolevy/job-search-skills/tree/main/skills/unemployment-assistant
```

Then ask `$unemployment-assistant` to review your last completed Oregon week. It can also work from a recap without the core tracker. It keeps earnings and weekly records in a separate workbook, checks individual instructions and leaves certification and filing to you. It cannot decide eligibility. Consult [Oregon's weekly claim guidance](https://unemployment.oregon.gov/weekly-claims).

[Download just the companion](https://github.com/lorenzolevy/job-search-skills/releases/latest/download/unemployment-assistant.zip)

## Privacy and requirements

- Codex provides the conversation and tools. Browsing, document editing and live form assistance depend on your environment and permissions. A site may receive data as you type.
- Keep personal files out of GitHub, including in issues and pull requests. The helper scripts do not send messages, submit forms or schedule background jobs. Only share relevant information with Codex and review what you authorize.
- Excel templates are included. Python 3.10+ enables optional helpers using the standard library. The built-in scripts do not require third-party Python packages. Without Python, use the [manual tracker instructions](skills/job-search/references/tracker.md).
- The board helper queries only configured public Ashby and Greenhouse boards. No employers are preselected. Matching happens locally. Ask Codex to find relevant boards or research other sites. [See discovery options](skills/job-search/references/leads.md).

## Manual installation

Download the ZIP for the skill you want. Extract the folder into `~/.agents/skills/` (Windows: `%USERPROFILE%\.agents\skills\`). Check that `job-search/SKILL.md` is directly inside that skills directory. Keep personal files outside the installation so updates can preserve them. Avoid duplicate installations of the same skill.

## Contribute

Fork the repository, create a branch and open a pull request. Run the [offline tests](CONTRIBUTING.md) with fictional data first. Changes here affect code and blank templates only. Each person's applications and preferences stay in their own workspace.
