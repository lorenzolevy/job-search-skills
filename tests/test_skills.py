"""Offline checks. No account or user workspace is needed."""
import io
import json
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from contextlib import redirect_stdout
from datetime import date
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / "skills/job-search"
OREGON = ROOT / "skills/unemployment-assistant"
sys.path[:0] = [str(x / "scripts") for x in (CORE, OREGON)]
import leads
import setup_search
import week


class StarterTests(unittest.TestCase):
    def test_private_repeatable_setup(self):
        with tempfile.TemporaryDirectory() as d, redirect_stdout(io.StringIO()):
            folder = Path(d) / "My search"
            setup_search.setup(folder)
            self.assertEqual(set(p.name for p in folder.iterdir()),
                             set(setup_search.FILES.values()) | {setup_search.SETTINGS})
            profile = folder / "profile.md"
            profile.write_text("Museum educator", encoding="utf-8")
            setup_search.setup(folder)
            self.assertEqual(profile.read_text(encoding="utf-8"), "Museum educator")
            book = folder / "Job Search Tracker.xlsx"
            self.assertEqual(list(week.read_activity(book)), [])
            self.assertFalse(any(json.loads((folder / "search.json").read_text())["boards"].values()))

    def test_reject_git_and_skill_folders(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / ".git").mkdir()
            for loc in [Path(d) / "private", CORE / "junk"]:
                with self.assertRaises(ValueError):
                    setup_search.setup(loc)

    def test_existing_search_gains_blank_bank_once(self):
        with tempfile.TemporaryDirectory() as d, redirect_stdout(io.StringIO()):
            folder = Path(d) / "Returning candidate"
            folder.mkdir()
            previous = {
                "profile.md": b"Museum educator, led school visits.",
                "search.json": b'{"titles":["Museum educator"]}',
                "Job Search Tracker.xlsx": (CORE / "assets/tracker.xlsx").read_bytes(),
            }
            for name, content in previous.items():
                (folder / name).write_bytes(content)
            setup_search.setup(folder, label="Educator")
            bank = folder / "accomplishments.md"
            self.assertEqual(bank.read_bytes(),
                             (CORE / "assets/accomplishments-template.md").read_bytes())
            story = "## A001 · School visits\nCoordinated visits with two other educators."
            bank.write_text(story, encoding="utf-8")
            setup_search.setup(folder)
            self.assertEqual(bank.read_text(encoding="utf-8"), story)
            for name, content in previous.items():
                self.assertEqual((folder / name).read_bytes(), content)
            other = Path(d) / "Another candidate"
            setup_search.setup(other)
            self.assertNotIn(story, (other / "accomplishments.md").read_text(encoding="utf-8"))

    def test_blank_templates(self):
        for file, names in [(CORE / "assets/tracker.xlsx",
                            ["Overview", "Opportunities", "Activity", "Leads", "Network", "Outreach"]),
                           (OREGON / "assets/oregon.xlsx", ["UI weeks", "Pay review"])]:
            with ZipFile(file) as book:
                wb = ET.fromstring(book.read("xl/workbook.xml"))
                self.assertEqual([s.get("name") for s in wb.findall("{*}sheets/{*}sheet")], names)
                for i, name in enumerate(names, 1):
                    sheet = ET.fromstring(book.read(f"xl/worksheets/sheet{i}.xml"))
                    self.assertFalse(sheet.findall('.//{*}c[@t="e"]'))
                    if name == "Overview":
                        self.assertEqual(len(sheet.findall(".//{*}f")), 3)
                        continue
                    for row in sheet.findall(".//{*}sheetData/{*}row")[1:]:
                        self.assertFalse(row.findall(".//{*}v") or row.findall(".//{*}is"))
                self.assertFalse(any("externalLinks" in path or "vbaProject" in path
                                     for path in book.namelist()))


