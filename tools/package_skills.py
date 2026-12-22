"""Build portable, allowlisted skill archives without personal workspace files."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
COMMON = ("SKILL.md", "agents/openai.yaml")
ASSETS = {
    "job-search": (
        "assets/accomplishments-template.md", "references/accomplishments.md",
        "assets/profile-template.md", "assets/search-template.json", "assets/tracker.xlsx",
        "references/applications.md", "references/leads.md", "references/tracker.md",
        "scripts/leads.py", "scripts/setup_search.py",
    ),
    "unemployment-assistant": ("assets/oregon.xlsx", "scripts/week.py"),
}


def package(destination):
    destination.mkdir(exist_ok=True, parents=True)
    for skill, files in ASSETS.items():
        folder = ROOT / "skills" / skill
        archive = destination / (skill + ".zip")
        with ZipFile(archive, "w", compression=ZIP_DEFLATED) as out:
            for name in COMMON + files:
                path = folder / name
                if path.is_symlink() or not path.resolve().is_relative_to(folder.resolve()):
                    raise ValueError(f"Expected a local distribution file: {name}")
                out.writestr(f"{skill}/{name}", path.read_bytes())
        print(archive.name)


if __name__ == "__main__":
    package(ROOT / "dist")
