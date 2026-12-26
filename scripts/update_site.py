#!/usr/bin/env python3
"""Refresh people, publications and conferences locally. Preview unless --apply is set."""
import argparse
from datetime import date, datetime, time, timedelta, timezone
from html import escape
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unicodedata
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

from paper_sources import doi, norm, refresh, SINCE

ROOT = Path(__file__).resolve().parents[1]
GROUPS = {"postdoc": "Postdoctoral scholars", "graduate": "Graduate students",
          "undergraduate": "Undergraduate researchers", "staff": "Research staff",
          "visitor": "Visiting researchers"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def records(rows, required, optional):
    require(isinstance(rows, list) and rows, "Expected a nonempty JSON array")
    ids = set()
    for row in rows:
        require(isinstance(row, dict) and required <= row.keys() <= required | optional,
                f"Check required fields and spelling in {row}")
        require(all(isinstance(v, str) and v.strip() for v in row.values()),
                f"Expected nonempty strings in {row}")
        key = row["id"]
        require(re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", key) and key not in ids,
                f"Duplicate or invalid ID {key}")
        ids.add(key)
    return ids


def region(page, name):
    """Return the replaceable region between two unique, standalone HTML comments."""
    a, b = (f"<!-- {edge} {name} -->" for edge in ("begin", "end"))
    require(page.count(a) == page.count(b) == 1, f"Missing or duplicate markers for {name}")
    start = page.index("\n", page.index(a)) + 1
    end = page.rindex("\n", 0, page.index(b)) + 1
    require(start <= end, f"Out-of-order markers for {name}")
    return page[:start], page[start:end], page[end:]


def replace(page, name, text):
    before, _, after = region(page, name)
    return before + text + "\n" + after


def previous(block, pattern, ids):
    """Retain the hand-written biographies, project links, figures and abstracts by stable ID."""
    cards = {}
    for article in re.findall(r"<article .*?</article>", block, re.S):
        match = re.search(pattern, article)
        require(match, "Cannot identify existing article. Check its ID.")
        key = match[1]
        require(key in ids and key not in cards, f"Missing or duplicate record for {key}. Preserve it before removing.")
        cards[key] = article
    require(len(cards) == block.count("<article"), "Unrecognized article formatting")
    return cards


def team(page, people):
    ids = records(people, {"id", "name", "role", "group"}, {"focus", "photo"})
    cards = previous(region(page, "roster")[1], r'<h3 id="([^"]+)">', ids)
    names = {"ethan pickering"}
    groups = {g: [] for g in GROUPS}
    for person in people:
        key = person["id"]
        name = escape(person["name"])
        unique = " ".join(person["name"].casefold().split())
        require(unique not in names and key != "ethan-pickering", f"Duplicate person {name}")
        names.add(unique)
        group = person["group"]
        require(group in groups, f"Unknown group {group}. Choose from {list(groups)}")
        photo = person.get("photo")
        if photo:
            require(re.fullmatch(r"[\w-]+\.(?:png|jpe?g|webp|avif)", photo, re.I),
                    f"Use a filename from images/people for {key}")
            portrait = f'<img src="images/people/{photo}" alt="{name}" loading="lazy" />'
        else:
            initials = escape("".join(word[0] for word in person["name"].split()))
            portrait = f'<span class="initials" aria-hidden="true">{initials}</span>'
        extras = ""
        if key in cards:
            # Only the first plain paragraph is the focus. Everything below stays editorial.
            old = re.search(r'<p class="person-role">[^<]*</p>(?:\n +<p>[^<]*</p>)?'
                            r'(.*?)\n              </div>\s*</article>', cards[key], re.S)
            require(old, f"Check biography formatting for {key}")
            extras = old[1]
        focus = '\n                <p>' + escape(person["focus"]) + '</p>' if "focus" in person else ""
        groups[group].append(f'''            <article class="person-card">
              <div class="person-photo">
                {portrait}
              </div>
              <div class="person-meta">
                <h3 id="{key}">{name}</h3>
                <p class="person-role">{escape(person["role"])}</p>{focus}{extras}
              </div>
            </article>''')
        if key not in cards:
            print(f"Add {person['name']} · {person['role']}")
    lines = []
    for key, items in groups.items():
        if items:
            lines.extend(['          <section class="people-section">', f'            <h2>{GROUPS[key]}</h2>',
                          *items, '          </section>'])
    return replace(page, "roster", "\n".join(lines))


def validate_papers(rows):
    ids = records(rows, {"id", "date", "title", "authors", "venue", "doi"},
                  {"headline", "summary", "issue", "preprint"})
    known = set()
    titles = set()
    for p in rows:
        for field in ("doi", "preprint"):
            if field in p:
                key = doi(p[field])
                require(key == p[field] and key not in known, f"Duplicate or noncanonical DOI {key}")
                known.add(key)
        require(norm(p["title"]) not in titles, f"Duplicate title {p['title']}")
        titles.add(norm(p["title"]))
        value = p["date"]
        d = date.fromisoformat(value + "-01" if len(value) == 7 else value)
        require(d.isoformat() >= SINCE and d <= date.today(), f"Check publication date {value}")
        if "summary" in p:
            require(re.fullmatch(r"[a-z0-9-]+\.html", p["summary"]), "Expected a local summary page")
        require(p["venue"] != "bioRxiv" or "preprint" not in p, "A journal version needs a journal venue")
    return ids


def month(p):
    return date.fromisoformat(p["date"][:7] + "-01").strftime("%b %Y")


def news(p, home=False):
    href = p.get("summary") or (("publications.html" if home else "") + "#record-" + p["id"])
    title = p.get("headline", p["title"]) if home else p["title"]
    journal = "bioRxiv · Preprint" if p["venue"] == "bioRxiv" else escape(p["venue"])
    when = f'<time datetime="{p["date"]}">{month(p)}</time>' if home else ""
    indent = " " * (16 if home else 10)
    return f'''{indent}<a href="{href}" class="news route">
{indent}  {when}<span class="question">{escape(title)}</span>
{indent}  <span class="journal">{journal}</span><span class="arrow" aria-hidden="true">↗</span>
{indent}</a>'''


def article(p, old):
    """Keep curated content when a preprint becomes a journal article."""
    preprint = p["venue"] == "bioRxiv"
    year = p["date"][:4]
    venue = escape(p["venue"])
    if preprint:
        venue = '<b>Preprint</b>, bioRxiv ' + escape(p["doi"].split("/", 1)[1])
    elif "issue" in p:
        venue += ", " + escape(p["issue"])
    url = "https://doi.org/" + p["doi"]
    links = []
    if "summary" in p:
        links.append(f'<a href="{p["summary"]}">Lab summary</a>')
    links.append(f'<a href="{url}" target="_blank" rel="noreferrer">{"bioRxiv" if preprint else "DOI"}</a>')
    if "preprint" in p:
        links.append(f'<a href="https://doi.org/{p["preprint"]}" target="_blank" rel="noreferrer">bioRxiv</a>')
    figure = ""
    details = ""
    if old:
        image = re.search(r'    <div class="pub-image">.*?</div>\n', old, re.S)
        if image:
            figure = image[0]
        resources = re.search(r'<div class="pub-links">(.*?)</div>', old, re.S)
        abstract = re.search(r'<details>.*?</details>', old, re.S)
        require(resources and abstract and ('class="pub-image"' not in old or image),
                f"Check curated content for {p['id']}")
        for link in re.findall(r"<a .*?</a>", resources[1], re.S):
            if 'href="https://doi.org/' in link or ">Lab summary</a>" in link:
                continue
            if "preprint" in p:
                link = link.replace(">PDF</a>", ">Preprint PDF</a>")
            links.append(link)
        if "Read the abstract at " not in abstract[0]:
            details = abstract[0]
            if "preprint" in p and "Preprint abstract" not in details:
                details = details.replace("<summary>Abstract</summary>", '<summary>Abstract</summary>\n'
                    f'        <p><a href="{url}" target="_blank" rel="noreferrer">Journal abstract ↗</a></p>\n'
                    '        <p><strong>Preprint abstract</strong></p>')
    if not details:
        details = f'''<details>
        <summary>Abstract</summary>
        <p><a href="{url}" target="_blank" rel="noreferrer">Read the abstract at {escape(p["venue"])} ↗</a></p>
      </details>'''
    resources = "\n        ".join(links)
    kind = "pub-item" if figure else "pub-item pub-item-nofigure"
    return f'''  <article class="{kind}">
{figure}    <div class="pub-meta" id="record-{p["id"]}">
      <h3>{escape(p["title"])}</h3>
      <p class="pub-authors">{escape(p["authors"])}</p>
      <p class="pub-venue">{venue} ({year})</p>
      <div class="pub-links">
        {resources}
      </div>
      {details}
    </div>
  </article>'''


def publications(pages, papers):
    ids = validate_papers(papers)
    papers = sorted(papers, key=lambda p: p["date"], reverse=True)
    pages["index.html"] = replace(pages["index.html"], "latest", "\n".join(news(p, True) for p in papers[:3]))
    page = pages["publications.html"]
    _, old, earlier = region(page, "citations")
    cards = previous(old, r'id="record-([^"]+)"', ids)
    years = sorted({p["date"][:4] for p in papers}, reverse=True)
    items = [p for p in papers if p["date"].startswith(years[0])]
    featured = [f'          <h1>Plant science in {years[0]}</h1>'] + [news(p) for p in items]
    page = replace(page, "featured", "\n".join(featured))
    all_years = years + re.findall(r'<section class="pub-year" id="year-(\d+)">', earlier)
    anchors = [f'<a href="#year-{y}">{y}</a>' for y in all_years]
    lines = ['            <nav class="years" aria-label="Publication year">']
    lines += ['              ' + " ".join(anchors[i:i+3]) for i in range(0, len(anchors), 3)]
    lines.append('            </nav>')
    for year in years:
        lines += [f'<section class="pub-year" id="year-{year}">', f'  <h2>{year}</h2>']
        for p in papers:
            if p["date"].startswith(year):
                lines.append(article(p, cards.get(p["id"])))
        lines.append("</section>")
    pages["publications.html"] = replace(page, "citations", "\n".join(lines))
    for p in papers:
        if "summary" in p and "preprint" in p:
            promote_summary(pages, p)


def promote_summary(pages, p):
    """Preserve links to preprint-era materials, distinguish the refereed version."""
    filename = p["summary"]
    page = pages[filename]
    if f'https://doi.org/{p["doi"]}' in page:
        return
    badge = '<div class="eyebrow">bioRxiv · Preprint · '
    require(badge in page and p["preprint"] in page and page.count('<p class="ref">') == 1,
            f"Check the preprint references on {filename}")
    page = re.sub(re.escape(badge) + r'[^<]+', lambda m: '<div class="eyebrow">' +
                  escape(p["venue"]) + " · " + month(p), page)
    ref = f'''<p class="ref">
            <strong>{escape(p["title"])}</strong><br />
            <a href="https://doi.org/{p["doi"]}" target="_blank" rel="noopener noreferrer">Read the journal article ↗</a>
          </p>
          <p class="ref">'''
    page = page.replace('<p class="ref">', ref)
    pages[filename] = page.replace("Find the preprint and code.", "Find the article and code.").replace(
        "Read the bioRxiv preprint.", "Read the journal article.")
    for project in ("CASCADE", "PEAgent"):
        if filename == project.lower() + ".html":
            pages["genotype.html"] = pages["genotype.html"].replace(project + " preprint", project + " paper")


def meeting_dates(start, end):
    first = f"{start:%b} {start.day}"
    if start == end:
        return f"{first}, {start.year}"
    if start.year != end.year:
        first += f", {start.year}"
    last = str(end.day) if (start.year, start.month) == (end.year, end.month) else f"{end:%b} {end.day}"
    return f"{first}–{last}, {end.year}"


def conferences(page, events, now=None):
    """List confirmed lab appearances through the last day in the venue's time zone."""
    if events != []:
        records(events, {"id", "name", "topic", "location", "start", "end", "timezone", "url"}, set())
    now = now or datetime.now(timezone.utc)
    rows = []
    for event in sorted(events, key=lambda item: item["start"]):
        start, end = date.fromisoformat(event["start"]), date.fromisoformat(event["end"])
        require(start <= end, f"Conference ends before it starts: {event['id']}")
        url = urlsplit(event["url"])
        require(url.scheme == "https" and url.hostname and not url.username,
                f"Expected an HTTPS conference link for {event['id']}")
        until = datetime.combine(end + timedelta(days=1), time.min, ZoneInfo(event["timezone"]))
        if now >= until:
            continue
        rows.append(f'''                <li id="{event["id"]}" data-until="{until.isoformat()}">
                  <a class="meeting route" href="{escape(event["url"])}">
                    <span class="meeting-date">{meeting_dates(start, end)}</span>
                    <span class="arrow" aria-hidden="true">↗</span>
                    <strong>{escape(event["name"])}</strong>
                    <span class="meeting-place">{escape(event["location"])}</span>
                    <span class="meeting-topic">{escape(event["topic"])}</span>
                  </a>
                </li>''')
    if not rows:
        return replace(page, "conferences", "")
    meetings = "\n".join(rows)
    return replace(page, "conferences", f'''            <section class="section" id="conferences" aria-labelledby="meetings-heading">
              <div class="sectionbar">
                <h2 class="subhead" id="meetings-heading">Meet us at upcoming conferences</h2>
                <a href="mailto:ethan.pickering@uga.edu" class="minor route">
                  Email the lab <span class="arrow" aria-hidden="true">↗</span>
                </a>
              </div>
              <ul class="meetings">
{meetings}
              </ul>
            </section>''')


def check(pages, root):
    """Validate a scratch copy with read-only use of the existing assets."""
    with tempfile.TemporaryDirectory(prefix="compag-preview-") as tmp:
        for path in root.iterdir():
            if path.suffix == ".html":
                (Path(tmp) / path.name).write_text(pages[path.name], encoding="utf-8")
            elif not path.name.startswith("."):
                (Path(tmp) / path.name).symlink_to(path)
        result = subprocess.run([sys.executable, "-B", str(root / "scripts/check_site.py")],
                                cwd=tmp, capture_output=True, text=True)
        require(result.returncode == 0, result.stdout + result.stderr)
    print(f"Validated {len(pages)} pages.")


def write_files(root, changes):
    """Prepare all temporary files before replacing any working copies."""
    pending = {}
    try:
        for name, text in changes.items():
            path = root / name
            with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False) as f:
                pending[path] = Path(f.name)
                f.write(text)
            pending[path].chmod(path.stat().st_mode & 0o777)
        for path, tmp in pending.items():
            os.replace(tmp, path)
    finally:
        for tmp in pending.values():
            tmp.unlink(missing_ok=True)


