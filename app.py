from flask import Flask, render_template, request, send_from_directory, jsonify
import json
from whoosh import index
from index import (
    search_pagerank, build_doc_mapping, search_BM25,
    build_state_docs, find_allowed_docs, STATE_HOSTS
)
from pagerank import load_ranks
from time import perf_counter

app = Flask(__name__)
ix = index.open_dir("whoosh_index")
ix_titles = index.open_dir("whoosh_index_titles")
ranks = load_ranks("data/pagerank.json")
mapping = build_doc_mapping(ix)

# Docnums differ between the two indexes, so each one needs its own sets.
state_docs = build_state_docs(ix)
state_docs_titles = build_state_docs(ix_titles)

with open("titles.json", "r", encoding="utf-8") as f:
    titles = json.load(f)

with open("data/urls.json", "r", encoding="utf-8") as f:
    urls = json.load(f)

url_to_title = {
    url: titles.get(str(doc_id)) or url
    for doc_id, url in enumerate(urls)
}

@app.route("/")

def home():
    return render_template("index.html") 

@app.route("/search")
def search():

    query = request.args.get("q", "").strip()
    ranking = request.args.get("ranking", "pagerank").lower()
    page = request.args.get("page", 1 , type=int)

    filters = {
        name: request.args.get(name, "").strip().lower()
        for name in ("state", "animal", "method", "season")
    }
    has_filters = any(filters.values())

    if query == "" and not has_filters:
        return "Error: Query is empty", 400 

    if ranking not in ("bm25", "pagerank"):
        return "Error: Invalid ranking method", 400

    if page < 1:
        return "Error: Invalid page request", 400

    if filters["state"] and filters["state"] not in STATE_HOSTS:
        return "Error: Invalid state", 400

    start = perf_counter()

    # BM25 needs words to score. Without a keyword, score the filter words.
    # A state alone has no words, so those results use PageRank order.
    bm25_query = query or " ".join(
        filters[name] for name in ("animal", "method", "season") if filters[name]
    )
    ranking_used = ranking if bm25_query else "pagerank"

    if ranking_used == "pagerank":
        allowed = find_allowed_docs(ix, state_docs, **filters)
        total_matches, results = search_pagerank(
            ix, query, ranks, mapping, page, allowed=allowed
        )
    else:
        allowed = find_allowed_docs(ix_titles, state_docs_titles, **filters)
        total_matches, results = search_BM25(
            ix_titles, bm25_query, True, page, deduplicate=True, allowed=allowed
        )

    elapsed = perf_counter() - start
    for url, score in results:
        print(f"{url}, {score}")
    print(f"\nSearch time: {elapsed:.4f} seconds")

    response = {
        "query": query,
        "ranking": ranking,
        "page": page,
        "total": total_matches,
        "elapsed": elapsed,
        "results": [
        {
            "url": url,
            "title": url_to_title.get(url, url),
            "score": score
        }
        for url, score in results
        ]
    }

    if has_filters:
        response["filters"] = filters
        response["ranking_used"] = ranking_used

    return jsonify(response)

@app.route("/washington_map_test")
def washington_map_test():
    return render_template("washington_map_test.html") 

@app.route("/api/gis/washington")
def load_washington_gis():
    return send_from_directory("data/gis", "washington_gmus.geojson")

@app.route("/api/gis/oregon")
def load_oregon_gis():
    return send_from_directory("data/gis", "oregon_wmus.geojson")

if __name__ == "__main__":
    app.run(debug=True)


