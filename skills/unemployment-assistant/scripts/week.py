"""Read the job-search Activity sheet for one Oregon week. No writes or network."""
import argparse
import json
import posixpath
import re
import xml.etree.ElementTree as ET
from datetime import date, timedelta
from pathlib import Path
from zipfile import ZipFile, BadZipFile

COLUMNS = ("Date", "Employer", "Role", "Action", "Details", "Method", "Outcome",
           "Location", "Posting ID", "Contact", "Evidence", "Action ID")
SKIP = {"Draft", "Admin", "Status change"}


def cell_text(cell, strings):
    if cell.find("{*}f") is not None:
        return "[formula - verify]"
    if cell.get("t") == "inlineStr":
        return "".join(n.text or "" for n in cell.iter() if n.tag.endswith("}t"))
    value = cell.findtext("{*}v", "") or ""
    if cell.get("t") == "s":
        return strings[int(value)]
    return value.strip()


def read_activity(path):
    with ZipFile(path) as book:
        if sum(part.file_size for part in book.infolist()) > 80_000_000:
            raise ValueError("Use a smaller, private export of Activity.")
        workbook = ET.fromstring(book.read("xl/workbook.xml"))
        props = workbook.find("{*}workbookPr")
        if props is not None and props.get("date1904") in ("true", "1"):
            raise ValueError("Verify dates manually for 1904 workbooks.")
        sheets = {s.get("name"): s for s in workbook.findall("{*}sheets/{*}sheet")}
        if "Activity" not in sheets:
            raise ValueError("Expected an Activity sheet. Check the tracker version.")
        key = next(v for k, v in sheets["Activity"].attrib.items() if k.endswith("}id"))
        rels = ET.fromstring(book.read("xl/_rels/workbook.xml.rels"))
        link = next(r for r in rels if r.get("Id") == key)
        target = posixpath.normpath(posixpath.join("xl", link.get("Target"))).lstrip("/")
        if not target.startswith("xl/worksheets/") or link.get("TargetMode") == "External":
            raise ValueError("Expected a local worksheet.")
        strings = []
        if "xl/sharedStrings.xml" in book.namelist():
            strings = ["".join(t.text or "" for t in si.findall(".//{*}t"))
                       for si in ET.fromstring(book.read("xl/sharedStrings.xml"))]
        header = {}
        for row in ET.fromstring(book.read(target)).findall("{*}sheetData/{*}row"):
            n = int(row.get("r"))
            values = {re.sub(r"\d", "", c.get("r")): cell_text(c, strings)
                      for c in row.findall("{*}c")}
            if n == 1:
                header = {v: k for k, v in values.items()}
                if not set(COLUMNS).issubset(header):
                    raise ValueError("Activity headers differ. Review the sheet manually.")
            elif header:
                item = {name: values.get(header[name], "") for name in COLUMNS}
                if any(item.values()):
                    yield n, item
        if not header:
            raise ValueError("Missing Activity header.")


def event_date(value):
    if re.fullmatch(r"\d{1,7}(?:\.\d+)?", value):
        return date(1899, 12, 30) + timedelta(days=int(float(value)))
    return date.fromisoformat(value)


def review(rows, start):
    if start.weekday() != 6:
        raise ValueError("Supply a Sunday in YYYY-MM-DD format.")
    end = start + timedelta(days=6)
    result = dict(sunday=start.isoformat(), saturday=end.isoformat(),
                  activities=[], verify=[], excluded=[])
    keys, events = set(), set()
    for n, row in rows:
        if row["Action"] in SKIP:
            continue
        try:
            day = event_date(row["Date"])
        except (ValueError, OverflowError):
            result["verify"].append([n, "Confirm missing or invalid date"])
            continue
        if not start <= day <= end:
            continue
        key = row["Action ID"].strip().casefold()
        event = (day, *(row[field].casefold() for field in
                         ("Action", "Employer", "Role", "Posting ID", "Details")))
        if (key and key in keys) or event in events:
            result["excluded"].append([n, "Possible duplicate. Check the original."])
            continue
        events.add(event)
        if key:
            keys.add(key)
        missing = [k for k in ("Action", "Action ID") if not row[k]]
        if row["Action"] in {"Application", "Interview", "Job inquiry"}:
            missing += [k for k in ("Employer", "Role", "Method", "Outcome", "Location")
                        if not row[k]]
            if not row["Posting ID"]:
                missing.append("posting ID or business details")
        elif not row["Details"]:
            missing.append("Details")
        if missing:
            result["verify"].append([n, "Check " + ", ".join(missing)])
        if "[formula - verify]" in row.values():
            result["verify"].append([n, "Check formula fields manually"])
        result["activities"].append({"row": n, **row, "Date": day.isoformat()})
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tracker", type=Path)
    parser.add_argument("sunday", type=date.fromisoformat)
    args = parser.parse_args()
    try:
        print(json.dumps(review(read_activity(args.tracker), args.sunday), indent=2))
    except (ValueError, OSError, BadZipFile, ET.ParseError, KeyError, IndexError) as exc:
        parser.error(str(exc))
