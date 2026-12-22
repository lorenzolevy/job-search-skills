"""Read local Excel rows without evaluating formulas or following external links."""
import posixpath
import re
import xml.etree.ElementTree as ET
from zipfile import ZipFile, BadZipFile

FORMULA = "[formula - verify]"


def cell_text(cell, strings):
    if cell.find("{*}f") is not None or cell.get("t") == "e":
        return FORMULA
    if cell.get("t") == "inlineStr":
        return "".join(n.text or "" for n in cell.findall(".//{*}t")).strip()
    value = cell.findtext("{*}v", "") or ""
    return (strings[int(value)] if cell.get("t") == "s" else value).strip()


def sheets(path, wanted):
    """Return only requested tabs as (column names, nonblank numbered records)."""
    result = {}
    try:
        with ZipFile(path) as book:
            if sum(p.file_size for p in book.infolist()) > 80_000_000:
                raise ValueError("Use a smaller local export.")
            xml = lambda part: ET.fromstring(book.read(part))
            data = xml("xl/workbook.xml")
            props = data.find("{*}workbookPr")
            if props is not None and props.get("date1904", "").lower() in ("true", "1"):
                raise ValueError("Verify dates manually for 1904 workbooks.")
            rels = {rel.get("Id"): rel for rel in xml("xl/_rels/workbook.xml.rels")}
            strings = []
            if "xl/sharedStrings.xml" in book.namelist():
                strings = ["".join(t.text or "" for t in si.findall(".//{*}t"))
                           for si in xml("xl/sharedStrings.xml")]
            for tab in data.findall("{*}sheets/{*}sheet"):
                name = tab.get("name")
                if name not in wanted:
                    continue
                link = rels[next(v for k, v in tab.attrib.items() if k.endswith("}id"))]
                target = posixpath.normpath(posixpath.join("xl", link.get("Target"))).lstrip("/")
                if link.get("TargetMode") == "External" or not target.startswith("xl/worksheets/"):
                    raise ValueError("Expected a local worksheet.")
                header, records = {}, []
                for row in xml(target).findall("{*}sheetData/{*}row"):
                    n = int(row.get("r"))
                    cells = {re.sub(r"\d", "", c.get("r")): cell_text(c, strings)
                             for c in row.findall("{*}c")}
                    if n == 1:
                        header = {col: v for col, v in cells.items() if v}
                        if len(header) != len(set(header.values())):
                            raise ValueError("Duplicate headers on " + name)
                    elif any(cells.values()):
                        records.append((n, {h: cells.get(col, "") for col, h in header.items()}))
                if not header:
                    raise ValueError("Missing header on " + name)
                result[name] = set(header.values()), records
    except (BadZipFile, ET.ParseError, KeyError, IndexError, StopIteration, TypeError) as exc:
        raise ValueError("Unreadable tracker. Check your workbook before continuing.") from exc
    return result
