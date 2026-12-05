
const searchForm = document.querySelector(".search-form");
const resultsContainer = document.getElementById("search-results");
const rankingSelector = document.getElementById("ranking");

export async function searchWildSearch(query, page=1) {
    if (query.trim() === "") {
        return;
    }
    const ranking = rankingSelector.value;

    const url = `/search?q=${encodeURIComponent(query)}&ranking=${ranking}&page=${page}`;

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



