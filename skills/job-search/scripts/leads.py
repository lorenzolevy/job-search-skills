"""Preview public openings, ranked locally. Only board tokens go to providers."""
import argparse
import csv
import html
import json
import re
import sys
from setup_search import read_settings
from workbooks import FORMULA, sheets
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

ENDPOINTS = {
    "ashby": "https://api.ashbyhq.com/posting-api/job-board/{}?includeCompensation=true",
    "greenhouse": "https://boards-api.greenhouse.io/v1/boards/{}/jobs?content=true",
}


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def clean(value):
    return " ".join(str(value or "").split())


def matches(term, value):
    return bool(term and re.search(r"(?<!\w)" + re.escape(term) + r"(?!\w)", value, re.I))


def listing(provider, company, row):
    if row.get("isListed") is False:
        return None
    if provider == "ashby":
        url = row.get("jobUrl")
        locations = [row.get("location")] + [
            place.get("location") for place in row.get("secondaryLocations") or []]
        if row.get("isRemote") or row.get("workplaceType") == "Remote":
            locations.append("Remote")
        body = row.get("descriptionPlain")
        pay = (row.get("compensation") or {}).get("compensationTierSummary")
        published = row.get("publishedAt")
    else:
        url = row.get("absolute_url")
        locations = [(row.get("location") or {}).get("name")]
        body = re.sub(r"<[^>]+>", " ", html.unescape(row.get("content") or ""))
        pay = None
        published = row.get("first_published")
    url = clean(url)
    parsed = urlsplit(url)
    if (parsed.scheme != "https" or not parsed.hostname or parsed.username is not None
            or not clean(row.get("title")) or not row.get("id")):
        return None
    return dict(provider=provider, employer=company, title=clean(row["title"]),
                ref=str(row["id"]), url=url, location=clean(" / ".join(
                    dict.fromkeys(clean(x) for x in locations if x))),
                published=clean(published), pay=clean(pay), body=clean(body))


def fetch(provider, company, token, warnings=None):
    if provider not in ENDPOINTS or not re.fullmatch(r"[A-Za-z0-9_-]{1,100}", token):
        raise ValueError("Invalid board provider or public board token")
    request = Request(ENDPOINTS[provider].format(token),
                      headers={"Accept": "application/json", "User-Agent": "JobSearchSkills/0.3"})
    with build_opener(NoRedirect).open(request, timeout=15) as response:
        raw = response.read(25_000_001)
    if len(raw) > 25_000_000:
        raise ValueError("Board too large for preview")
    data = json.loads(raw)
    if not isinstance(data.get("jobs"), list):
        raise ValueError("Missing job list")
    jobs = []
    for row in data["jobs"]:
        try:
            jobs.append(listing(provider, company, row))
        except (ValueError, AttributeError, TypeError, KeyError):
            if warnings is not None:
                warnings.append(company + ": one malformed posting skipped")
    if jobs and not any(jobs):
        raise ValueError("Unrecognized board data")
    return [job for job in jobs if job]


def discover(boards):
    jobs, errors, warnings = [], {}, []
    for provider, companies in boards.items():
        for company, token in companies.items():
            try:
                jobs.extend(fetch(provider, company, token, warnings))
            except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
                errors[f"{company} ({provider})"] = str(exc)[:180]
    if not jobs and not errors and not any(boards.values()):
        raise ValueError("No boards configured. Verify public board tokens or search manually.")
    return {"checked": datetime.now(timezone.utc).isoformat(), "jobs": jobs, "errors": errors, "warnings": warnings}


def contacts(path, aliases):
    """Use the names and company columns only, skipping LinkedIn's introductory note."""
    result = {}
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = csv.reader(f)
        for header in rows:
            if {"First Name", "Last Name", "Company"}.issubset(header):
                break
        else:
            raise ValueError("Expected a Connections.csv header")
        first, last, employer = (header.index(k) for k in ("First Name", "Last Name", "Company"))
        for row in rows:
            if len(row) <= max(first, last, employer):
                continue
            key = clean(row[employer]).casefold()
            name = clean(row[first] + " " + row[last])
            if name and key:
                result.setdefault(aliases.get(key, key), set()).add(name)
    return result


