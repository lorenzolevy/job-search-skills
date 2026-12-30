"""Compare fictional candidates and public posting text without network access."""
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills/job-search/scripts"))
import leads


def role(ref, text, **overrides):
    return dict(dict(provider="ashby", employer="Sample Studio", title="Engineer",
                     location="Remote", ref=ref, body=text), **overrides)


def compare(skills, text, **config):
    return leads.shortlist(dict(skills=skills, **config), [role("a", text)])[0]


class TransferTests(unittest.TestCase):
    def test_related_roles_surface_without_inventing_direct_experience(self):
        jobs = [role("a", "JavaScript"), role("b", "Build components in Vue.js."),
                role("c", "Use React.js"), role("d", "Use Angular, Vue or Svelte")]
        rows = leads.shortlist({"skills": ["React", "Marko"]}, jobs)
        self.assertEqual([r["ref"] for r in rows], ["c", "b", "d", "a"])
        self.assertEqual(rows[0]["matched_skills"], ["React"])
        self.assertEqual(rows[1]["matched_skills"], [])
        self.assertEqual(rows[1]["transferable_skills"], [
            {"group": "Web UI", "from": ["React", "Marko"], "to": ["Vue"]}])
        self.assertEqual(rows[-1]["transferable_skills"], [])

    def test_state_is_a_distinct_capability(self):
        text = "Build a Vue interface and manage shared state with Pinia."
        matches = compare(["React", "UI state management"], text)
        self.assertEqual([m["to"] for m in matches["transferable_skills"]], [["Vue"], ["Pinia"]])
        self.assertEqual(compare(["React"], "Use Redux.")["transferable_skills"], [])
        self.assertFalse(compare(["UI state management"], "State government")["matched_skills"])
        self.assertEqual(compare(["Redux"], "Experience with state management.")[
            "transferable_skills"][0]["to"], ["UI state management"])

    def test_cross_profession_examples(self):
        for experience, target in [("Salesforce", "HubSpot"), ("Google Sheets", "Excel"),
                                   ("AWS", "Azure"), ("Angular", "React")]:
            with self.subTest(skill=target):
                hit = compare([experience], "We use " + target)
                self.assertEqual(hit["matched_skills"], [])
                self.assertEqual(hit["transferable_skills"][0]["from"], [experience])
                self.assertEqual(hit["transferable_skills"][0]["to"], [target])

    def test_rank_by_work_in_common_across_crms(self):
        jobs = [role("a", "Handle support tickets in HubSpot."),
                role("b", "Own pipeline reporting and lead routing in HubSpot."),
                role("c", "Maintain pipeline reporting in our CRM."),
                role("d", "Own pipeline reporting and lead routing in Salesforce.")]
        config = {"skills": ["Salesforce", "pipeline reporting", "lead routing"]}
        rows = leads.shortlist(config, jobs)
        self.assertEqual([r["ref"] for r in rows], ["d", "b", "c", "a"])
        self.assertEqual(rows[1]["matched_skills"], ["pipeline reporting", "lead routing"])
        self.assertEqual(rows[1]["transferable_skills"], [
            {"group": "CRM", "from": ["Salesforce"], "to": ["HubSpot"]}])
        self.assertEqual(rows[2]["transferable_skills"][0]["to"], ["CRM"])
        self.assertFalse(compare(["Salesforce"], "Experience with lead routing")["matched_skills"])

    def test_experimentation_method_and_platform_are_distinct(self):
        config = {"skills": ["A/B testing"]}
        jobs = [role("a", "Assist with laboratory experiments."),
                role("b", "Our product experimentation team iterates on checkout."),
                role("c", "Design and analyze split tests on the checkout page."),
                role("d", "Use Optimizely Web Experimentation for checkout changes.")]
        rows = leads.shortlist(config, jobs)
        self.assertEqual([r["ref"] for r in rows], ["c", "b", "d", "a"])
        self.assertEqual(rows[0]["matched_skills"], ["A/B testing"])
        self.assertEqual(rows[1]["transferable_skills"][0]["to"], ["Product experimentation"])
        self.assertEqual(rows[2]["transferable_skills"][0]["to"], ["Optimizely Web Experimentation"])
        self.assertFalse(rows[2]["matched_skills"])
        self.assertFalse(rows[3]["transferable_skills"])
        self.assertIn({"skill": "Adobe Target", "reason": "tenure"},
                      compare(["A/B testing"], "3 years using Adobe Target")["review_requirements"])

    def test_generic_and_named_frameworks(self):
        for posting in ["Use a modern front-end framework", "Build with a JavaScript UI framework",
                        "Experience with frontend frameworks"]:
            with self.subTest(posting=posting):
                row = compare(["Marko"], posting)
                self.assertEqual(row["transferable_skills"][0]["to"], ["Frontend framework"])
        self.assertEqual(compare(["Marko"], "Experience with Angular")["matched_skills"], [])
        self.assertFalse(compare(["Marko"], "A backend JavaScript framework")["transferable_skills"])

    def test_context_and_longer_terms_take_priority(self):
        for posting, target in [("Use React to build reusable tables.", "React"),
                                ("Experience with modern JS frameworks", "JavaScript framework"),
                                ("Implement A/B experimentation", "A/B testing"),
                                ("Experience with Optimizely", "Optimizely")]:
            with self.subTest(posting=posting):
                row = compare(["Marko", "Adobe Target"], posting)
                self.assertEqual(row["transferable_skills"][0]["to"], [target])
        for posting in ["React to market trends", "Ability to react to feedback", "Server-side JS framework"]:
            self.assertFalse(compare(["Marko"], posting)["transferable_skills"])
        job = compare(["Salesforce"], "Experience with HubSpot CRM required")
        self.assertEqual(job["transferable_skills"][0]["to"], ["HubSpot"])
        self.assertEqual(job["review_requirements"], [{"skill": "HubSpot", "reason": "required"}])

    def test_broader_skill_does_not_hide_a_specific_requirement(self):
        jobs = [role("a", "Use a CRM. 3 years of experience with HubSpot CRM required."),
                role("b", "CRM experience required."), role("c", "Use HubSpot for reporting.")]
        rows = leads.shortlist({"skills": ["Salesforce"]}, jobs)
        self.assertEqual([r["ref"] for r in rows], ["b", "c", "a"])
        self.assertIn({"skill": "HubSpot", "reason": "tenure"}, rows[-1]["review_requirements"])

    def test_years_and_specific_depth_need_review_even_on_direct_hits(self):
        for text, reason in [
            ("5+ years of experience with React required.", "tenure"),
            ("React (3 yrs)", "tenure"),
            ("Must have worked with React for 3 years.", "tenure"),
            ("4+ years of experience building applications with React.", "tenure"),
            ("At least five years of React experience.", "tenure"),
            ("Significant experience with React in production.", "depth"),
            ("React is required.", "required"),
        ]:
            with self.subTest(text=text):
                hit = compare(["React"], text)
                self.assertEqual(hit["matched_skills"], ["React"])
                self.assertIn(reason, {x["reason"] for x in hit["review_requirements"]})
                other = compare(["Vue"], text)
                self.assertFalse(other["matched_skills"])
                self.assertEqual(other["review_requirements"], hit["review_requirements"])
        jobs = [role("a", "5 years of React required"), role("b", "Use React"),
                role("c", "Vue or another modern framework")]
        rows = leads.shortlist({"skills": ["React"]}, jobs)
        self.assertEqual([r["ref"] for r in rows], ["b", "c", "a"])

    def test_do_not_transfer_a_mandatory_credential(self):
        job = role("z", "Salesforce Administrator certification required.")
        other = role("a", "Team coordination")
        rows = leads.shortlist({"skills": ["HubSpot"]}, [job, other])
        self.assertEqual(rows[0]["ref"], "a")
        self.assertFalse(rows[1]["matched_skills"])
        self.assertIn("credential", {x["reason"] for x in rows[1]["review_requirements"]})

    def test_preference_alternatives_and_separate_requirements(self):
        for text in ["React preferred", "React or equivalent framework required",
                     "Must have React, Vue, or a similar framework",
                     "React or Vue required", "5 years of design work. React a bonus.",
                     "React preferred, SQL is required."]:
            with self.subTest(text=text):
                hit = compare(["Angular"], text)
                self.assertTrue(hit["transferable_skills"])
                self.assertFalse(hit["review_requirements"])

    def test_no_unsupported_matches(self):
        for known, text in [("Vue", "React Native mobile developer"),
                            ("React", "Experience with React Native"),
                            ("React Native", "Experience with React"),
                            ("Marko", "React to customer feedback"),
                            ("HubSpot", "No Salesforce experience required"),
                            ("HubSpot", "Salesforce skills are not required."),
                            ("HubSpot", "We do not use Salesforce."),
                            ("Vue", "React experience is optional, not required."),
                            ("Excel", "Excel at customer service"),
                            ("Java", "JavaScript and TypeScript"),
                            ("JavaScript", "Experience with Angular"),
                            ("AWS", "Azure is not required")]:
            with self.subTest(text=text):
                hit = compare([known], text)
                self.assertFalse(hit["matched_skills"] or hit["transferable_skills"])

    def test_custom_groups_are_local_and_do_not_chain(self):
        custom = {"Email campaigns": ["Mailchimp", "Campaign Monitor"]}
        hit = compare(["Mailchimp"], "Campaign Monitor", skill_groups=custom)
        self.assertEqual(hit["transferable_skills"][0]["group"], "Email campaigns")
        self.assertFalse(compare(["Mailchimp"], "Campaign Monitor")["transferable_skills"])
        self.assertFalse(compare(["React"], "Vue", include_related=False)["transferable_skills"])
        self.assertEqual(compare(["React"], "React.js", include_related=False)["matched_skills"], ["React"])
        self.assertFalse(compare([], "React")["transferable_skills"])

    def test_validate_before_querying_providers(self):
        for bad in [{"skill_groups": ["A"]}, {"skill_groups": {"A": "Excel"}},
                    {"skill_groups": {"A": ["", "yes"]}}, {"skill_groups": {"": ["a", "b"]}},
                    {"skill_groups": {"A": ["React", "React.js"]}},
                    {"include_related": "false"}]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                leads.validate(bad)

    def test_preserve_filters_and_preference_order(self):
        jobs = [role("a", "React", location="Chicago"), role("b", "Vue"),
                role("c", "Marko", location="Canada"), role("d", "Vue", title="Intern")]
        rows = leads.shortlist(dict(skills=["React"], locations=["Remote", "Chicago"],
                                   exclude_locations=["Canada"], exclude_titles=["Intern"]), jobs)
        self.assertEqual([r["ref"] for r in rows], ["b", "a"])

    def test_offline_preview_and_public_snapshot_boundaries(self):
        with tempfile.TemporaryDirectory() as folder:
            config = Path(folder) / "settings.json"
            config.write_text(json.dumps({"skills": ["Marko"], "boards": {"ashby": {"Studio": "demo"}}}))
            snap = Path(folder) / "public.json"
            jobs = [role("a", "React components")]
            def preview(flag):
                args = ["leads.py", str(config), flag, str(snap)]
                with patch.object(sys, "argv", args), redirect_stdout(io.StringIO()) as out:
                    self.assertEqual(leads.main(), 0)
                return json.loads(out.getvalue())["matches"]
            with patch.object(leads, "fetch", return_value=jobs) as fetch:
                online = preview("--snapshot")
                self.assertEqual(online, preview("--offline"))
                fetch.assert_called_once()
                self.assertNotIn("Marko", str(fetch.call_args))
                self.assertNotIn("Marko", snap.read_text())
                self.assertEqual(online[0]["transferable_skills"][0]["from"], ["Marko"])
