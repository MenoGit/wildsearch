"""
index using BM25
Run with:  python3 index.py
"""

import os
import json
import sys

from whoosh.index import create_in, open_dir, exists_in
from whoosh.fields import Schema, TEXT, ID
from whoosh.qparser import QueryParser, OrGroup, AndGroup, MultifieldParser
from whoosh.filedb.filestore import FileStorage
from urllib.parse import urlsplit, urlunsplit, unquote

PAGES_DIR = "wildsearch-dataset/data/pages"
INDEX_DIR = "whoosh_index"
PAGE_SIZE = 10

TITLE_INDEX_DIR = "whoosh_index_titles"
TITLES_FILE = "titles.json"
TITLE_BOOST = 0.5

# Each state filter selects the pages of that state's wildlife agency.
STATE_HOSTS = {
    "washington": "wdfw.wa.gov",
    "oregon": "myodfw.com"
}

#settings

#def get_schema():
#    "schema off the things the crawler collected"
#    return Schema(
#        id=ID(stored=True, unique=True),
#        url=ID(stored=True),
#        text=TEXT(stored=True)
#    )

def get_schema(include_titles=False):
    fields = {
        "id": ID(stored=True, unique=True),
        "url": ID(stored=True),
        "text": TEXT(stored=True)
    }

    if include_titles:
        fields["title"] = TEXT(stored=True)

    return Schema(**fields)

def check_index(index_dir):
    return os.path.exists(index_dir) and exists_in(index_dir)


def initialize_index(index_dir, schema):
    if not os.path.exists(index_dir):
        os.makedirs(index_dir)
    storage = FileStorage(index_dir)
    return storage.create_index(schema)


def get_index(index_dir):
    return open_dir(index_dir)


#def configure_query_parser(index_instance, conjunctive=True):
    #and/or
#    group_mode = AndGroup if conjunctive else OrGroup
#    return QueryParser("text", index_instance.schema, group=group_mode)

def configure_query_parser(index_instance, conjunctive=True):

    group_mode = AndGroup if conjunctive else OrGroup

    if "title" in index_instance.schema:
        return MultifieldParser(
            ["title", "text"],
            index_instance.schema,
            fieldboosts={
                "title": TITLE_BOOST,
                "text": 1.0
            },
            group=group_mode
        )

    return QueryParser(
        "text",
        index_instance.schema,
        group=group_mode
    )


