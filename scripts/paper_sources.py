"""Public metadata for the CompAgLab refresh. No login or API key required."""
from datetime import date
from html import unescape
import json
import re
import time
from urllib.error import HTTPError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

from pubs_sync import EXCLUDED_DOIS, OPENALEX_AUTHORS, SKIP_HOSTS, norm

ORCID = "0000-0002-4485-6359"
SINCE = "2026-01-01"  # Rescan for late indexing and corrections, even after long gaps.
CROSSREF = "https://api.crossref.org/works"
EUROPE_PMC = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
OPENALEX = "https://api.openalex.org/works"
BIORXIV = "https://api.biorxiv.org/details/biorxiv/"


def fetch(url, **params):
    if params:
        url += "?" + urlencode(params)
    request = Request(url, headers={"User-Agent": "CompAgLab-Site/1.0"})
    for attempt in range(2):
        try:
            with urlopen(request, timeout=15) as response:
                return json.load(response)
        except (OSError, ValueError) as error:
            if attempt or (isinstance(error, HTTPError) and error.code < 500):
                raise ValueError(f"Lookup failed at {url.split('?')[0]} ({error})") from error
            time.sleep(1)


def doi(value):
    key = re.sub(r"^https?://(?:dx\.)?doi\.org/", "", value.strip().lower())
    if not re.fullmatch(r"10\.\d{4,9}/[-._;()/a-z0-9:+]+", key):
        raise ValueError(f"Invalid DOI {value!r}")
    return key


def openalex():
    filters = "author.id:" + "|".join(OPENALEX_AUTHORS) + ",from_publication_date:" + SINCE
    page = 1
    while True:
        result = fetch(OPENALEX, filter=filters, page=page, **{
            "per-page": 100, "select": "title,doi,type,authorships,primary_location"})
        for item in result["results"]:
            venue = ((item.get("primary_location") or {}).get("source") or {}).get("display_name", "")
            if any(host in venue.lower() for host in SKIP_HOSTS):
                continue
            if item["type"] not in ("article", "review") and "biorxiv" not in venue.lower():
                continue
            authors = [a["author"] for a in item["authorships"]]
            verified = any((a.get("id") or "").split("/")[-1] in OPENALEX_AUTHORS
                           and "ethan" in norm(a["display_name"]).split()
                           and "pickering" in norm(a["display_name"]).split()
                           for a in authors)
            yield item["doi"], item["title"], verified
        if page * 100 >= result["meta"]["count"]:
            return
        page += 1


def crossref():
    offset = 0
    while True:
        result = fetch(CROSSREF, filter=f"orcid:{ORCID},from-pub-date:{SINCE}",
                       select="DOI,title,type", rows=100, offset=offset)["message"]
        for item in result["items"]:
            if item["type"] in ("journal-article", "posted-content"):
                yield item["DOI"], item["title"][0], True
        offset += 100
        if offset >= result["total-results"]:
            return


def europe_pmc():
    query = (f'(AUTH:"Pickering E" OR AUTHORID:"{ORCID}") AND SRC:PPR '
             f'AND FIRST_PDATE:[{SINCE} TO {date.today().isoformat()}]')
    cursor = "*"
    while True:
        result = fetch(EUROPE_PMC, query=query, format="json", resultType="core",
                       pageSize=100, cursorMark=cursor)
        rows = result["resultList"]["result"]
        for item in rows:
            if item.get("bookOrReportDetails", {}).get("publisher", "").lower() != "biorxiv":
                continue
            authors = item.get("authorList", {}).get("author", [])
            verified = any(a.get("authorId", {}).get("value") == ORCID for a in authors)
            if verified or any(a.get("lastName") == "Pickering" and
                               a.get("firstName", "").split(" ")[0] in ("Ethan", "E", "E.")
                               for a in authors):
                yield item.get("doi"), item["title"], verified
        if len(rows) < 100:
            return
        cursor = result["nextCursorMark"]


