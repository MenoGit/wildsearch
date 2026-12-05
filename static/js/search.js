
const searchForm = document.querySelector(".search-form");
const resultsContainer = document.getElementById("search-results");

export async function searchWildSearch(query) {
    if (query.trim() === "") {
        return;
    }

    const url = `/search?q=${encodeURIComponent(query)}&ranking=pagerank&page=1`;

    const response = await fetch(url);
    const data = await response.json();

    resultsContainer.replaceChildren();

    const summary = document.createElement("p");
    summary.className = "search-summary";

    summary.textContent =
        `${data.total} results found in ${data.elapsed.toFixed(2)} seconds`;

    resultsContainer.appendChild(summary);

    for (const result of data.results) {
        const card = document.createElement("div");
        card.className = "result-card";

        const link = document.createElement("a");
        link.href = result.url;
        link.textContent = result.url;
        link.target = "_blank";
        link.rel = "noopener noreferrer";

        card.appendChild(link);
        resultsContainer.appendChild(card);

    }

}

searchForm.addEventListener("submit", function(event) {
    event.preventDefault();

    const searchInput = searchForm.querySelector('input[name="q"]');
    const query = searchInput.value.trim();

    searchWildSearch(query);
});