def load_titles():
    if not os.path.exists(TITLES_FILE):
        print("Titles file not found.")
        return {}

    with open(TITLES_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def write_documents_to_index(ix, pages_dir):
    include_titles = "title" in ix.schema
    titles = load_titles() if include_titles else {}

    if include_titles:
        print(f"Loaded {sum(1 for t in titles.values() if t)} titles.")

    if not os.path.exists(pages_dir) and os.path.exists("data/pages"):
        pages_dir = "data/pages"

    if not os.path.exists(pages_dir):
        print(f"Error: '{pages_dir}' directory not found ")
        print("Check if dataset is in /wildsearch")
        sys.exit(1)

    file_list = [f for f in os.listdir(pages_dir) if f.endswith(".json") and not f.startswith("._")]
    print(f"Indexing {len(file_list)} files from '{pages_dir}'")

    with ix.writer(procs=1, limitmb=256) as writer:
        for file_name in file_list:
            file_path = os.path.join(pages_dir, file_name)
            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    data = json.load(f)

                    document = {
                        "id": str(data["id"]),
                        "url": data["url"],
                        "text": data["text"]
                    }

                    if include_titles:
                        document["title"] = titles.get(str(data["id"])) or ""

                    writer.add_document(**document)

            except Exception as e:
                print(f"Warning: Failed to parse file {file_name}. Reason: {e}")

def build_doc_mapping(ix):
    mapping = {}

    with ix.searcher() as searcher:
        for docnum in searcher.reader().all_doc_ids():
            fields = searcher.stored_fields(docnum)
            mapping[docnum] = int(fields["id"])
    return mapping

def build_state_docs(ix):
    """Map each state to the set of docnums on its agency's website.

    Docnums differ between indexes, so build this once for each index.
    """
    state_docs = {state: set() for state in STATE_HOSTS}

    with ix.searcher() as searcher:
        for docnum in searcher.reader().all_doc_ids():
            host = urlsplit(searcher.stored_fields(docnum)["url"]).netloc.lower()

            for state, state_host in STATE_HOSTS.items():
                if host == state_host:
                    state_docs[state].add(docnum)
    return state_docs


def find_allowed_docs(ix, state_docs, state="", animal="", method="", season=""):
    """Return the docnums that pass every filter, or None if no filter is set.

    Filters only restrict results; they never change a document's score.
    They match body text only, so both indexes allow the same pages.
    """
    if not any([state, animal, method, season]):
        return None

    allowed = None

    if state:
        allowed = set(state_docs[state])

    parser = QueryParser("text", ix.schema, group=AndGroup)

    with ix.searcher() as searcher:
        for value in (animal, method, season):
            if value:
                docs = set(searcher.docs_for_query(parser.parse(value)))
                allowed = docs if allowed is None else allowed & docs

    return allowed


def search_pagerank(ix, query_str, ranks, mapping, page=1, allowed=None):

    parser = configure_query_parser(ix, conjunctive=True)
    parsed_query = parser.parse(query_str)

    with ix.searcher() as searcher:

        if allowed is not None and not query_str:
            # Filters without a keyword: rank every page that passes them.
            matching_docs = sorted(allowed)
        else:
            matching_docs = searcher.docs_for_query(parsed_query)

            if allowed is not None:
                matching_docs = [d for d in matching_docs if d in allowed]

        results = []

        for docnum in matching_docs:
            crawler_id = mapping[docnum]
            score = ranks[crawler_id];
            results.append((docnum, score))

        total_matches = len(results)

        results.sort(key=lambda x: x[1], reverse=True)

        end = page * PAGE_SIZE 
        start = end - PAGE_SIZE 
        
        top_docs = results[start:end]
        top_results = []
        for docnum, score in top_docs:
            url = searcher.stored_fields(docnum)["url"]
            top_results.append((url,score))
        return total_matches, top_results 
def normalize_url(url):
    parts = urlsplit(url)
    path = unquote(parts.path)

    if parts.netloc.lower() == "myodfw.com":
        if path.startswith("/index.php/"):
            path = path[len("/index.php"):]

    return urlunsplit((
        parts.scheme.lower(),
        parts.netloc.lower(),
        path,
        parts.query,
        ""
    ))

def search_BM25(ix, query_str, conjunctive=True, page=1,
                deduplicate=False, allowed=None):

    # Whoosh treats an empty filter set as "no filter".
    if allowed is not None and not allowed:
        return 0, []

    parser = configure_query_parser(
        ix, conjunctive=conjunctive
    )
    parsed_query = parser.parse(query_str)

    with ix.searcher() as searcher:

        if deduplicate or allowed is not None:
            matching_docs = searcher.search(
                parsed_query, limit=None, filter=allowed
            )
        else:
            # Keep this limit: the saved original BM25 evaluation results
            # depend on Whoosh's top-k scoring and change with limit=None.
            matching_docs = searcher.search(
                parsed_query, limit=PAGE_SIZE * page
            )

        seen = set()
        results = []

        for hit in matching_docs:
            url = hit["url"]

            if deduplicate:
                normalized = normalize_url(url)

                if normalized in seen:
                    continue

                seen.add(normalized)

            results.append((url, hit.score))

        total_matches = (
            len(results) if deduplicate else len(matching_docs)
        )

        end = page * PAGE_SIZE
        start = end - PAGE_SIZE

        return total_matches, results[start:end]


def search_index(ix, query_str, limit, conjunctive, option="All"):
    parser = configure_query_parser(ix, conjunctive=conjunctive)
    parsed_query = parser.parse(query_str)
    
    with ix.searcher() as searcher:
        results = searcher.search(parsed_query, limit=limit)
        total_matches = len(results)
        hits_list = [{"id":hit["id"], "url": hit["url"]} for hit in results]
        return total_matches, hits_list



def index_documents(pages_dir, index_dir, include_titles=False):

    if os.path.exists(index_dir):
        print(f"Error: '{index_dir}' already exists.")
        print("Stopping to prevent overwriting an existing index.")
        return

    schema = get_schema(include_titles=include_titles)
    ix = initialize_index(index_dir, schema)

    write_documents_to_index(ix, pages_dir)

    print(f"Inverted index is ready '{index_dir}'.")


def execute_search(index_dir, query_str, limit=10, conjunctive=True):
    if not check_index(index_dir):
        print(f"Error: Inverted index not found at '{index_dir}'")
        return

    ix = get_index(index_dir)
    total_matches, hits = search_index(ix, query_str, limit, conjunctive)
    
    print(f"\n________ Found {total_matches} total matches (Showing Top {limit}) ________")
    if not hits:
        print("No matching tuples found.")
        return

    for idx, hit in enumerate(hits, start=1):
        print(f"[{idx}] DocID: {hit['id']} | URL: {hit['url']}")


def query_session():
    limit = 10
    conjunctive = True

    while True:
        mode_str = "CONJUNCTIVE (AND)" if conjunctive else "DISJUNCTIVE (OR)"
        print(f"\nCurrent Limit: {limit} | Mode: {mode_str}")
        print("Commands: 1. !limit <int> | 2. !mode and/or | 3. !exit")
        
        try:
            user_input = input("Enter query or command: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nExiting")
            break

        if not user_input:
            continue

        if user_input.startswith("!"):
            parts = user_input.split()
            cmd = parts[0].lower()
            
            if cmd == "!exit":
                print("Exiting")
                break
                
            elif cmd == "!limit" and len(parts) > 1:
                try:
                    limit = int(parts[1])
                    print(f"limit set to: {limit}")
                except ValueError:
                    print("Error: must be an integer.")
                    
            elif cmd == "!mode" and len(parts) > 1:
                arg = parts[1].lower()
                if arg == "and":
                    conjunctive = True
                    print("Changed mode to: CONJUNCTIVE (AND)")
                elif arg == "or":
                    conjunctive = False
                    print("Changed mode to: DISJUNCTIVE (OR)")
                else:
                    print("Error: type either 'and' or 'or'.")
            else:
                print("Error: Unknown command.")
            continue

        execute_search(INDEX_DIR, user_input, limit=limit, conjunctive=conjunctive)


def main():
    index_documents(
        PAGES_DIR,
        TITLE_INDEX_DIR,
        include_titles=True
    )

if __name__ == "__main__":
    main()