def citation(key):
    """Resolve one DOI from the publisher's deposit. Never construct a DOI or abstract."""
    item = fetch(CROSSREF + "/" + quote(key))["message"]
    if doi(item["DOI"]) != key:
        raise ValueError(f"Crossref returned a different DOI for {key}")
    if item["type"] == "journal-article":
        venue = item["container-title"][0]
    elif item["type"] == "posted-content" and any(
            i.get("name", "").lower() == "biorxiv" for i in item.get("institution", [])):
        venue = "bioRxiv"
    else:
        raise ValueError(f"Review {key} manually. Expected a journal article or bioRxiv preprint.")
    published = item.get("published-online") or item["published"]
    parts = published["date-parts"][0]
    title = unescape(re.sub(r"<[^>]+>", "", item["title"][0]))
    authors = []
    for person in item["author"]:
        initials = re.findall(r"\b[^\W\d_]", person.get("given", ""), re.UNICODE)
        authors.append(person.get("name") or "".join(c + ". " for c in initials) + person["family"])
    return dict(id=re.sub(r"[^a-z0-9]+", "-", key).strip("-"),
                date="-".join(f"{v:02d}" for v in parts), doi=key,
                title=" ".join(title.split()), authors=", ".join(authors), venue=venue)


def published_version(key):
    result = fetch(BIORXIV + quote(key) + "/na/json")
    versions = [v for v in result["collection"] if doi(v["doi"]) == key]
    if not versions:
        raise ValueError(f"bioRxiv could not confirm {key}")
    latest = max(versions, key=lambda v: int(v["version"]))
    journal = latest.get("published")
    return doi(journal) if journal and journal.lower() not in ("na", "none") else None


def refresh(papers, requested=(), replaces=None):
    """Merge confirmed records. Hold ambiguous identity or title matches for review."""
    explicit = {doi(key) for key in requested}
    if explicit & EXCLUDED_DOIS:
        raise ValueError("This DOI is in the lab's exclusion list.")
    if replaces:
        replaces = doi(replaces)
        if len(explicit) != 1 or not any(p["doi"] == replaces and p["venue"] == "bioRxiv"
                                         for p in papers):
            raise ValueError("Use --replaces with one journal DOI and an existing bioRxiv DOI.")
    seen = {p[k] for p in papers for k in ("doi", "preprint") if k in p}
    titles = {norm(p["title"]) for p in papers}
    targets = set(explicit)
    if not explicit:
        uncertain = {}
        for label, source in (("OpenAlex", openalex), ("Crossref", crossref), ("Europe PMC", europe_pmc)):
            rows = list(source())
            print(f"{label} returned {len(rows)} records before deduplication.")
            for key, title, verified in rows:
                if not key:
                    print("Review manually, missing DOI:", title)
                elif verified:
                    targets.add(doi(key))
                else:
                    uncertain[doi(key)] = title
        for key in uncertain.keys() - targets - seen - EXCLUDED_DOIS:
            print(f"Review author identity for {key} ({uncertain[key]}). Use --doi to include.")
    new = {key: citation(key) for key in sorted(targets - seen - EXCLUDED_DOIS)}
    # Match explicit version relationships before checking titles, which often change.
    for old in list(papers) + list(new.values()):
        if old["venue"] != "bioRxiv":
            continue
        key = old["doi"]
        if explicit and key != replaces and key not in explicit:
            continue
        published = next(iter(explicit)) if key == replaces else published_version(key)
        if not published or published in EXCLUDED_DOIS:
            continue
        if published in seen:
            if key in new:
                new.pop(key)
                continue
            raise ValueError(f"Review duplicate records for {key} and {published}.")
        journal = new.pop(published, None) or citation(published)
        if journal["venue"] == "bioRxiv":
            raise ValueError(f"Expected a journal record for {published}")
        if journal["date"] > date.today().isoformat():
            print("Holding future journal issue for", published)
            continue
        print(f"Journal version {published} replaces {key} · {journal['title']}")
        journal.update(id=old["id"], preprint=key)
        old.update(journal)
        seen.add(published)
        if key not in new:
            titles.add(norm(journal["title"]))
    for item in sorted(new.values(), key=lambda p: p["venue"] == "bioRxiv"):
        title = norm(item["title"])
        if title in titles:
            print(f"Review matching title {item['doi']} · {item['title']}. Check versions first.")
        elif item["date"] > date.today().isoformat():
            print("Holding future publication for", item["doi"])
        else:
            print(f"Add {item['doi']} · {item['title']} ({item['venue']})")
            papers.append(item)
            titles.add(title)
