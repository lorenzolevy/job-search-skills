"""Read a Sunday–Saturday search log. Never file a claim or determine eligibility."""
import argparse
from collections import defaultdict
from datetime import date, datetime, timedelta
import json
from pathlib import Path
import re
from workbooks import FORMULA, sheets

COLUMNS = ("Date", "Employer", "Role", "Action", "Details", "Method", "Outcome",
           "Location", "Posting ID", "Contact", "Evidence", "Action ID")
EXTRA = ("Completion", "Contact type", "Business phone", "Business address")
LEGACY = {"Date", "Classification", "Activity or details", "Employer", "Position",
          "Location", "Method", "Outcome", "Posting ID", "Phone", "Address",
          "Contact person", "Week if undated"}
SKIP = {"draft", "admin", "status change", "confirmation", "receipt", "reminder"}
CONTACTS = {"application", "job inquiry", "interview"}
OTHER = {"resume update", "listing review", "networking", "workshop", "other search"}
PENDING = re.compile(r"\b(scheduled|planned|pending|next week|reminder|draft|cancelled|canceled|"
                     r"postponed|not (?:yet )?(?:sent|submitted|completed|held|applied)|"
                     r"no[- ]show|invited|upcoming|will apply|to do|automatic confirmation|automated confirmation|confirmation only)\b", re.I)


def norm(value):
    return " ".join(str(value or "").casefold().split())


def employer_key(value):
    return re.sub(r"\s+(?:inc|llc|ltd|corporation|incorporated|corp)$", "",
                  re.sub(r"[\W_]+", " ", norm(value)).strip())


def selected_tracker(path, label):
    path = Path(path).expanduser()
    if path.is_symlink():
        raise ValueError("Select the local workbook directly")
    path = path.resolve()
    settings = path.parent / "workspace.json"
    if settings.is_symlink():
        raise ValueError("Use local workspace settings")
    if settings.exists():
        cfg = json.loads(settings.read_text(encoding="utf-8"))
        if (not isinstance(cfg, dict) or cfg.get("version") != 1 or not label
                or cfg.get("label") != label or cfg.get("paused") is not False):
            raise ValueError("Check the active workspace, matching --label and pause setting")
    elif label:
        raise ValueError("No workspace label available. Verify the selected folder")
    return load_tracker(path)


def load_tracker(path):
    tabs = sheets(path, {"Activity", "Work search"})
    head, data = tabs.get("Activity", (set(), []))
    if set(COLUMNS) <= head:
        if head.intersection(EXTRA) and not set(EXTRA) <= head:
            raise ValueError("Incomplete v2 Activity header. Check the tracker before review.")
        version = "core-v2" if set(EXTRA) <= head else "core-v1"
        return version, [(n, {k: r.get(k, "") for k in COLUMNS + EXTRA}) for n, r in data
                         if any(r.get(k) for k in COLUMNS + EXTRA)]
    old, rows = tabs.get("Work search", (set(), []))
    if not LEGACY <= old:
        raise ValueError("Unrecognized tracker. Review the original manually.")
    # The combined tracker uses a separate log. Never count its timeline as well.
    mapped = []
    for n, row in rows:
        if not any(row.get(k) for k in LEGACY) or norm(row["Classification"]) == "excluded":
            continue
        direct = norm(row["Classification"]) == "direct contact"
        method = norm(row["Method"])
        action = "Interview" if "recruiter" in method else "Job inquiry"
        if "application" in method:
            action = "Application"
        item = {k: row.get(k, "") for k in COLUMNS}
        item.update({"Action ID": f"legacy-{n}", "Role": row["Position"],
                     "Action": action if direct else "Other search",
                     "Details": row["Activity or details"], "Contact": row["Contact person"],
                     "Business phone": row["Phone"], "Business address": row["Address"],
                     "Completion": "Review", "Contact type": "Direct" if direct else "Review",
                     "Week if undated": row["Week if undated"]})
        mapped.append((n, item))
    return "combined-v1", mapped


def read_activity(path):
    yield from load_tracker(path)[1]


def event_date(value):
    value = str(value).strip()
    if re.fullmatch(r"\d{1,7}(?:\.\d+)?", value):
        day = int(float(value))
        if day < 1:
            raise ValueError("Invalid Excel day")
        return date(1899, 12, 30) + timedelta(days=day)
    return datetime.fromisoformat(value.replace("Z", "+00:00")).date()


