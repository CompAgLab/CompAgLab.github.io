# CompAgLab website

Read [START_HERE.md](START_HERE.md) and the relevant page guides. The site is static HTML. Use the current pages and [refresh guide](UPDATE.md) for the current layout.

## When Ethan opens the project for a site check or asks to update CompAgLab

1. Check the working tree and preserve concurrent edits. Run `python3 -B scripts/update_site.py` from this directory for a read-only preview. Respect requests to work offline.
2. Use the supplied names and roles for roster additions. A coauthor or GitHub contributor alone does not establish lab membership. Use the roster and publication commands in [UPDATE.md](UPDATE.md). Leave the excluded jet-noise paper out.
3. For a requested update apply changes locally, inspect the diff, and report proposed papers, people, unverified matches and any source failures. Check the desktop and mobile previews. Keep the University of Georgia CAES logo, light palette, singular scale labels and BINNs first under phenotype.
4. Run `python3 -B scripts/update_site.py --check`, `python3 -B scripts/check_site.py` and `python3 -B scripts/test_update_site.py`. Stage only intended changes and check `git diff --cached --check`.

A push to `main` publishes the site publicly through GitHub Pages. Keep refreshes local. Publication requires Ethan's explicit instruction for that release, then two separate confirmations. Show the exact version, destination, public audience, permissions and timing for the first confirmation. Wait for a yes before asking for the second. Restart if the release changes. Never automate a push, post, upload or share as part of a refresh.