class LeadTests(unittest.TestCase):
    def test_procurement_with_referral(self):
        config = dict(titles=["Buyer"], locations=["Remote", "Chicago"],
                      skills=["forecasting", "inventory"], exclude_titles=["Intern"])
        a = leads.listing("ashby", "Mills", dict(id="a", title="Buyer",
                          jobUrl="https://example.org/a", location="Chicago",
                          descriptionPlain="Inventory and forecasting"))
        b = leads.listing("greenhouse", "Depot", dict(id=2, title="Associate Buyer",
                          absolute_url="https://example.org/b", location={"name": "Remote"},
                          content="&lt;p&gt;Inventory&lt;/p&gt;"))
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "Connections.csv"
            path.write_text("Notes\n\nFirst Name,Last Name,Company,Email Address\n"
                            "Avery,Sample,The Depot,private@example.org\n", encoding="utf-8-sig")
            network = leads.contacts(path, {"the depot": "depot"})
        rows = leads.shortlist(config, [a, b, b, dict(b, ref="3", title="Buyer Intern"),
                                         dict(a, ref="4", title="Nurse")], network,
                                decisions=({("depot", "avery sample")}, set(), set()))
        self.assertEqual([r["employer"] for r in rows], ["Depot", "Mills"])
        self.assertEqual(rows[0]["connections"], ["Avery Sample"])
        self.assertEqual(rows[0]["matched_skills"], ["inventory"])
        self.assertNotIn("private@", json.dumps(rows))

    def test_reject_unlisted_or_invalid(self):
        self.assertIsNone(leads.listing("ashby", "Sample", {"isListed": False}))
        self.assertIsNone(leads.listing("ashby", "Sample",
                          dict(id=1, title="Buyer", jobUrl="file:///local")))
        for provider, token in [("other", "a"), ("ashby", "../bad")]:
            with self.assertRaises(ValueError):
                leads.fetch(provider, "Sample", token)

    def test_failed_feed_is_visible(self):
        with patch.object(leads, "fetch", side_effect=[OSError("offline"), [{"ref": "1"}]]):
            result = leads.discover({"ashby": {"A": "a", "B": "b"}})
        self.assertIn("A (ashby)", result["errors"])
        self.assertEqual(len(result["jobs"]), 1)

    def test_offline_does_not_fetch(self):
        with tempfile.TemporaryDirectory() as d, patch.object(leads, "fetch") as fetch:
            snapshot = Path(d) / "snapshot.json"
            snapshot.write_text('{"jobs":[]}', encoding="utf-8")
            args = ["leads.py", str(CORE / "assets/search-template.json"), "--offline", str(snapshot)]
            with patch.object(sys, "argv", args), redirect_stdout(io.StringIO()) as stream:
                self.assertEqual(leads.main(), 0)
            self.assertTrue(json.loads(stream.getvalue())["offline"])
            fetch.assert_not_called()


class WeekTests(unittest.TestCase):
    def test_boundaries_and_duplicates(self):
        def row(day, action, key):
            return {**dict.fromkeys(week.COLUMNS, ""), "Date": day, "Action": action,
                    "Action ID": key, "Details": "Test", "Completion":"Completed",
                    "Contact type":"Other"}
        rows = [row("2025-02-01", "Application", "before"),
                row("2025-02-02", "Application", "a"),
                row("2025-02-02", "Application", "a"),
                row("2025-02-04", "Draft", "b"),
                row("2025-02-08", "Resume update", "c"),
                row("2025-02-09", "Interview", "after"),
                row("", "Listing review", "undated")]
        result = week.review(enumerate(rows, 2), date(2025, 2, 2))
        self.assertEqual([r["Action ID"] for r in result["activities"]], ["c"])
        self.assertEqual([r[0] for r in result["verify"]], [3, 4, 8])
        self.assertEqual(len(result["excluded"]), 1)
        self.assertEqual(week.event_date("45690"), date(2025, 2, 2))
        with self.assertRaises(ValueError):
            week.review([], date(2025, 2, 3))


if __name__ == "__main__":
    unittest.main()
