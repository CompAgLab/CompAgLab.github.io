# Updating CompAgLab

Open this repo in Codex and say **“Refresh CompAgLab”**. Include any new member's name, role and group, or links to conferences the lab plans to attend. Add a DOI when a paper is too new to appear in the public indexes or has no Ethan Pickering byline.

From the repo root, use Python 3.9 or later. The updater uses the standard library.

```sh
python3 -B scripts/update_site.py                 # preview, no writes to the site
python3 -B scripts/update_site.py --apply         # refresh the local draft
python3 -B scripts/update_site.py --offline --apply  # rebuild from the local JSON files
```

Open [the homepage](index.html), [people](people.html) and [publications](publications.html) locally. Review `git diff` after applying. Metadata checks run on demand in this checkout. The updater never stages, commits, pushes or publishes.

## Add a person

Use the exact public name and appointment confirmed by the lab. Replace the two quoted placeholders in this example. Omit `--apply` for a preview.

```sh
python3 -B scripts/update_site.py --add-person "Full Name" --group graduate \
  --role "Graduate Research Assistant" --apply
```

- Groups are `postdoc`, `graduate`, `undergraduate`, `staff` and `visitor`. An incoming postdoc uses `postdoc` with the role `Incoming Postdoctoral Scholar`.
- Optional fields are `--focus "Research interest"`, `--photo filename.jpg` and `--id stable-name`. Put an approved headshot in `images/people/` first. Initials appear when the photo field is absent.
- For a new role, photo or multiple additions, edit [data/people.json](data/people.json) and run the offline refresh. Keep the original ID so links and biographies follow the person. Put only public information in the JSON.
- The PI profile remains in `people.html`. For other members the updater preserves project links and biographies below the role and short focus paragraph. Add a biography in a `details` block. To retire a card, preserve its HTML in `DEFERRED.md` and address incoming links before removing both card and record.

## Add a conference

Add confirmed lab plans to [data/conferences.json](data/conferences.json). Copy an entry, give it a unique ID and check its dates, city and link against the organizer's website. Use the venue's IANA time zone and include the final day in `end`. Run `python3 -B scripts/update_site.py --offline --apply` and preview [the conference section](index.html#conferences).

The homepage lists meetings in date order. The browser hides each event at midnight after the last day in its host city. The next refresh also removes expired listings from the static HTML while retaining the records in JSON. The whole section disappears when there are no upcoming meetings. Add each new edition after the lab confirms attendance.

## Find papers and preprints

The online check rescans from January 2026 to catch late indexing. It combines [OpenAlex author records](https://docs.openalex.org/api-entities/works/filter-works), [Crossref](https://www.crossref.org/documentation/retrieve-metadata/rest-api/) and [Europe PMC](https://europepmc.org/RestfulWebService). It uses Ethan's two OpenAlex IDs and ORCID `0000-0002-4485-6359`. Name-only matches go to manual review. It checks [bioRxiv](https://api.biorxiv.org/) for journal versions of tracked preprints on each full scan.

Records can lag behind [Google Scholar](https://scholar.google.com/citations?user=q3KI3-0AAAAJ&hl=en&sortby=pubdate). Check the profile manually for gaps. Use the following commands with real DOI values for a specific paper or an independently verified change of version.

```sh
python3 -B scripts/update_site.py --doi "DOI" --apply
python3 -B scripts/update_site.py --doi "JOURNAL_DOI" --replaces "BIORXIV_DOI" --apply
```

A specific DOI skips the broad author search. Verify lab relevance first. The journal record retains the preprint DOI and stable citation link. Review matching titles, changed authorship and preprint-era material. A lab summary or graphic may need a scientific edit after peer review.

- [data/papers.json](data/papers.json) holds the public metadata from 2026 onward. Supply the actual month or date in ISO format. Keep `id` stable. `venue` is `bioRxiv` for a preprint. A journal version can retain `preprint` with the earlier DOI.
- The latest three papers appear on the homepage. The most recent publication year leads the publications page. New records link to the citation and publisher abstract. A short `headline` and a local `summary` page are optional. Add any new page to the sitemap.
- Figures, PDFs, code links and embedded abstracts live in the matching archive article. Preserve the HTML comment boundaries, IDs and existing markup conventions. The archive through 2025 remains hand-edited. Exclusions are in `scripts/pubs_sync.py`.
- If a lookup or validation fails, inspect the reported source or record. Retry the full scan later or run the offline command for roster work. A failed scan cannot establish that the site is current.

## Check the result

```sh
python3 -B scripts/update_site.py --check       # offline, fails on differences
python3 -B scripts/check_site.py                # links, images, citations, sitemap
python3 -B scripts/test_update_site.py          # isolated examples with no network
```

The local draft is ready for review after the checks. A push to `main` publishes to the public GitHub Pages site. Follow the separate release approvals in [AGENTS.md](AGENTS.md).