def validate(config):
    if not isinstance(config, dict):
        raise ValueError("Expected a search configuration object")
    for field in ("titles", "skills", "locations", "exclude_titles", "exclude_locations",
                  "eligible_regions", "blocked_contacts"):
        values = config.get(field, [])
        if not isinstance(values, list) or not all(isinstance(x, str) and clean(x) for x in values):
            raise ValueError(field + " must be a list of nonempty strings")
    aliases = config.get("aliases", {})
    boards = config.get("boards", {})
    if not isinstance(aliases, dict) or not all(isinstance(v, str) and clean(v) for v in aliases.values()):
        raise ValueError("Expected company aliases")
    if not isinstance(boards, dict) or any(k not in ENDPOINTS or not isinstance(v, dict)
                                           for k, v in boards.items()):
        raise ValueError("Expected provider and public board mappings")
    if any(not clean(name) or not isinstance(token, str)
           or not re.fullmatch(r"[A-Za-z0-9_-]{1,100}", token)
           for companies in boards.values() for name, token in companies.items()):
        raise ValueError("Expected employer names and valid public board tokens")


def title_match(term, title):
    words = clean(term).split()
    return matches(term, title) or (len(words) > 1 and bool(re.search(
        r"(?<!\w)" + r"(?:[\W_]+\w+){0,2}[\W_]+".join(map(re.escape, words)) + r"(?!\w)",
        title, re.I)))


def skill_mention(term, text):
    for clause in re.split(r"[\n;!?]|[.]\s+", text):
        if not matches(term, clause):
            continue
        word = re.escape(term)
        if not re.search(rf"\b(?:no|without)\b[^,]{{0,32}}(?<!\w){word}(?!\w)|"
                         rf"(?<!\w){word}(?!\w)[^,]{{0,35}}\b(?:not|isn't|unnecessary)\b",
                         clause, re.I):
            return True
    return False


def restrictions(tabs, aliases):
    """Only a reviewed Open match can supply a name or influence ranking."""
    allowed, blocked, stopped = set(), set(), set()
    for tab, person, field, required in [
            ("Network", "Name", "Contact preference", {"Name", "Employer", "Contact preference"}),
            ("Outreach", "Recipient", "Status", {"Recipient", "Employer", "Status"})]:
        head, records = tabs.get(tab, (set(), []))
        if not required <= head:
            raise ValueError("Check Network and Outreach headers before matching contacts.")
        for r in (row for _, row in records):
            decision = clean(r[field]).casefold()
            name = clean(r[person]).casefold()
            company = clean(r["Employer"]).casefold()
            if FORMULA in (r[field], r[person], r["Employer"]):
                raise ValueError("Review computed contact restrictions before matching.")
            if decision in {"do not contact", "hold", "declined", "blocked"}:
                blocked.add(name)
            if tab == "Network" and decision == "open":
                allowed.add((aliases.get(company, company), name))
    for tab, field in [("Leads", "Decision"), ("Opportunities", "Stage")]:
        for _, r in tabs.get(tab, (set(), []))[1]:
            key = clean(r.get("Employer")).casefold()
            ref = clean(r.get("Posting ID"))
            if ref and (tab == "Opportunities" or clean(r.get(field)).casefold() in
                        {"passed", "hold", "applied", "closed"}):
                stopped.add((aliases.get(key, key), ref))
    return allowed, blocked, stopped


