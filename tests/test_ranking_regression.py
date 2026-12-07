"""Compare the search functions with the saved evaluation rankings.

Reads evaluation/ranking_results.csv and never writes to it. Skipped when the
indexes or the saved results are missing. To use results stored elsewhere:
EVALUATION_DIR=/path/to/evaluation python3 -m unittest tests.test_ranking_regression
"""

import collections
import csv
import os
import unittest

import index
from pagerank import load_ranks

RESULTS = os.path.join(
    os.environ.get("EVALUATION_DIR", "evaluation"), "ranking_results.csv"
)
NEEDED = [RESULTS, index.INDEX_DIR, index.TITLE_INDEX_DIR, "data/pagerank.json"]


@unittest.skipUnless(all(map(os.path.exists, NEEDED)), "evaluation data missing")
class TestRankingRegression(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        body = index.get_index(index.INDEX_DIR)
        titles = index.get_index(index.TITLE_INDEX_DIR)
        ranks = load_ranks("data/pagerank.json")
        mapping = index.build_doc_mapping(body)

        cls.methods = {
            "bm25_original": lambda q: index.search_BM25(body, q, True, 1),
            "pagerank_original": lambda q: index.search_pagerank(
                body, q, ranks, mapping, 1),
            "bm25_title_dedup": lambda q: index.search_BM25(
                titles, q, True, 1, deduplicate=True),
        }
        cls.saved = collections.defaultdict(list)

        with open(RESULTS, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                cls.saved[row["method"], row["query"]].append(row)

    def check(self, method):
        queries = [q for m, q in self.saved if m == method]
        self.assertEqual(len(queries), 20)

        for query in queries:
            with self.subTest(query=query):
                rows = self.saved[method, query]
                total, results = self.methods[method](query)
                self.assertEqual(total, int(rows[0]["reported_total"]))
                self.assertEqual(
                    [(url, repr(score)) for url, score in results],
                    [(row["url"], row["score"]) for row in rows]
                )

    def test_title_boost(self):
        self.assertEqual(index.TITLE_BOOST, 0.5)

    def test_original_bm25(self):
        self.check("bm25_original")

    def test_pagerank(self):
        self.check("pagerank_original")

    def test_enhanced_bm25(self):
        self.check("bm25_title_dedup")


if __name__ == "__main__":
    unittest.main()
