"""Exercise release checks with synthetic inputs and no GitHub access."""
from io import BytesIO
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import package_skills as release


class ReleaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = {p: (ROOT / p).read_bytes() for p in release.REPO_FILES | release.SKILL_FILES}

    def test_starter_assets_and_links(self):
        release.validate(self.files)

    def test_marked_profile_and_unlisted_file_rejected(self):
        profile = "skills/job-search/assets/profile-template.md"
        for name in [profile, "skills/job-search/private.md"]:
            with self.subTest(name=name), self.assertRaises(ValueError):
                release.validate({**self.files, name: b"Fictional personal marker"})

    def test_hidden_data_and_unused_shared_strings_rejected(self):
        template = "skills/unemployment-assistant/assets/oregon.xlsx"
        for target in ["docProps/custom.xml", "xl/sharedStrings.xml", "xl/workbook.xml",
                       "xl/_rels/workbook.xml.rels", "xl/worksheets/sheet1.xml"]:
            output = BytesIO()
            with ZipFile(BytesIO(self.files[template])) as src, ZipFile(output, "w") as dst:
                for part in src.namelist():
                    data = src.read(part)
                    if part == target:
                        if part.endswith("sharedStrings.xml"):
                            marker = b"<x:si><x:t>example@" + b"invalid.test</x:t></x:si>"
                            data = data.replace(b" />", b">" + marker + b"</x:sst>")
                            self.assertIn(marker, data)
                        elif part.endswith(".rels"):
                            data = data.replace(b"Target=", b'TargetMode="External" Target=', 1)
                        elif part.endswith("workbook.xml"):
                            data = data.replace(b"sheetId=", b'state="hidden" sheetId=', 1)
                        else:
                            data = data.replace(b"</x:sheetData>", b'<x:row r="3"><x:c r="A3"><x:v>7</x:v>'
                                                 b'</x:c></x:row></x:sheetData>')
                    dst.writestr(part, data)
                if target.startswith("docProps/"):
                    dst.writestr(target, b"<fictional/>")
            with self.subTest(part=target), self.assertRaises(ValueError):
                release.check_book(output.getvalue(), template)

    def test_incomplete_or_altered_archive_rejected(self):
        for change in ("extra", "changed", "missing"):
            archive = BytesIO()
            with ZipFile(archive, "w") as out:
                for path, data in self.files.items():
                    if path.startswith("skills/unemployment-assistant/"):
                        if path.endswith("SKILL.md"):
                            if change == "missing":
                                continue
                            if change == "changed":
                                data += b"marker"
                        out.writestr(path.removeprefix("skills/"), data)
                if change == "extra":
                    out.writestr("other", b"marker")
            with self.subTest(change=change), self.assertRaises(ValueError):
                release.verify_archive(archive, "unemployment-assistant", self.files)

    def test_dirty_checkout_stops_before_build(self):
        with patch.object(release, "git", side_effect=[str(ROOT).encode(), b"M README.md"]):
            with self.assertRaisesRegex(ValueError, "clean checkout"):
                release.clean_commit()
