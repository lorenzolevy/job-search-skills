"""Create private starter files without replacing a user's data."""
import argparse
import json
import os
import tempfile
from workbooks import sheets
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
FILES = {
    "tracker.xlsx": "Job Search Tracker.xlsx",
    "profile-template.md": "profile.md",
    "search-template.json": "search.json",
    "accomplishments-template.md": "accomplishments.md",
}


SETTINGS = "workspace.json"
STEPS = {"unasked", "skipped", "deferred", "enabled"}


def validate_path(folder):
    folder = Path(folder).expanduser().resolve()
    if folder == SKILL or SKILL in folder.parents or any(
            (p / ".git").exists() for p in (folder, *folder.parents)):
        raise ValueError("Choose a private folder outside Git and the skill installation.")
    return folder


def read_settings(folder, label=None):
    f = folder / SETTINGS
    if f.is_symlink() or (f.exists() and not f.is_file()):
        raise ValueError("Invalid workspace settings path")
    if not f.exists():
        return None
    cfg = json.loads(f.read_text(encoding="utf-8"))
    if (not isinstance(cfg, dict) or cfg.get("version") != 1
            or not isinstance(cfg.get("paused"), bool) or not cfg.get("label")
            or cfg.get("optional_step") not in STEPS):
        raise ValueError("Unrecognized settings. Check the private folder.")
    if label != cfg["label"]:
        raise ValueError("Confirm the active candidate with the matching --label before reading.")
    return cfg


def schema(path):
    tabs = sheets(path, {"Activity", "Work search"})
    headers = tabs.get("Activity", (set(), []))[0]
    if {"Action ID", "Action", "Employer", "Date", "Details", "Evidence"} <= headers:
        fields = {"Completion", "Contact type", "Business phone", "Business address"}
        if fields <= headers:
            return "core-v2"
        if not fields.intersection(headers):
            return "core-v1"
    if {"Classification", "Activity or details"} <= tabs.get("Work search", (set(), []))[0]:
        return "combined-v1"
    raise ValueError("Unknown tracker format. Preserve the original and check column mapping.")


def setup(folder, label=None, optional_step=None, paused=None):
    folder = validate_path(folder)
    targets = [folder / dst for dst in FILES.values()] + [folder / SETTINGS]
    if any(p.is_symlink() or (p.exists() and not p.is_file()) for p in targets):
        raise ValueError("A workspace filename is occupied by a directory or link.")
    if label is not None and (not label.strip() or label != label.strip() or len(label) > 80):
        raise ValueError("Use a short, non-empty workspace label.")
    if optional_step is not None and optional_step not in STEPS:
        raise ValueError("Unknown optional step")
    if not label and folder.exists() and any(folder.iterdir()):
        if all(p.exists() for p in targets) and optional_step is None and paused is None:
            print("Existing workspace kept. Supply --label to review or change settings.")
            return
        raise ValueError("Confirm the owner of this folder with --label.")
    previous = read_settings(folder, label)
    version = schema(targets[0]) if targets[0].exists() else "core-v2"
    if version == "combined-v1":
        raise ValueError("Combined tracker detected. Use a new folder for a portable copy.")
    settings = dict(previous or {"version": 1, "label": label or folder.name,
                                 "optional_step": "unasked", "paused": False})
    settings["tracker"] = version
    if optional_step is not None:
        settings["optional_step"] = optional_step
    if paused is not None:
        settings["paused"] = paused
    sources = {folder / dst: (SKILL / "assets" / src).read_bytes()
               for src, dst in FILES.items() if not (folder / dst).exists()}
    folder.mkdir(parents=True, exist_ok=True, mode=0o700)
    created = []
    try:
        for dest, data in sources.items():
            with dest.open("xb") as out:
                created.append(dest)
                out.write(data)
        if previous != settings:
            payload = json.dumps(settings, indent=2) + "\n"
            if previous is None:
                with targets[-1].open("x", encoding="utf-8") as out:
                    created.append(targets[-1])
                    out.write(payload)
            else:
                with tempfile.TemporaryDirectory(dir=folder) as tmp:
                    updated = Path(tmp) / SETTINGS
                    updated.write_text(payload, encoding="utf-8")
                    if read_settings(folder, label) != previous:
                        raise ValueError("Settings changed during setup. Retry.")
                    os.replace(updated, targets[-1])
    except Exception:
        for p in created:
            p.unlink(missing_ok=True)
        raise
    print("Tracker", version, "- created", len(created), "files. Existing candidate data retained.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder")
    parser.add_argument("--label")
    parser.add_argument("--optional-step", choices=sorted(STEPS))
    parser.add_argument("--paused", action=argparse.BooleanOptionalAction, default=None)
    args = parser.parse_args()
    try:
        setup(args.folder, args.label, args.optional_step, args.paused)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
