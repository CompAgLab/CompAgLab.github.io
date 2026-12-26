"""Offline integration tests. Each test renders a disposable copy of the site."""
from contextlib import redirect_stdout
from datetime import date, datetime
import io
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import paper_sources as sources
import update_site as site

PREPRINT = "10.0000/fixture.preprint"
ARTICLE = "10.0000/fixture.article"


class NextYear(date):
    @classmethod
    def today(cls):
        return cls(2099, 3, 1)


def metadata(key):
    preprint = key == PREPRINT
    return {"message": {
        "DOI": key,
        "title": ["Sample <i>preprint</i> &amp; data" if preprint else "Renamed journal paper"],
        "type": "posted-content" if preprint else "journal-article",
        "institution": [{"name": "bioRxiv"}],
        "author": [{"given": "Test A.", "family": "Author"}],
        "published": {"date-parts": [[2099, 1 if preprint else 2, 3]]},
        "container-title": ["Fixture Journal"],
    }}


class Update(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for path in site.ROOT.iterdir():
            if path.name == "data":
                shutil.copytree(path, self.root / path.name)
            elif path.suffix == ".html":
                shutil.copy(path, self.root)
            elif not path.name.startswith("."):
                (self.root / path.name).symlink_to(path)
        for mock in (patch.object(site, "date", NextYear), patch.object(sources, "date", NextYear),
                     patch.object(sources, "urlopen", side_effect=AssertionError("network in offline test"))):
            mock.start()
            self.addCleanup(mock.stop)

    def run_site(self, *args, status=0):
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(site.main(list(args), self.root), status)
        return output.getvalue()

    def read(self, path):
        return (self.root / path).read_text(encoding="utf-8")

    def snapshot(self):
        return {p.name: p.read_bytes() for pat in ("*.html", "data/*.json") for p in self.root.glob(pat)}

    def test_conferences_follow_venue_midnight_and_keep_chronological_order(self):
        template = self.read("index.html")
        first = dict(id="first-event", name="Test & trial", topic="Field science", location="San Diego, CA",
                     start="2027-01-08", end="2027-01-12", timezone="America/Los_Angeles",
                     url="https://example.org/meeting")
        last = dict(first, id="last-event", name="Next meeting", start="2027-05-31", end="2027-06-01",
                    location="Huntsville, AL", timezone="America/Chicago")

        def render(timestamp):
            return site.conferences(template, [last, first], now=datetime.fromisoformat(timestamp))

        page = render("2027-01-13T07:59:59+00:00")
        self.assertLess(page.index('id="first-event"'), page.index('id="last-event"'))
        self.assertIn("Test &amp; trial", page)
        self.assertIn("May 31–Jun 1, 2027", page)
        page = render("2027-01-13T08:00:00+00:00")
        self.assertNotIn('id="first-event"', page)
        self.assertIn('id="last-event"', page)
        self.assertNotIn('id="conferences"', render("2027-06-02T05:00:00+00:00"))
        empty = site.conferences(template, [])
        self.assertNotIn('id="conferences"', empty)
        self.assertEqual(empty, site.conferences(empty, []))
        for bad in (dict(first, start="2027-01-13"), dict(first, url="javascript:void(0)")):
            with self.assertRaises(ValueError):
                site.conferences(template, [bad])

    def test_adding_and_updating_member(self):
        before = self.snapshot()
        args = ("--add-person", "André Test", "--role", "Graduate Research Assistant",
                "--group", "graduate", "--focus", "<Field> & data")
        self.run_site(*args)
        self.assertEqual(before, self.snapshot())
        self.run_site(*args, "--apply")
        self.run_site(*args, "--apply")
        page = self.read("people.html")
        self.assertEqual(page.count('id="andre-test"'), 1)
        self.assertIn('aria-hidden="true">AT</span>', page)
        self.assertIn("&lt;Field&gt; &amp; data", page)
        self.assertEqual(page.count("<summary>Biography"), before["people.html"].count(b"<summary>Biography"))
        people = json.loads(self.read("data/people.json"))
        people[-1]["photo"] = people[0]["photo"]
        people[-1]["group"] = "postdoc"
        people[-1]["role"] = "Postdoctoral Scholar"
        (self.root / "data/people.json").write_text(json.dumps(people))
        self.run_site("--check", status=1)
        self.run_site("--offline", "--apply")
        page = self.read("people.html")
        self.assertIn('alt="André Test"', page.split("<h2>Graduate students")[0])
        self.run_site("--check")

    def test_invalid_changes_never_reach_working_tree(self):
        saved = self.snapshot()
        for name, photo in (("Ethan Pickering", "test.png"), ("Example Person", "../private.png"),
                            ("Example Person", "missing-file.jpg")):
            with self.assertRaises(ValueError):
                self.run_site("--add-person", name, "--role", "Student", "--group", "graduate",
                              "--photo", photo, "--apply")
            self.assertEqual(saved, self.snapshot())
        with patch.object(sources, "fetch", side_effect=ValueError("offline")), self.assertRaises(ValueError):
            self.run_site("--apply")
        self.assertEqual(saved, self.snapshot())

    def test_missing_record_stops_refresh(self):
        raw = json.loads(self.read("data/papers.json"))
        (self.root / "data/papers.json").write_text(json.dumps(raw[1:]))
        with self.assertRaisesRegex(ValueError, "Missing or duplicate record"):
            self.run_site("--check")

    def test_discover_then_publish_in_a_new_year(self):
        version = "NA"

        def fetch(url, **params):
            if url == sources.OPENALEX:
                return {"results": [], "meta": {"count": 0}}
            if url == sources.CROSSREF:
                return {"message": {"items": [], "total-results": 0}}
            if url == sources.EUROPE_PMC:
                entry = {"doi": PREPRINT, "title": "Sample", "bookOrReportDetails": {"publisher": "bioRxiv"},
                         "authorList": {"author": [{"authorId": {"value": sources.ORCID}}]}}
                return {"resultList": {"result": [entry, entry]}}
            if url.startswith(sources.BIORXIV):
                key = url[len(sources.BIORXIV):-len("/na/json")]
                return {"collection": [{"doi": key, "version": "1", "published": "NA"},
                                       {"doi": key, "version": "2", "published": version if key == PREPRINT else "NA"}]}
            if url.startswith(sources.CROSSREF + "/"):
                return metadata(url[len(sources.CROSSREF)+1:])
            self.fail(url)

        before = self.snapshot()
        with patch.object(sources, "fetch", side_effect=fetch):
            self.run_site()
            self.assertEqual(self.snapshot(), before)
            self.run_site("--apply")
            home = self.read("index.html")
            self.assertIn("Sample preprint &amp; data", home)
            self.assertIn("bioRxiv · Preprint", home)
            self.assertEqual(home.count("<time "), 3)
            self.assertIn('href="#year-2099"', self.read("publications.html"))
            version = ARTICLE
            self.run_site("--apply")
            saved = self.snapshot()
            self.run_site("--apply")
            self.assertEqual(self.snapshot(), saved)
        papers = json.loads(self.read("data/papers.json"))
        self.assertEqual(papers[0]["doi"], ARTICLE)
        self.assertEqual(papers[0]["preprint"], PREPRINT)
        self.assertIn("Renamed journal paper", self.read("index.html"))
        page = self.read("publications.html")
        self.assertEqual(page.count('id="record-10-0000-fixture-preprint"'), 1)
        self.assertIn(PREPRINT, page)
        self.assertIn(ARTICLE, page)
        self.assertIn(before["publications.html"].split(b'id="year-2025">')[1], page.encode())
        self.run_site("--check")

    def test_curated_version_retains_figure_code_and_preprint(self):
        papers = json.loads(self.read("data/papers.json"))
        old = next(p for p in papers if p["id"] == "soy")
        if old["venue"] != "bioRxiv":
            self.skipTest("CASCADE already published")
        with patch.object(sources, "fetch", return_value=metadata(ARTICLE)):
            self.run_site("--doi", ARTICLE, "--replaces", old["doi"], "--apply")
        page = self.read("publications.html")
        for text in ('id="record-soy"', old["doi"], ARTICLE, 'href="cascade.html"',
                     "farghadan2026cascade.png", "Preprint PDF", "Preprint abstract", "CompAgLab/CASCADE"):
            self.assertIn(text, page)
        self.assertIn(ARTICLE, self.read("cascade.html"))
        self.assertIn(old["doi"], self.read("cascade.html"))
        self.assertIn("CASCADE paper", self.read("genotype.html"))
        self.run_site("--check")

    def test_namesakes_and_exclusions(self):
        rows = [("10.1017/jfm.2026.12183", "Excluded", True),
                (ARTICLE, "Namesake", False)]
        before = self.snapshot()
        with patch.object(sources, "openalex", return_value=rows), \
                patch.object(sources, "europe_pmc", return_value=[]), \
                patch.object(sources, "crossref", return_value=[]), \
                patch.object(sources, "published_version", return_value=None):
            output = self.run_site("--apply")
        self.assertIn("Review author identity", output)
        self.assertEqual(before, self.snapshot())


if __name__ == "__main__":
    unittest.main()
