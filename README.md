# CompAgLab.github.io

The Computational Agriculture Lab's website — <https://compaglab.github.io>

**New here? Read [`START_HERE.md`](START_HERE.md) first.**

Plain static HTML served by GitHub Pages from `main`. **No Jekyll, no build
step.** Edit the `.html` files directly; what is committed is what ships.

```
index.html  research.html  people.html  publications.html  join.html
genotype.html  phenotype.html  blueberry.html  croponet.html
Seven individual 2026 publication pages
styles.css  site.js  lightbox.js  croponet.js
sitemap.xml  robots.txt  favicon.svg
images/  videos/  papers/  files/
scripts/                maintenance tooling
.claude/skills/         how to edit each page (see below)
```

## Before you push

```bash
python3 scripts/check_site.py     # tag balance, dead local links, page invariants
```

Non-zero exit means something is broken. The most common defect is a PDF linked
but never copied in, which the validator catches.

```bash
python3 scripts/pubs_sync.py      # publications.html vs OpenAlex/Crossref
```

Reports publications that are missing, or that lack a DOI/arXiv link the public
record knows about.

```bash
python3 scripts/fetch_abstract.py --html <doi>   # abstract, cleaned and wrapped
``` Google Scholar blocks automated access to its profile pages,
so this uses OpenAlex as the automated stand-in — the Scholar profile itself
stays a manual check.

Deliberately deferred work — content pulled for now, and what would bring it
back — is tracked in [`DEFERRED.md`](DEFERRED.md).

## Editing guides

Each page has a skill under `.claude/skills/` documenting its structure and the
traps found while building it. They are written for Claude Code but read fine as
plain documentation.

| Skill | Covers |
|---|---|
| `site-conventions` | repo layout, CSS grid traps, local tooling, deploy loop — **start here** |
| `publications-page` | publication ingestion, DOI/arXiv sourcing, PDFs, graphical abstracts |
| `people-page` | member cards, sections, roles and affiliates, headshots |
| `home-page` | previous homepage and video references |
| `research-page` | methods and artwork under Research |

The remote must be SSH (`git@github.com:CompAgLab/CompAgLab.github.io.git`);
HTTPS has no usable credential. Pages takes roughly 60–80 seconds to serve a push.
