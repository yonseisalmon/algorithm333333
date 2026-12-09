const form = document.querySelector("#search-form");
const queryInput = document.querySelector("#query");
const algorithmSelect = document.querySelector("#algorithm");
const searchButton = document.querySelector("#search-button");
const book = document.querySelector("#book");
const resultsElement = document.querySelector("#results");
const statusElement = document.querySelector("#status");
const pageInfo = document.querySelector("#page-info");
const previousButton = document.querySelector("#previous");
const nextButton = document.querySelector("#next");

let currentQuery = "";
let currentAlgorithm = "KMP";
let currentPage = 1;
let totalResults = 0;
let pageSize = 50;

async function loadBook() {
  try {
    const response = await fetch("/api/text");

    if (!response.ok) {
      throw new Error(`전문을 불러오지 못했습니다 (${response.status}).`);
    }

    book.value = await response.text();
    statusElement.textContent = "검색어를 입력하세요.";
    searchButton.disabled = false;
  } catch (error) {
    book.value = "";
    statusElement.textContent = error.message;
  }
}

function showResults(data) {
  resultsElement.replaceChildren();

  for (const match of data.results) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "result";
    button.textContent = `#${match.number} · ${match.line}번째 줄, ${match.column}번째 열`;
    button.addEventListener("click", () => {
      book.focus();
      book.setSelectionRange(match.start, match.end);

      const lineHeight = Number.parseFloat(getComputedStyle(book).lineHeight);
      book.scrollTop = Math.max(
        0,
        (match.line - 1) * lineHeight - book.clientHeight / 3,
      );
    });
    resultsElement.append(button);
  }

  totalResults = data.total;
  currentPage = data.page;
  pageSize = data.page_size;
  const pageCount = Math.max(1, Math.ceil(totalResults / pageSize));
  const firstResult = totalResults === 0 ? 0 : (currentPage - 1) * pageSize + 1;
  const lastResult = Math.min(currentPage * pageSize, totalResults);

  statusElement.textContent =
    `${totalResults.toLocaleString()}개 · ${data.algorithm} · ` +
    `문자 비교 ${data.comparisons.toLocaleString()}회`;
  pageInfo.textContent =
    `${firstResult.toLocaleString()}–${lastResult.toLocaleString()} / ` +
    `${totalResults.toLocaleString()} · ${currentPage}/${pageCount} 페이지`;
  previousButton.disabled = currentPage <= 1;
  nextButton.disabled = currentPage >= pageCount;
}

async function search(page = 1) {
  const parameters = new URLSearchParams({
    q: currentQuery,
    algorithm: currentAlgorithm,
    page: String(page),
  });
  searchButton.disabled = true;
  previousButton.disabled = true;
  nextButton.disabled = true;
  statusElement.textContent = "검색 중...";
  resultsElement.replaceChildren();

  try {
    const response = await fetch(`/api/search?${parameters}`);
    const data = await response.json();

    if (!response.ok) {
      throw new Error(data.error || `검색에 실패했습니다 (${response.status}).`);
    }

    showResults(data);

    if (data.total === 0) {
      statusElement.textContent = "검색 결과가 없습니다.";
    }
  } catch (error) {
    statusElement.textContent = error.message;
    pageInfo.textContent = "-";
  } finally {
    searchButton.disabled = false;
  }
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  currentQuery = queryInput.value;
  currentAlgorithm = algorithmSelect.value;
  search(1);
});

previousButton.addEventListener("click", () => {
  if (currentPage > 1) {
    search(currentPage - 1);
  }
});

nextButton.addEventListener("click", () => {
  if (currentPage * pageSize < totalResults) {
    search(currentPage + 1);
  }
});

loadBook();
