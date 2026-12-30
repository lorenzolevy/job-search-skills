"""Build and inspect both standalone skills from a clean, reviewed Git commit."""
import hashlib
import io
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
COMMON = ("SKILL.md", "agents/openai.yaml", "scripts/workbooks.py")
ASSETS = {
    "job-search": (
        "assets/accomplishments-template.md", "references/accomplishments.md",
        "assets/profile-template.md", "assets/search-template.json", "assets/tracker.xlsx",
        "references/applications.md", "references/leads.md", "references/tracker.md",
        "scripts/leads.py", "scripts/skill_matching.py", "scripts/setup_search.py", "scripts/migrate.mjs",
    ),
    "unemployment-assistant": ("assets/oregon.xlsx", "scripts/week.py"),
}
REPO_FILES = {
    ".gitattributes", ".gitignore", "README.md", "CONTRIBUTING.md",
    "tools/build-templates.mjs", "tools/package_skills.py", "tests/test_skills.py",
    "tests/test_reliability.py", "tests/test_release.py", "tests/test_transfer.py",
    ".github/workflows/check.yml",
}
SKILL_FILES = {f"skills/{skill}/{name}" for skill, files in ASSETS.items()
               for name in COMMON + files}
# Update pins only after reviewing independently generated, empty starter assets.
APPROVED = {
    "skills/job-search/assets/accomplishments-template.md": "86593af5237d16fd79ba3281c761d4c452b63d8b8aa21089912c401e2e2f6c49",
    "skills/job-search/assets/profile-template.md": "1c61b0065ff84098f3a4ebd544b8b80b1142cce3bf56cabf0fc55542e8e1623d",
    "skills/job-search/assets/search-template.json": "a6454e743c5c2bd25f4647c3a062a274ac8e28372a1a3d6ffe6ec1925cab23b7",
    "skills/job-search/assets/tracker.xlsx": "ac620b4afafbbdc0898ee1da5e4fd8be18e126bb711e681e6353aa214d6ee239",
    "skills/unemployment-assistant/assets/oregon.xlsx": "c629607def135cc05fb54a3609d9bb2deb0bca74a63631ea9f2ba9e4e39af30e"
}

SENSITIVE = re.compile(
    r"(?i)(?:[a-z]:[\\/]+users[\\/]|/(?:home|users)/)[^\s<>]+"
    r"|[a-z0-9._%+-]+@(?!example\.(?:org|com|net)\b)[a-z0-9.-]+\.[a-z]{2,}"
    r"|\b(?:gh[pousr]_|github_pat_|sk-)[a-z0-9_-]{16,}"
    r"|BEGIN (?:\w+ )?PRIVATE KEY|\b\d{3}[-. ]\d{3}[-. ]\d{4}\b"
    r"|\b\d{3}-\d{2}-\d{4}\b"
)


def scan(text, name):
    if SENSITIVE.search(text) or "\0" in text:
        raise ValueError("Review possible private information in " + name)


def check_book(data, name):
    # Inspect every XML part, including unused strings and relationship targets.
    with ZipFile(io.BytesIO(data)) as book:
        parts = book.namelist()
        if len(set(parts)) != len(parts) or book.comment or book.testzip():
            raise ValueError("Unexpected workbook archive structure")
        if sum(p.file_size for p in book.infolist()) > 40_000_000:
            raise ValueError("Unexpected template size")
        for part in parts:
            if not re.fullmatch(
                    r"\[Content_Types\]\.xml|_rels/\.rels|xl/(?:workbook|styles|sharedStrings|"
                    r"theme/theme1|tables/table\d+|worksheets/sheet\d+)\.xml|"
                    r"xl/(?:_rels/workbook|worksheets/_rels/sheet\d+)\.xml\.rels", part):
                raise ValueError("Unexpected workbook content or metadata")
            text = book.read(part).decode("utf-8")
            scan(text, name)
            root = ET.fromstring(text)
            scan("".join(root.itertext()), name)
            for el in root.iter():
                if (el.get("TargetMode") == "External"
                        or (el.tag.endswith("}sheet") and el.get("state", "visible") != "visible")
                        or el.get("hidden", "0").lower() in ("1", "true")
                        or el.get("t") == "e" or el.tag.endswith("}hyperlink")):
                    raise ValueError("Hidden, linked or invalid template data")
            if not re.fullmatch(r"xl/worksheets/sheet\d+\.xml", part):
                continue
            if name.endswith("tracker.xlsx") and part.endswith("/sheet1.xml"):
                continue  # Approved summary labels and formulas are covered by the pin.
            for row in root.findall("{*}sheetData/{*}row"):
                if row.get("r") == "1":
                    continue
                for cell in row.findall("{*}c"):
                    helper = (name.endswith("tracker.xlsx") and part.endswith("/sheet3.xml")
                              and re.fullmatch(r"Q\d+", cell.get("r", ""))
                              and cell.find("{*}f") is not None)
                    if not helper and any(cell.itertext()):
                        raise ValueError("Unexpected data in a starter worksheet")