def review(rows, start):
    if start.weekday() != 6:
        raise ValueError("Supply a Sunday in YYYY-MM-DD format.")
    end = start + timedelta(days=6)
    result = dict(sunday=start.isoformat(), saturday=end.isoformat(),
                  activities=[], verify=[], excluded=[])
    issues = defaultdict(list)
    ids, events = defaultdict(list), defaultdict(list)
    candidates, excluded = {}, {}
    for n, raw in rows:
        r = {k: str(v or "").strip() for k, v in raw.items()}
        action, status = norm(r.get("Action")), norm(r.get("Completion"))
        key = norm(r.get("Action ID"))
        try:
            day = event_date(r.get("Date", ""))
        except (ValueError, OverflowError):
            if action in SKIP or status in {"excluded", "canceled", "cancelled"}:
                continue
            if r.get("Week if undated"):
                try:
                    if event_date(r["Week if undated"]) != start:
                        continue
                except (ValueError, OverflowError):
                    pass
            issues[n].append("Confirm missing or invalid date")
            if key:
                ids[key].append(n)
            continue
        if key:
            ids[key].append(n)
        if not start <= day <= end:
            continue
        if action in SKIP or status in {"excluded", "canceled", "cancelled"}:
            excluded[n] = "Administrative, canceled or excluded"
            continue
        r["Date"] = day.isoformat()
        candidates[n] = r
        if not key:
            issues[n].append("Missing Action ID")
        if status != "completed" or PENDING.search(r.get("Outcome", "") + " " + r.get("Details", "")):
            issues[n].append("Confirm completion and outcome")
        if action not in CONTACTS | OTHER:
            issues[n].append("Verify activity type")
        category = norm(r.get("Contact type"))
        if category not in {"direct", "other"}:
            issues[n].append("Verify direct or other classification")
        if action in {"application", "job inquiry"} and category != "direct":
            issues[n].append("Confirm employer contact")
        if action in OTHER and category == "direct":
            issues[n].append("Verify basis for direct contact")
        if category == "direct":
            missing = [k for k in ("Employer", "Role", "Method", "Outcome", "Location")
                       if not r.get(k)]
            if not r.get("Posting ID") and not (r.get("Business phone") and r.get("Business address")):
                missing.append("posting ID or business details")
            if "recruiter" in norm(r.get("Method")) and not r.get("Contact"):
                missing.append("recruiter")
            if not employer_key(r.get("Employer")):
                missing.append("employer identity")
            if missing:
                issues[n].append("Check " + ", ".join(missing))
        elif not r.get("Details"):
            issues[n].append("Missing activity details")
        if any(value == FORMULA for field, value in r.items() if field != "Evidence"):
            issues[n].append("Verify computed fields")
        identity = (employer_key(r.get("Employer")), norm(r.get("Posting ID")) or norm(r.get("Role")))
        if action == "application":
            fingerprint = (action, *identity)
        elif action in CONTACTS:
            fingerprint = (action, day, *identity, norm(r.get("Contact")), norm(r.get("Method")))
        else:
            fingerprint = (action, day, *identity, norm(r.get("Details")))
        events[fingerprint].append(n)

    for groups, label in [(ids, "Conflicting Action ID"), (events, "Possible duplicate")]:
        for group in groups.values():
            if len(group) > 1:
                for n in group:
                    if n in candidates:
                        issues[n].append(f"{label} in rows {group}")
    employers = set()
    direct = 0
    for n, item in candidates.items():
        if n in issues:
            continue
        result["activities"].append({"row": n, **item})
        if norm(item.get("Contact type")) == "direct":
            direct += 1
            employers.add(employer_key(item["Employer"]))
    result["verify"] = [[n, ". ".join(v)] for n, v in sorted(issues.items())]
    result["excluded"] = [[n, why] for n, why in sorted(excluded.items())]
    result["counts"] = {"completed": len(result["activities"]), "direct": direct,
                        "distinct_employers": len(employers), "review": len(issues)}
    result["warnings"] = []
    if direct > len(employers):
        result["warnings"].append("Repeated employer. Review distinct employer coverage.")
    if len(employers) < 2:
        result["warnings"].append("Fewer than two distinct employers. Check individual instructions.")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tracker")
    parser.add_argument("sunday", type=date.fromisoformat)
    parser.add_argument("--label")
    args = parser.parse_args()
    try:
        schema, data = selected_tracker(args.tracker, args.label)
        report = review(data, args.sunday)
        if schema != "core-v2":
            report["warnings"].append("Prior format. Confirm completion and classification manually.")
        print(json.dumps({"schema": schema, **report}, indent=2))
    except (ValueError, OSError, OverflowError) as exc:
        parser.error(str(exc))
