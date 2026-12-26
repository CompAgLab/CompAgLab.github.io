# START HERE

Orientation for a new session on the **Computational Agriculture Lab** website.
Read this first, then load the skill for whatever page you're touching.

Live: <https://compaglab.github.io> · Repo: `CompAgLab/CompAgLab.github.io` (branch `main`)

## On-demand refresh

Read [AGENTS.md](AGENTS.md) and [UPDATE.md](UPDATE.md). Run
`python3 -B scripts/update_site.py` to preview new papers, bioRxiv versions and
roster changes. Use `--apply` for a local draft. Keep people, conferences and paper metadata
in `data/`. Preserve the comment boundaries in the generated sections.

---

## December 2026 layout

The Computational Agriculture Lab at the University of Georgia uses static HTML
served from `main`. A push to that branch publishes the site. The deployed
pages have no build step or runtime dependency on a framework or CDN.

| Entry | What visitors find |
|---|---|
| `index.html` | The guiding question, Ethan Pickering’s UGA affiliation, three research scales, three recent papers and upcoming conferences |
| `research.html` | The research vision and expandable methods, with links to `genotype.html`, `phenotype.html` and `croponet.html` |
| `phenotype.html` | BINNs in maize first, followed by Ashmita’s project in `blueberry.html` |
| `croponet.html` | Four Georgia peanut animations, a model diagram and a link to Olatunde Akanbi |
| `people.html` | People grouped by role, with biographies, project links and initials where photos are pending |
| `publications.html` | The newest year of papers, then the complete archive with journal links, figures and abstracts |
| `join.html` | Recruitment information and contact address |

The seven summary pages are `gbreed.html`, `federated-learning.html`,
`foundation-models.html`, `plant-phenomics.html`, `binns.html`,
`peagent.html` and `cascade.html`. Each links back to its full citation.
New citations link to the publisher’s abstract. Existing abstracts and figures
stay with their archive entries.

## Ground rules

1. **Never invent a fact.** Not a DOI, a degree, a start year, an abstract, or a
   figure pairing. Leave it out and say it's missing. Constructed DOIs have been
   wrong here before (bioRxiv uses `10.64898/…`, not `10.1101/…`).
2. **Run the validator before every push:** `python3 scripts/check_site.py`.
   It exits non-zero on broken tags, dead local links, and page invariants.
3. **Stage and stop** unless Ethan asks for a commit. Follow [AGENTS.md](AGENTS.md)
   before publishing anything, including a push to the deployment branch.
4. **Content pulled from the site goes in `DEFERRED.md`**, markup preserved, with
   a note on what would bring it back. Don't just delete.
5. The git remote **must be SSH** — HTTPS has no usable credential here.

## Editing and testing

Read the relevant page guide under `.claude/skills/`. The original guides
describe the September layout. Use the current pages as templates for the
December layout. Keep header and footer links consistent across the pages.

- `styles.css` uses the light palette at all times and responsive container queries.
  Keep the CAES logo above the lab name and use nanometer, meter and kilometer
  in the singular for the three scale labels.
- `site.js` manages mobile navigation and hides past meetings between refreshes. Primary links and content work with
  JavaScript disabled. `lightbox.js` opens a native dialog for enlarged figures.
- `croponet.js` handles the four clips. Keep each MP4, still image, description
  and label together when changing the gallery. Maintain the default video
  and accessible links in `croponet.html`.
- Use real photos when supplied. Until then, put the person’s initials in
  a `.initials` span inside `.person-photo`. Never infer start dates.
- Each HTML page needs a title, description, canonical URL, incoming HTML
  link and matching `sitemap.xml` entry. The root is the homepage canonical.
  Keep the homepage structured data aligned with the visible lab and PI.
- Run `python3 -B scripts/check_site.py` and `python3 -B scripts/update_site.py --check`
  from the site root. The older `scripts/pubs_sync.py` can audit the full archive.
- Test the mobile menu, keyboard focus, figure enlargement, video controls,
  local paper links and the contact page. Check each new asset on the deployed
  site after an authorized publication.

## Previous design

The September layout is preserved at commit
`ea6d5e735777c7cfbe658745d1f20d7ce0e7d4e1`. Compare against it with
`git diff ea6d5e7 -- index.html styles.css`. Prepare a rollback as a new
commit so later iterations stay in history.
