"""Reader entry polish: in-app #page-N routing and plain-language reader labels.

Scope check for a chrome-only change. No manuscript page, search dataset,
canonical source, or historical PDF may change.
"""
import re
import subprocess
import unittest

from test_batch6_correction import DATASET, STATIC, ROOT, cards, changed_pages, dataset_rows

BASE = "2dfb500131c33ffd958a27f7ef9e5043a77d3cba"
READER = "GNOME-Field-Manual.html"
SOURCE = "index.html"

# The only reader-chrome edits this change may make, as (before, after).
LABELS = [
    (
        b"'<strong>Canonical Searchable Text Loaded:</strong> ' + state.pages.length + ' embedded page cards verified against <code>index.html</code>. ",
        b"'<strong>Full text, all ' + state.pages.length + ' pages.</strong> Searchable and bookmarkable; checked page-for-page against the canonical manuscript. ",
    ),
    (
        b">Open the original workspace and historical v9 PDF</a>.'",
        b">Editorial workspace and historical v9 PDF</a>.'",
    ),
    (
        b'<div class="metric-label">Verified Canonical Bodies</div><div class="metric-val">0 / 91</div><div class="metric-sub">Historical v9 PDF &amp; Field Journal kept separate</div>',
        b'<div class="metric-label">Entry Bodies Independently Verified</div><div class="metric-val">0 / 91</div><div class="metric-sub">Release review in progress; the full text is readable now. Historical v9 PDF &amp; Field Journal kept separate</div>',
    ),
]


# The load-time-only normalization that moved into restoreLocation().
MOVED = (
    b"      var staticPage = /^#page-(\\d+)$/.exec(location.hash);\n"
    b"      if (staticPage && Number(staticPage[1]) >= 1 && Number(staticPage[1]) <= state.pages.length) {\n"
    b"        history.replaceState(null, '', '#book/page-' + staticPage[1]);\n"
    b"      }\n"
)


def previous(path):
    return subprocess.check_output(["git", "show", f"{BASE}:{path}"], cwd=ROOT)


def script(raw):
    return re.search(rb"function restoreLocation\(\) \{.*?\n      \}\n", raw, re.S)[0]


class ReaderEntryPolish(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reader = (ROOT / READER).read_bytes()
        cls.base_reader = previous(READER)

    def test_canonical_source_is_untouched(self):
        self.assertEqual((ROOT / SOURCE).read_bytes(), previous(SOURCE))

    def test_no_manuscript_page_or_dataset_row_changes(self):
        self.assertEqual(changed_pages(cards(self.base_reader, STATIC), cards(self.reader, STATIC)), set())
        self.assertEqual(dataset_rows(self.base_reader)[1], dataset_rows(self.reader)[1])

    def test_chrome_changes_are_limited_to_labels_and_routing(self):
        outside = lambda raw: DATASET.sub(b"", STATIC.sub(b"", raw))
        expected = outside(self.base_reader)
        for before, after in LABELS + [(MOVED, b"")]:
            self.assertEqual(expected.count(before), 1)
            expected = expected.replace(before, after)
        actual = outside(self.reader)
        self.assertEqual(actual.replace(script(actual), b""), expected.replace(script(expected), b""))

    def test_plain_page_links_are_normalized_on_every_hash_change(self):
        route = script(self.reader)
        self.assertIn(b"/^#page-(\\d+)$/.exec(location.hash)", route)
        self.assertIn(b"history.replaceState(null, '', '#book/page-' + staticPage[1])", route)
        self.assertLess(route.index(b"staticPage"), route.index(b"var match"))
        self.assertIn(b"window.addEventListener('hashchange', restoreLocation)", self.reader)

    def test_unverified_status_is_still_reported(self):
        self.assertIn(b'<div class="metric-val">0 / 91</div>', self.reader)


if __name__ == "__main__":
    unittest.main()