def validate(files):
    if set(files) != REPO_FILES | SKILL_FILES:
        raise ValueError("Unexpected or missing tracked files. Review the release manifest.")
    if {f for f in files if "/assets/" in f} != set(APPROVED):
        raise ValueError("Every starter asset needs explicit review")
    for name, data in files.items():
        if name.endswith(".xlsx"):
            check_book(data, name)
        else:
            text = data.decode("utf-8")
            scan(text, name)
            if name.endswith(".md"):
                for link in re.findall(r"\]\(([^()\n ]+)\)", text):
                    if link.startswith("https://"):
                        continue
                    dest = (ROOT / name).parent.joinpath(link).resolve()
                    if dest.relative_to(ROOT).as_posix() not in files:
                        raise ValueError("Missing local link in " + name)
        if name in APPROVED and hashlib.sha256(data).hexdigest() != APPROVED[name]:
            raise ValueError("Unapproved starter asset " + name)
    if files["skills/job-search/scripts/workbooks.py"] != files[
            "skills/unemployment-assistant/scripts/workbooks.py"]:
        raise ValueError("Synchronize both workbook readers")


def git(*args):
    result = subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True)
    if result.returncode:
        raise ValueError("Expected a readable Git checkout")
    return result.stdout


def clean_commit():
    if Path(git("rev-parse", "--show-toplevel").decode().strip()).resolve() != ROOT:
        raise ValueError("Release from the project root")
    if git("status", "--porcelain", "--untracked-files=all"):
        raise ValueError("Release requires a clean checkout")
    return git("rev-parse", "HEAD").decode().strip()


def committed_files(commit):
    files = {}
    for entry in git("ls-tree", "-rz", commit).split(b"\0"):
        if not entry:
            continue
        meta, name = entry.decode("utf-8").split("\t", 1)
        path = ROOT / name
        if (meta.split()[0] not in ("100644", "100755") or path.resolve() != path
                or name not in REPO_FILES | SKILL_FILES or not path.is_file()):
            raise ValueError("Only reviewed regular files can be released")
        data = git("show", commit + ":" + name)
        if path.read_bytes() != data:
            raise ValueError("Working copy differs from the commit")
        files[name] = data
    return files


def verify_archive(archive, skill, files):
    expected = {p.removeprefix("skills/"): data for p, data in files.items()
                if p.startswith("skills/" + skill + "/")}
    with ZipFile(archive) as z:
        if (not expected or sorted(z.namelist()) != sorted(expected) or z.testzip()
                or z.comment or any(i.comment or i.extra for i in z.infolist())
                or any(z.read(p) != data for p, data in expected.items())):
            raise ValueError("Archive does not match the approved commit")


def package(destination):
    commit = clean_commit()
    files = committed_files(commit)
    validate(files)
    subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests"],
                   check=True, cwd=ROOT)
    if clean_commit() != commit:
        raise ValueError("Checkout changed during verification")
    if destination.is_symlink():
        raise ValueError("Use a local distribution folder")
    destination.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=destination) as tmp:
        for skill, names in ASSETS.items():
            archive = Path(tmp) / (skill + ".zip")
            with ZipFile(archive, "w", compression=ZIP_DEFLATED) as out:
                for name in COMMON + names:
                    key = f"{skill}/{name}"
                    out.writestr(key, files["skills/" + key])
            verify_archive(archive, skill, files)
        for skill in ASSETS:
            final = destination / (skill + ".zip")
            (Path(tmp) / final.name).replace(final)
            verify_archive(final, skill, files)
            print(final.name, hashlib.sha256(final.read_bytes()).hexdigest(), commit)


if __name__ == "__main__":
    package(ROOT / "dist")
