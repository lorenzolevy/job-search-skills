"""Create private starter files without replacing a user's data."""
import argparse
import shutil
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
FILES = {
    "tracker.xlsx": "Job Search Tracker.xlsx",
    "profile-template.md": "profile.md",
    "search-template.json": "search.json",
    "accomplishments-template.md": "accomplishments.md",
}


def setup(folder):
    folder = Path(folder).expanduser().resolve()
    if folder == SKILL or SKILL in folder.parents or any(
            (p / ".git").exists() for p in (folder, *folder.parents)):
        raise ValueError("Choose a private folder outside Git and the skill installation.")
    folder.mkdir(parents=True, exist_ok=True, mode=0o700)
    for src, dst in FILES.items():
        target = folder / dst
        try:
            with (SKILL / "assets" / src).open("rb") as source, target.open("xb") as out:
                shutil.copyfileobj(source, out)
            print("Created", dst)
        except FileExistsError:
            print("Kept existing", dst)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder")
    try:
        setup(parser.parse_args().folder)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