def shortlist(config, jobs, network=None, *, decisions=None):
    validate(config)
    network = network or {}
    allowed, blocked, stopped = decisions or (set(), set(), set())
    blocked = blocked | {clean(n).casefold() for n in config.get("blocked_contacts", [])}
    aliases = {clean(k).casefold(): clean(v).casefold() for k, v in config.get("aliases", {}).items()}
    titles, skills, places, excluded = [
        [clean(x) for x in config.get(k, [])]
        for k in ("titles", "skills", "locations", "exclude_titles")]
    selected, seen = [], set()
    for job in jobs:
        name = clean(job["employer"]).casefold()
        company = aliases.get(name, name)
        key = (job["provider"], company, str(job["ref"]))
        title = job["title"]
        if key in seen or (company, key[2]) in stopped or any(matches(t, title) for t in excluded):
            continue
        if titles and not any(title_match(t, title) for t in titles):
            continue
        seen.add(key)
        location = job.get("location", "")
        places_list = location.split(" / ")
        viable = [s for s in places_list if not any(
            matches(p, s) for p in config.get("exclude_locations", []))]
        # A remote flag is a work mode, never a substitute for an excluded region.
        if len(viable) < len(places_list):
            viable = [s for s in viable if s.strip().casefold() != "remote"]
        if not viable:
            continue
        location_text = " / ".join(viable)
        regions = config.get("eligible_regions", [])
        body = job.get("body", "")
        restriction = re.search(r"\b(?:must (?:live|reside|be based)|residents? of|"
                                r"only (?:in|available|open)|restricted to|cannot hire)\b", body, re.I)
        region_ok = any(matches(p, location_text) for p in regions)
        limited = bool(re.search(r"\bonly\b", location_text, re.I))
        verify = bool(restriction or (limited and not region_ok)
                      or (regions and not region_ok))
        i = next((i for i, p in enumerate(places) if matches(p, location_text)), len(places))
        people = sorted(n for n in network.get(company, set())
                        if (company, clean(n).casefold()) in allowed and clean(n).casefold() not in blocked)
        found = [s for s in skills if skill_mention(s, title + "\n" + body)]
        result = {k: job[k] for k in ("provider", "employer", "title", "ref", "url",
                                      "location", "published", "pay") if k in job}
        result.update(matched_skills=found, connections=people,
                      location_preference=places[i] if i < len(places) else None,
                      review_location=verify, matched_location=location_text)
        selected.append(((verify, i, not people, -len(found), key), result))
    return [item for _, item in sorted(selected, key=lambda pair: pair[0])]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path)
    parser.add_argument("--connections", type=Path)
    parser.add_argument("--label")
    parser.add_argument("--limit", type=int, default=10)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--offline", type=Path)
    source.add_argument("--snapshot", type=Path)
    args = parser.parse_args()
    try:
        folder = args.config.expanduser().resolve().parent
        settings = read_settings(folder, args.label)
        if settings and settings["paused"]:
            raise ValueError("This search is paused. Resume it explicitly first.")
        if args.connections and not settings:
            raise ValueError("Set up the candidate workspace and --label before contact matching.")
        config = json.loads(args.config.read_text(encoding="utf-8-sig"))
        validate(config)
        aliases = {clean(k).casefold(): clean(v).casefold()
                   for k, v in config.get("aliases", {}).items()}
        decisions = None
        if settings:
            tracker = folder / "Job Search Tracker.xlsx"
            if tracker.is_symlink():
                raise ValueError("Use the candidate's local tracker")
            decisions = restrictions(sheets(tracker, {"Network", "Outreach", "Leads", "Opportunities"}), aliases)
        if args.limit < 1:
            raise ValueError("Use a positive result limit")
        if args.offline:
            data = json.loads(args.offline.read_text(encoding="utf-8-sig"))
        else:
            data = discover(config.get("boards", {}))
            if args.snapshot:
                with args.snapshot.open("x", encoding="utf-8") as out:
                    json.dump(data, out)
        network = contacts(args.connections, aliases) if args.connections else {}
        results = shortlist(config, data["jobs"], network, decisions=decisions)
        print(json.dumps(dict(offline=bool(args.offline), checked=data.get("checked"),
                              errors=data.get("errors", {}), warnings=data.get("warnings", []), total=len(results),
                              matches=results[:args.limit]), indent=2))
        return 1 if data.get("errors") and not data["jobs"] else 0
    except (OSError, ValueError, TypeError, KeyError, AttributeError, csv.Error) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    sys.exit(main())
