const searchForm = document.querySelector(".search-form");
const resultsContainer = document.getElementById("search-results");
const rankingSelector = document.getElementById("ranking");
const stateFilter = document.getElementById("state-filter");
const animalFilter = document.getElementById("animal-filter");
const methodFilter = document.getElementById("method-filter");
const seasonFilter = document.getElementById("season-filter");

export async function searchWildSearch(query, page=1) {
    const state = stateFilter ? stateFilter.value : "";
    const animal = animalFilter ? animalFilter.value : "";
    const method = methodFilter ? methodFilter.value : "";
    const season = seasonFilter ? seasonFilter.value : "";

    if (query.trim() === "" && !state && !animal && !method && !season) {
        return;
    }
    const ranking = rankingSelector.value;

    const params = new URLSearchParams({
        q: query,
        ranking: ranking,
        page: page,
        state: state,
        animal: animal,
        method: method,
        season: season
    });

    const url = `/search?${params.toString()}`;

    resultsContainer.textContent = "Searching...";

    try {
        const response = await fetch(url);

        if (!response.ok) {
            throw new Error("Search request failed");
        }

    const data = await response.json();
    resultsContainer.replaceChildren();

    const summary = document.createElement("p");
    summary.className = "search-summary";

    summary.textContent =
        `${data.total} results found in ${data.elapsed.toFixed(2)} seconds`;

    resultsContainer.appendChild(summary);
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
            await searchWildSearch(query, page -1);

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
            await searchWildSearch(query, page + 1);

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
