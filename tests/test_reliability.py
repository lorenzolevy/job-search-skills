"""Behavioral regressions using only invented people and roles."""
import io
from zipfile import ZipFile
import xml.etree.ElementTree as ET
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import date
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "skills" / s / "scripts") for s in ("job-search", "unemployment-assistant")]
import leads
import setup_search
import week


class Workspaces(unittest.TestCase):
    def test_owner_pause_and_skip_persist(self):
        with tempfile.TemporaryDirectory() as d, redirect_stdout(io.StringIO()):
            root = Path(d) / "test"
            setup_search.setup(root, "alpha", "skipped", True)
            with self.assertRaises(ValueError):
                setup_search.setup(root, "beta")
            cfg = setup_search.read_settings(root, "alpha")
            self.assertTrue(cfg["paused"])
            tracker = root / "Job Search Tracker.xlsx"
            with self.assertRaises(ValueError):
                week.selected_tracker(tracker, "alpha")
            self.assertEqual(cfg["optional_step"], "skipped")
            args = ["leads", str(root / "search.json"), "--label", "alpha"]
            with patch.object(sys, "argv", args), patch.object(leads, "discover") as fetch:
                with patch("sys.stderr", io.StringIO()), self.assertRaises(SystemExit):
                    leads.main()
                fetch.assert_not_called()
            setup_search.setup(root, "alpha", paused=False)
            with self.assertRaises(ValueError):
                week.selected_tracker(tracker, "beta")
            self.assertEqual(week.selected_tracker(tracker, "alpha")[0], "core-v2")
            self.assertEqual(setup_search.read_settings(root, "alpha")["optional_step"], "skipped")

    def test_no_partial_setup(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "profile.md"
            p.mkdir()
            with self.assertRaises(ValueError):
                setup_search.setup(d, "demo")
            self.assertEqual(list(p.parent.iterdir()), [p])

    def test_shared_reader_matches(self):
        paths = [ROOT / "skills" / s / "scripts/workbooks.py"
                 for s in ("job-search", "unemployment-assistant")]
        self.assertEqual(paths[0].read_bytes(), paths[1].read_bytes())


class ActivityTests(unittest.TestCase):
    def row(self, key="a", action="Application", **fields):
        return {"Action ID": key, "Action": action, "Completion": "Completed",
                "Contact type": "Direct", "Employer": "Museum", "Role": "Educator",
                "Posting ID": "one", "Details": "Sent", "Date": "2025-02-02",
                "Location": "Eugene", "Method": "Web", "Outcome": "Applied", **fields}

    def review(self, *rows):
        return week.review(enumerate(rows, 2), date(2025, 2, 2))

    def test_dates_and_phrasing(self):
        self.assertEqual(week.event_date("2025-02-02T00:00:00"), date(2025, 2, 2))
        for action in ["Draft ", "ADMIN", "Confirmation", "Follow-up", "Unfamiliar"]:
            self.assertFalse(self.review(self.row(action=action))["activities"])
        for outcome in ["Scheduled", "Not submitted", "Interview canceled", "Pending"]:
            self.assertFalse(self.review(self.row(Outcome=outcome))["activities"])
        for status in ["Scheduled", "", "Review", "Canceled"]:
            self.assertFalse(self.review(self.row(Completion=status))["activities"])

    def test_no_first_record_wins(self):
        for rows in [(self.row(), self.row("b", Details="Sent via website")),
                     (self.row(Outcome="Scheduled"), self.row(Outcome="Completed"))]:
            report = self.review(*rows)
            self.assertFalse(report["activities"])
            self.assertEqual(len(report["verify"]), 2)

    def test_distinct_people_and_employers(self):
        rows = [self.row("a", "Interview", Contact="Jules", Method="Phone", Outcome="Interviewed"),
                self.row("b", "Interview", Contact="Sam", Method="In person", Outcome="Interviewed")]
        data = self.review(*rows)
        self.assertEqual(data["counts"]["completed"], 2)
        self.assertEqual(data["counts"]["distinct_employers"], 1)
        self.assertTrue(data["warnings"])
        data = self.review(self.row(), self.row("b", **{"Posting ID": "two", "Employer": "Museum LLC"}))
        self.assertEqual((data["counts"]["direct"], data["counts"]["distinct_employers"]), (2, 1))
        self.assertFalse(self.review(self.row(), self.row("b", Employer="Library"))["warnings"])

    def test_real_workbook_import(self):
        rows = [
            self.row("a"), self.row("b", **{"Posting ID":"two"}),
            self.row("c", "Interview", Outcome="Scheduled"),
            self.row("d", "Interview", Completion="Canceled"),
            self.row("e", "Unknown"),
            self.row("f", Employer="Second"), self.row("g", Employer="Second"),
            self.row("h", "Interview", Contact="Avery", Outcome="Met"),
            self.row("i", "Interview", Contact="Morgan", Outcome="Met"),
        ]
        template = ROOT / "skills/job-search/assets/tracker.xlsx"
        with tempfile.TemporaryDirectory() as d:
            output = Path(d) / "tracker.xlsx"
            with ZipFile(template) as src, ZipFile(output, "w") as dst:
                for name in src.namelist():
                    data = src.read(name)
                    if name == "xl/worksheets/sheet3.xml":
                        xml = ET.fromstring(data)
                        sheet = xml.find("{*}sheetData")
                        del sheet[1:]
                        for index, row in enumerate(rows, 2):
                            entry = ET.SubElement(sheet, "row", r=str(index))
                            for j, k in enumerate(week.COLUMNS + week.EXTRA):
                                cell = ET.SubElement(entry, "c", t="inlineStr", r=chr(65+j)+str(index))
                                ET.SubElement(ET.SubElement(cell, "is"), "t").text = row.get(k, "")
                        data = ET.tostring(xml)
                    dst.writestr(name, data)
            report = week.review(week.read_activity(output), date(2025, 2, 2))
        self.assertEqual(report["counts"], dict(completed=4, direct=4, distinct_employers=1, review=4))
        self.assertEqual([n for n, _ in report["excluded"]], [5])
        self.assertTrue(report["warnings"])

    def test_v1_is_review_only(self):
        row = self.row()
        del row["Completion"]
        self.assertFalse(self.review(row)["activities"])
        self.assertEqual(week.load_tracker(ROOT / "skills/job-search/assets/tracker.xlsx")[0], "core-v2")


class LeadTests(unittest.TestCase):
    job = dict(provider="ashby", employer="Museum", title="Visitor Services Coordinator",
               ref="one", location="Remote Canada only", body="No SQL experience required.")
    config = dict(titles=["Visitor Coordinator"], skills=["SQL"], locations=["Remote", "Chicago"])

    def test_constraints_and_optional_skills(self):
        jobs = [self.job, dict(self.job, location="Chicago", body="SQL required", ref="two")]
        hits = leads.shortlist(self.config, jobs)
        self.assertEqual([j["matched_skills"] for j in hits], [["SQL"], []])
        self.assertTrue(hits[1]["review_location"])
        self.assertEqual(len(leads.shortlist(dict(self.config, exclude_locations=["Canada"]), jobs)), 1)
        with self.assertRaises(ValueError):
            leads.shortlist({"titles":"Visitor Coordinator"}, jobs)
        with self.assertRaises(ValueError):
            leads.validate({"boards":{"ashby":{"Demo":4}}})
        listing = dict(self.job, location="Canada / Remote")
        self.assertFalse(leads.shortlist({"exclude_locations":["Canada"]}, [listing]))
        listing["location"] += " / Chicago"
        self.assertEqual(leads.shortlist({"exclude_locations":["Canada"]}, [listing])[0]["matched_location"],
                         "Chicago")

    def test_contact_restrictions_precede_ranking(self):
        net = {"museum": {"Avery Demo", "Private Example"}}
        self.assertFalse(leads.shortlist({}, [self.job], net)[0]["connections"])
        def test(status):
            tabs = {"Network": ({"Name", "Employer", "Contact preference"}, [(2, {
                "Name":"Avery Demo", "Employer":"Museum", "Contact preference":"Open"})]),
                "Outreach": ({"Recipient", "Employer", "Status"}, [(2, {
                "Recipient":"Avery Demo", "Employer":"Museum", "Status":status})])}
            return leads.shortlist({}, [self.job], net, decisions=leads.restrictions(tabs, {}))[0]
        for flag in ("Hold", "Do not contact", "Declined"):
            self.assertFalse(test(flag)["connections"])
        self.assertEqual(test(""), test("Closed"))
        self.assertEqual(test("")["connections"], ["Avery Demo"])

    def test_bad_row_preserves_good_posting(self):
        with patch.object(leads, "build_opener") as mocked:
            mocked.return_value.open.return_value.__enter__.return_value.read.return_value = (
                b'{"jobs":[{"id":"1","title":"Educator","jobUrl":"https://example.org/job"},null]}')
            result = leads.discover({"ashby":{"Museum":"demo"}})
        self.assertEqual(len(result["jobs"]), 1)
        self.assertTrue(result["warnings"])
