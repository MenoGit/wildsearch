import unittest

from whoosh.filedb.filestore import RamStorage

from index import (
    build_doc_mapping, build_state_docs, find_allowed_docs, get_schema,
    search_BM25, search_pagerank
)

WDFW = "https://wdfw.wa.gov/"
ODFW = "https://myodfw.com/"

PAGES = [
    (WDFW + "deer", "deer archery", "Deer"),
    (WDFW + "elk", "elk archery hunting", "Elk"),
    (ODFW + "deer", "deer hunting", "Deer"),
    (ODFW + "index%2ephp/deer", "deer hunting", "Deer"),
    ("https://www.fws.gov/deer?from=wdfw.wa.gov", "deer hunting", "Deer"),
]
RANKS = [0.1, 0.2, 0.3, 0.15, 0.25]


def make_index(include_titles, order):
    ix = RamStorage().create_index(get_schema(include_titles))

    with ix.writer() as writer:
        for i in order:
            url, text, title = PAGES[i]
            extra = {"title": title} if include_titles else {}
            writer.add_document(id=str(i), url=url, text=text, **extra)
    return ix


class TestAdvancedSearch(unittest.TestCase):

    def setUp(self):
        # Different document orders, as in the two real indexes.
        self.body = make_index(False, [0, 1, 2, 3, 4])
        self.titles = make_index(True, [4, 2, 0, 3, 1])

    def pagerank(self, query, **filters):
        allowed = find_allowed_docs(
            self.body, build_state_docs(self.body), **filters
        )
        return search_pagerank(
            self.body, query, RANKS, build_doc_mapping(self.body),
            allowed=allowed
        )

    def bm25(self, query, **filters):
        allowed = find_allowed_docs(
            self.titles, build_state_docs(self.titles), **filters
        )
        return search_BM25(
            self.titles, query, deduplicate=True, allowed=allowed
        )

    def test_no_filters(self):
        self.assertIsNone(find_allowed_docs(self.body, {}))

    def test_state_filter_matches_host_only(self):
        for search in (self.pagerank, self.bm25):
            total, results = search("deer", state="washington")
            self.assertEqual([url for url, _ in results], [WDFW + "deer"])
            self.assertEqual(total, 1)

    def test_combined_filters(self):
        for search in (self.pagerank, self.bm25):
            total, results = search("hunting", state="washington", animal="elk",
                                    method="archery")
            self.assertEqual([url for url, _ in results], [WDFW + "elk"])

    def test_filters_matching_nothing_return_nothing(self):
        for search in (self.pagerank, self.bm25):
            self.assertEqual(search("deer", animal="cougar"), (0, []))

    def test_pagerank_filters_without_keyword(self):
        total, results = self.pagerank("", state="oregon")
        self.assertEqual(results, [(ODFW + "deer", 0.3),
                                   (ODFW + "index%2ephp/deer", 0.15)])

    def test_deduplication_with_filters(self):
        self.assertEqual(self.bm25("deer", state="oregon")[0], 1)

    def test_filters_do_not_change_scores(self):
        unfiltered = dict(self.bm25("hunting")[1])
        for url, score in self.bm25("hunting", animal="elk")[1]:
            self.assertEqual(score, unfiltered[url])


if __name__ == "__main__":
    unittest.main()
