# WildSearch

WildSearch is a search engine for hunting, wildlife, and outdoor recreation information. We built it to make it easier to find information across government websites without having to search each website separately.

CS 454 - Information Retrieval  
Washington State University Vancouver  
Emmanuel Ornelas Saucedo and Eden Alshanski

## What it does

- Searches 100,000 webpages collected from WDFW, ODFW, the U.S. Fish and Wildlife Service, and the National Park Service.
- Supports BM25 and PageRank, with webpage titles, URLs, search times, and paginated results.
- Removes duplicate URLs from BM25 results.
- Provides an interactive map of Washington Game Management Units (GMUs) and Oregon Wildlife Management Units (WMUs).
- Allows searches by state, animal, hunting method, and season, with or without a keyword query.

## Setup

### 1. Clone the repository

```bash
git clone https://github.com/MenoGit/wildsearch.git
cd wildsearch
python3 -m venv .venv
source .venv/bin/activate
python -m pip install Flask Whoosh==2.7.4
```

We developed and tested the project on macOS. The ranking experiments used Python 3.14.6 and Whoosh 2.7.4. On Windows, use `.venv\Scripts\activate` in Command Prompt or `.venv\Scripts\Activate.ps1` in PowerShell instead of the `source` command. Other environments have not been tested.

### 2. Add the search data

The indexes and generated data are stored separately from the source code.

Download [wildsearch-runtime.tar.gz (1.35 GB)](https://github.com/MenoGit/wildsearch/releases/download/v1.0.0/wildsearch-runtime.tar.gz) from the [v1.0.0 release](https://github.com/MenoGit/wildsearch/releases/tag/v1.0.0).

Extract the archive from the repository root:

```bash
tar -xzf ~/Downloads/wildsearch-runtime.tar.gz
```
The indexes and generated data are too large to include in GitHub. Obtain `wildsearch-runtime.tar.gz` from the project authors and extract it from the repository root:

```bash
tar -xzf /path/to/wildsearch-runtime.tar.gz
```

After extraction, the repository should contain these files and directories in addition to the source code:

```text
wildsearch/
├── whoosh_index/
├── whoosh_index_titles/
├── titles.json
└── data/
    ├── pagerank.json
    ├── urls.json
    └── gis/
        ├── washington_gmus.geojson
        └── oregon_wmus.geojson
```

The two indexes take up about 1.58 GB combined. You do not need to run the crawler or rebuild the indexes to use the website if you have these files.

### 3. Run the application

From the repository root, with the virtual environment active:

```bash
python -m flask --app app run --port 5000
```

Open <http://127.0.0.1:5000> in your browser. If port 5000 is already in use, change it to 5001. Press `Ctrl+C` to stop the server.

The map uses Leaflet and OpenStreetMap, so an internet connection is needed to load the map and open the original webpages. Node.js is not required.

## Using the search engine

Enter a query such as `Oregon hunting regulations` or `GMU 578` and select BM25 or PageRank. Under **Advanced Search Filters**, you can narrow the search by state, animal, method, and season.

You can also click a management unit on the map and use its search link. A Washington unit generates a query using its GMU number, while an Oregon unit uses its name followed by `hunting Oregon`.

The state filter limits results to the selected state's wildlife agency website. The other filters match terms in the document text. They do not check regulations or season dates directly.

## Implementation

| File | Purpose |
| --- | --- |
| `crawler.py` | Crawls webpages using breadth-first search, saves text and links, and checkpoints progress. |
| `index.py` | Builds the Whoosh indexes and handles search, filtering, ranking, deduplication, and pagination. |
| `pagerank.py` | Calculates PageRank from the collected hyperlink graph. |
| `app.py` | Loads the search data and serves the Flask application. |
| `static/` and `templates/` | Contain the search interface and interactive map. |
| `tests/` | Contains unit tests and ranking regression tests. |

### Ranking

PageRank uses the original body-text index. Scores are calculated before the application starts using a damping factor of 0.9. At search time, matching documents are ordered by their saved PageRank scores.

The BM25 option uses the title and body index with Whoosh's BM25F scoring. The title boost is 0.5 and the body boost is 1.0. We normalize URLs and remove duplicates before splitting the results into pages of ten.

We kept the original body-only BM25 implementation for comparison in our experiments. It is not a separate option on the website. Title weighting did not show a clear relevance improvement in our reviewed sample, but the enhanced implementation removes repeated URLs. Only BM25 removes duplicates, so it may report a different number of matches than PageRank. If BM25 is selected with only a state filter and no query terms, the results use PageRank order.

## Tests

```bash
python -m unittest discover -s tests -v
```

The ranking regression tests need both saved indexes, `data/pagerank.json`, and `evaluation/ranking_results.csv` from the evaluation files. If these are missing, the regression tests are skipped. If the evaluation files are stored elsewhere, run:

```bash
EVALUATION_DIR=/path/to/evaluation python -m unittest tests.test_ranking_regression -v
```

During the final integration, all 19 tests passed. We also reproduced all 600 saved ranking results from the 20-query evaluation across the three ranking configurations.

## Rebuilding the indexes (optional)

Use the prepared runtime data if you want to reproduce our original results. A new crawl or index build may produce different results. Work in a separate copy of the project so the saved data is not overwritten.

To crawl a new collection and calculate PageRank:

```bash
python crawler.py
python pagerank.py
```

The crawler is configured to collect up to 100,000 pages. It saves the crawled documents in `data/pages/` and writes `data/urls.json` and `edges.csv`.

With the crawled pages available, create the body-only index:

```bash
python -c 'from index import index_documents, PAGES_DIR, INDEX_DIR; index_documents(PAGES_DIR, INDEX_DIR)'
```

With the matching recovered `titles.json` also available, create the title and body index:

```bash
python index.py
```

The index builder looks for documents in `wildsearch-dataset/data/pages/` or `data/pages/` and refuses to overwrite an existing index directory. The title recovery script is not included in the merged repository, so use the provided title data. See [GIS data notes](data/gis/README.md) for the map datasets and their sources.

## Limitations

- The collection covers four websites and may not include the latest regulations or updates.
- The map generates search queries from management units. It does not spatially filter indexed documents or determine land ownership.
- Advanced filters rely on terms found in webpage text, including navigation menus. A matching page may not directly answer the query.
- Some recovered titles are missing or contain extra website interface text.

Always check current regulations and land access with the appropriate agency. WildSearch helps find information; it does not determine whether hunting is permitted at a particular location.

## Sources

- [Washington Department of Fish and Wildlife](https://wdfw.wa.gov/)
- [Oregon Department of Fish and Wildlife](https://myodfw.com/)
- [U.S. Fish and Wildlife Service](https://www.fws.gov/)
- [National Park Service](https://www.nps.gov/)
- [Whoosh documentation](https://whoosh.readthedocs.io/en/latest/)
- [Leaflet](https://leafletjs.com/)
- [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)
