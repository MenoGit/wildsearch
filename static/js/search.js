const searchForm = document.querySelector(".search-form");
const resultsContainer = document.getElementById("search-results");
const rankingSelector = document.getElementById("ranking");
const filterSelectors = {
    state: document.getElementById("state-filter"),
    animal: document.getElementById("animal-filter"),
    method: document.getElementById("method-filter"),
    season: document.getElementById("season-filter")
};
const initialMessage = resultsContainer.textContent.trim();

// The search shown in the results panel: { query, ranking, filters }
let currentSearch = null;
let activeRequest = null;

function readFilters() {
    const filters = {};

    for (const [name, selector] of Object.entries(filterSelectors)) {
        if (selector.value) {
            filters[name] = selector.value;
        }
    }
    return filters;
}

function isEmptySearch(search) {
    return search.query.trim() === "" && Object.keys(search.filters).length === 0;
}

function describeSearch(search, rankingUsed) {
    const parts = [];

    if (search.query) {
        parts.push(`"${search.query}"`);
    }
    for (const [name, value] of Object.entries(search.filters)) {
        const option = [...filterSelectors[name].options].find(o => o.value === value);
        parts.push(option.textContent);
    }
    if (rankingUsed && rankingUsed !== search.ranking) {
        parts.push("sorted by PageRank (BM25 needs a keyword or another filter)");
    }
    return parts.join(" · ");
}

export async function searchWildSearch(query) {
    const search = {
        query: query,
        ranking: rankingSelector.value,
        filters: readFilters()
    };

    if (isEmptySearch(search)) {
        return;
    }
    await runSearch(search, 1);
}

// Search for a map region. A different selected state would always conflict
// with the region, so switch it to the region's state.
export async function searchRegion(query, state) {
    const stateSelector = filterSelectors.state;

    if (stateSelector.value && stateSelector.value !== state) {
        stateSelector.value = state;
    }
    await searchWildSearch(query);
}

// Pagination passes the same search object back in, so every page uses the
// query, ranking and filters of page 1.
async function runSearch(search, page) {
    currentSearch = search;

    // Cancel the previous request so a slow response can't replace this one.
    if (activeRequest) {
        activeRequest.abort();
    }
    const controller = new AbortController();
    activeRequest = controller;

    const params = new URLSearchParams({
        q: search.query,
        ranking: search.ranking,
        page: page,
        ...search.filters
    });

    const url = `/search?${params.toString()}`;

    resultsContainer.textContent = "Searching...";

    try {
        const response = await fetch(url, { signal: controller.signal });

        if (!response.ok) {
            throw new Error("Search request failed");
        }

    const data = await response.json();

    // A newer search has started, so discard this response.
    if (controller.signal.aborted) {
        return;
    }

    resultsContainer.replaceChildren();

    const summary = document.createElement("p");
    summary.className = "search-summary";

    summary.textContent =
        `${data.total} results found in ${data.elapsed.toFixed(2)} seconds`;

    resultsContainer.appendChild(summary);

    const description = document.createElement("p");
    description.className = "search-summary";
    description.textContent = describeSearch(search, data.ranking_used);
    resultsContainer.appendChild(description);

    if (data.total === 0) {
        const noResults = document.createElement("p");
        noResults.textContent = "No results found. Try a different search.";
        resultsContainer.appendChild(noResults);
        return;
    }

    for (const result of data.results) {
        const card = document.createElement("div");
        card.className = "result-card";

        const link = document.createElement("a");
        link.href = result.url;
        link.textContent = result.title || result.url;

        link.target = "_blank";
        link.rel = "noopener noreferrer";

        const urlText = document.createElement("p");
        urlText.className = "result-url";
        urlText.textContent = result.url;

        card.appendChild(link);
        card.appendChild(urlText);
        resultsContainer.appendChild(card);

    }

    const pagination = document.createElement("div");
    pagination.className = "pagination";

    const totalPages = Math.ceil(data.total / 10);

    if (page > 1) {
        const previousButton = document.createElement("button");
        previousButton.textContent = "← Previous";

        previousButton.addEventListener("click", async function() {
            await runSearch(search, page - 1);

            resultsContainer.scrollIntoView({
                behavior: "smooth",
                block: "start"
            });
        });

        pagination.appendChild(previousButton);
    }

    const pageInfo = document.createElement("span");
    pageInfo.textContent = `Page ${page} of ${totalPages}`;
    pagination.appendChild(pageInfo);

    if (page < totalPages) {
        const nextButton = document.createElement("button");
        nextButton.textContent = "Next →";

        nextButton.addEventListener("click", async function() {
            await runSearch(search, page + 1);

            resultsContainer.scrollIntoView({
                behavior: "smooth",
                block: "start"
            });
        });

        pagination.appendChild(nextButton);
    }

    if (data.total > 0) {
        resultsContainer.appendChild(pagination);
    }

    } catch (error) {
        if (controller.signal.aborted) {
            return;
        }
        resultsContainer.textContent = "Search failed. Please try again.";
        console.error(error);
    }

}

searchForm.addEventListener("submit", function(event) {
    event.preventDefault();

    const searchInput = searchForm.querySelector('input[name="q"]');
    const query = searchInput.value.trim();

    searchWildSearch(query);
});

// Refresh the displayed search when a dropdown changes, so the results always
// match the selected ranking and filters.
function refreshSearch() {
    if (!currentSearch) {
        return;
    }

    const search = {
        query: currentSearch.query,
        ranking: rankingSelector.value,
        filters: readFilters()
    };

    if (isEmptySearch(search)) {
        activeRequest.abort();
        currentSearch = null;
        resultsContainer.textContent = initialMessage;
        return;
    }
    runSearch(search, 1);
}

for (const selector of [rankingSelector, ...Object.values(filterSelectors)]) {
    selector.addEventListener("change", refreshSearch);
}
