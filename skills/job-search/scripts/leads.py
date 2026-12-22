"""Preview public openings, ranked locally. Only board tokens go to providers."""
import argparse
import csv
import html
import json
import re
import sys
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


def fetch(provider, company, token):
    if provider not in ENDPOINTS or not re.fullmatch(r"[A-Za-z0-9_-]{1,100}", token):
        raise ValueError("Invalid board provider or public board token")
    request = Request(ENDPOINTS[provider].format(token),
                      headers={"Accept": "application/json", "User-Agent": "JobSearchSkills/0.1"})
    with build_opener(NoRedirect).open(request, timeout=15) as response:
        raw = response.read(25_000_001)
    if len(raw) > 25_000_000:
        raise ValueError("Board too large for preview")
    data = json.loads(raw)
    if not isinstance(data.get("jobs"), list):
        raise ValueError("Missing job list")
    jobs = [listing(provider, company, row) for row in data["jobs"]]
    if jobs and not any(jobs):
        raise ValueError("Unrecognized board data")
    return [job for job in jobs if job]


def discover(boards):
    jobs, errors = [], {}
    for provider, companies in boards.items():
        for company, token in companies.items():
            try:
                jobs.extend(fetch(provider, company, token))
            except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
                errors[f"{company} ({provider})"] = str(exc)[:180]
    if not jobs and not errors and not any(boards.values()):
        raise ValueError("No boards configured. Verify public board tokens or search manually.")
    return {"checked": datetime.now(timezone.utc).isoformat(), "jobs": jobs, "errors": errors}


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


def shortlist(config, jobs, network=None):
    network = network or {}
    titles, skills, places, excluded = [
        [clean(x) for x in config.get(k, []) if clean(x)]
        for k in ("titles", "skills", "locations", "exclude_titles")]
    selected, seen = [], set()
    for job in jobs:
        key = (job["provider"], job["employer"].casefold(), job["ref"])
        title = job["title"]
        if key in seen or any(matches(t, title) for t in excluded):
            continue
        if titles and not any(matches(t, title) for t in titles):
            continue
        seen.add(key)
        location = job.get("location", "")
        i = next((i for i, p in enumerate(places) if matches(p, location)), len(places))
        people = sorted(network.get(key[1], set()))
        found = [s for s in skills if matches(s, title + " " + job.get("body", ""))]
        result = {k: v for k, v in job.items() if k != "body"}
        result.update(matched_skills=found, connections=people,
                      location_preference=places[i] if i < len(places) else None)
        selected.append(((i, not people, -len(found), key), result))
    return [item for _, item in sorted(selected, key=lambda pair: pair[0])]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path)
    parser.add_argument("--connections", type=Path)
    parser.add_argument("--limit", type=int, default=10)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--offline", type=Path)
    source.add_argument("--snapshot", type=Path)
    args = parser.parse_args()
    try:
        config = json.loads(args.config.read_text(encoding="utf-8-sig"))
        if args.limit < 1:
            raise ValueError("Use a positive result limit")
        if args.offline:
            data = json.loads(args.offline.read_text(encoding="utf-8-sig"))
        else:
            data = discover(config.get("boards", {}))
            if args.snapshot:
                with args.snapshot.open("x", encoding="utf-8") as out:
                    json.dump(data, out)
        aliases = {clean(k).casefold(): clean(v).casefold()
                   for k, v in config.get("aliases", {}).items()}
        network = contacts(args.connections, aliases) if args.connections else {}
        results = shortlist(config, data["jobs"], network)
        print(json.dumps(dict(offline=bool(args.offline), checked=data.get("checked"),
                              errors=data.get("errors", {}), total=len(results),
                              matches=results[:args.limit]), indent=2))
        return 1 if data.get("errors") and not data["jobs"] else 0
    except (OSError, ValueError, TypeError, KeyError, AttributeError, csv.Error) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    sys.exit(main())
