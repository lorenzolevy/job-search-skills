# Contributing

Fork the repository on GitHub and create a branch in your fork. Use a temporary private workspace to try changes. Send a pull request against `main` with the change, a fictional example and what you tested.

## Offline tests

From the project root, run `python -B -m unittest discover -s tests -v` with Python 3.10 or later. The tests use only the standard library. They check setup, profile preservation, public board parsing, local referrals, template structure and weekly date boundaries.

- Keep each directory in `skills/` independently installable. Paths inside a skill resolve from that directory.
- Keep the core skill useful without the companion. Coordinate changes to [Activity headers](skills/job-search/references/tracker.md) with the weekly reader and tests.
- Keep personal facts, employer preferences, location rules and ranking inputs in private user configuration. Use neutral, fictional examples.
- Test the [accomplishments workflow](skills/job-search/references/accomplishments.md) in an isolated folder. Tell Codex “I created a museum workshop and 60 people attended.” In a later turn say “Correction, the curator designed it. I organized the sessions. We had 60 registrations, not 60 attendees.” Ask for a résumé bullet in a fresh conversation using that folder. Check for one updated story, accurate attribution, no attendance claim, no duplicate after reimport and no unrelated tracker changes. Try a hypothetical win marked “don't save” and check that nothing persists.
- Keep outreach and submission approval separate. Avoid account automation in tests. Validate the final SKILL.md files with Codex's skill-creator validator when available.
- The included spreadsheets are blank distribution assets. To edit them, run `node tools/build-templates.mjs dist` in a Codex spreadsheet development environment with `@oai/artifact-tool` available. Inspect the previews, then replace only the two template files under their respective assets directories. Users never need this build step.
- Check the staged diff and filenames before committing. Do not contribute populated workbooks, real names or contacts, employer correspondence, résumés, claim records, screenshots of private portals, tokens or local paths. Keep sensitive details out of issues as well.

## Packaging

Run `python -B tools/package_skills.py` from a clean commit. Git and Python 3.10+ are required for packaging. The same command runs in read-only CI on pushes and pull requests. It checks the tracked file list, skill folders, starter fingerprints, workbook parts, local links and both copies of the workbook reader. It runs the tests and compares each ZIP entry with Git. The installer also reads files directly from the repository.

For intentional changes to blank templates, inspect every changed field and all decompressed workbook parts, including unused strings and metadata. Confirm there are no personal records or external references. Then update only the reviewed SHA-256 fingerprints in `tools/package_skills.py`. Add new files to the appropriate manifest explicitly. Keep both standalone readers identical. For migration checks, use a temporary copy, confirm the original bytes, compare imported row totals and verify refusal to overwrite an existing destination.

Review the staged files and commit history by hand before pushing. Automated checks cannot detect every name or personal detail. Release only the two verified ZIPs from `dist/`, target the printed commit and compare the uploaded digests to the printed values. CI performs no publication.
