# CompAgLab.github.io

The Computational Agriculture Lab's website — <https://compaglab.github.io>

**New here? Read [`START_HERE.md`](START_HERE.md) first.**

GitHub Pages serves static HTML from `main`. The deployed site needs no build.

## Refresh the website

Ask Codex to **refresh CompAgLab**, or run `python3 -B scripts/update_site.py`
to preview changes. Add `--apply` to update the working copy. See the
[refresh guide](UPDATE.md) for adding a new member, importing a DOI, linking
a journal article to its preprint and reviewing the local draft.

```
index.html  research.html  people.html  publications.html  join.html
genotype.html  phenotype.html  blueberry.html  croponet.html
Seven individual 2026 publication pages
styles.css  site.js  lightbox.js  croponet.js
sitemap.xml  robots.txt  favicon.svg
images/  videos/  papers/  files/
scripts/                maintenance tooling
data/                   public roster, upcoming conferences and publications since 2026
.claude/skills/         how to edit each page (see below)
```

## Checking a local draft

Pushing to `main` publishes the website. Follow the [release instructions](AGENTS.md).

```bash
python3 -B scripts/update_site.py --check
python3 -B scripts/test_update_site.py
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
```

Compare against the Google Scholar profile manually for gaps in the public indexes.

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

Use the SSH remote `git@github.com:CompAgLab/CompAgLab.github.io.git`.