def include_member(people, args):
    name = " ".join(args.add_person.split())
    plain = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    key = args.id or re.sub("[^a-z0-9]+", "-", plain.lower()).strip("-")
    require(key, "Please supply --id with an ASCII slug for this name.")
    member = dict(id=key, name=name, group=args.group, role=args.role)
    for key in ("focus", "photo"):
        if getattr(args, key):
            member[key] = getattr(args, key)
    if member not in people:
        people.append(member)


def main(argv=None, root=ROOT):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--apply", action="store_true", help="write validated local changes")
    mode.add_argument("--check", action="store_true", help="fail on drift, without network or writes")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--offline", action="store_true", help="use only data/*.json")
    source.add_argument("--doi", action="append", help="look up a specified DOI only, repeatable")
    source.add_argument("--add-person", metavar="NAME", help="add a lab-confirmed member offline")
    parser.add_argument("--group", choices=GROUPS)
    parser.add_argument("--role", help="confirmed public position")
    parser.add_argument("--id", help="stable lowercase URL slug for a new member")
    parser.add_argument("--focus", help="one short line of research interests")
    parser.add_argument("--photo", help="headshot filename in images/people")
    parser.add_argument("--replaces", help="existing bioRxiv DOI for a verified --doi journal version")
    args = parser.parse_args(argv)
    if (args.replaces and not args.doi) or (args.check and args.doi):
        parser.error("Use --replaces with --doi. --check works offline.")
    if args.add_person is not None:
        if args.check or not (args.add_person.strip() and args.group and args.role):
            parser.error("--add-person needs a name, --group and --role and cannot be used with --check")
    elif any((args.group, args.role, args.focus, args.photo, args.id)):
        parser.error("Use member fields with --add-person.")
    original = {p.name: p.read_text(encoding="utf-8") for p in root.glob("*.html")}
    pages = original.copy()
    sources = {f"data/{name}.json": (root / f"data/{name}.json").read_text(encoding="utf-8")
               for name in ("people", "papers", "conferences")}
    pages["index.html"] = conferences(pages["index.html"], json.loads(sources["data/conferences.json"]))
    people = json.loads(sources["data/people.json"])
    if args.add_person:
        include_member(people, args)
    pages["people.html"] = team(pages["people.html"], people)
    papers = json.loads(sources["data/papers.json"])
    validate_papers(papers)
    if not (args.offline or args.check or args.add_person):
        refresh(papers, args.doi or (), args.replaces)
    publications(pages, papers)
    check(pages, root)
    changes = {name: text for name, text in pages.items() if text != original[name]}
    for name, rows in (("data/papers.json", papers), ("data/people.json", people)):
        if rows != json.loads(sources[name]):
            if name == "data/papers.json":
                rows.sort(key=lambda p: p["date"], reverse=True)
            changes[name] = json.dumps(rows, ensure_ascii=False, indent=2) + "\n"
    print(f"{len(people)+1} people including PI · {len(papers)} papers since {SINCE} · "
          f"{sum(p['venue']=='bioRxiv' for p in papers)} current bioRxiv preprints")
    if not changes:
        print("No updates needed.")
        return 0
    if args.apply:
        require(all((root / name).read_text(encoding="utf-8") == text for name, text in
                    {**original, **sources}.items()), "Files changed during refresh. Run again.")
        write_files(root, changes)
    print("Updated locally:" if args.apply else "Would update:", ", ".join(changes))
    return int(args.check)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, TypeError, KeyError, IndexError, AttributeError) as error:
        sys.exit(f"Refresh stopped. {error}")
