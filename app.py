from flask import Flask, render_template, request, send_from_directory, jsonify
from whoosh import index
from index import search_pagerank, build_doc_mapping, search_BM25
from pagerank import load_ranks
from time import perf_counter

app = Flask(__name__)
ix = index.open_dir("whoosh_index")
ranks = load_ranks("data/pagerank.json")
mapping = build_doc_mapping(ix)

@app.route("/")

def home():
    return render_template("index.html") 

@app.route("/search")
def search():

    query = request.args.get("q", "").strip()
    ranking = request.args.get("ranking", "pagerank").lower()
    page = request.args.get("page", 1 , type=int)

    state = request.args.get("state", "").strip().lower()
    animal = request.args.get("animal", "").strip().lower()
    method = request.args.get("method", "").strip().lower()
    season = request.args.get("season", "").strip().lower()

    if query == "" and not any([state, animal, method, season]):
        return "Error: Query and filters are all empty", 400 

    if ranking not in ("bm25", "pagerank"):
        return "Error: Invalid ranking method", 400

    if page < 1:
        return "Error: Invalid page request", 400

    start = perf_counter()

    if ranking == "pagerank": 
        total_matches, results = search_pagerank(
            ix, query, ranks, mapping, page,
            state=state, animal=animal, method=method, season=season
        )
    else:
        total_matches, results = search_BM25(
            ix, query, True, page,
            state=state, animal=animal, method=method, season=season
        )

    elapsed = perf_counter() - start
    for url, score in results:
        print(f"{url}, {score}")
    print(f"\nSearch time: {elapsed:.4f} seconds")

    return jsonify({
        "query": query,
        "filters": {
            "state": state,
            "animal": animal,
            "method": method,
            "season": season
        },
        "ranking": ranking,
        "page": page,
        "total": total_matches,
        "elapsed": elapsed,
        "results": [
            {"url": url, "score": score}
            for url, score in results
        ]
    })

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
