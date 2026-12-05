const questionInput = document.getElementById("question");
const queryForm = document.getElementById("query-form");
const runButton = document.getElementById("run-button");
const statusBanner = document.getElementById("status-banner");
const statusMessage = document.getElementById("status-message");
const outputSection = document.getElementById("output-section");
const emptyState = document.getElementById("empty-state");
const sqlOutput = document.getElementById("sql-output");
const copyButton = document.getElementById("copy-button");
const charCount = document.getElementById("char-count");
const attemptDetails = document.getElementById("attempt-details");
const attemptList = document.getElementById("attempt-list");

function showStatus(message, type) {
  statusMessage.textContent = message;
  statusBanner.className = `status-banner ${type}`;
  statusBanner.classList.remove("hidden");
}

function setLoading(isLoading) {
  runButton.disabled = isLoading;
  runButton.classList.toggle("is-loading", isLoading);
  runButton.querySelector(".run-button-text").textContent = isLoading
    ? "Generating and running…"
    : "Generate SQL";
  runButton.querySelector(".button-arrow").textContent = isLoading ? "" : "→";
}

function createCell(tagName, value) {
  const cell = document.createElement(tagName);
  cell.textContent =
    value === null || value === undefined ? "NULL" : String(value);
  return cell;
}

function renderResults(data) {
  const table = document.getElementById("results-table");
  const thead = table.querySelector("thead");
  const tbody = table.querySelector("tbody");
  thead.replaceChildren();
  tbody.replaceChildren();

  const columns = Array.isArray(data.columns) ? data.columns : [];
  const rows = Array.isArray(data.rows) ? data.rows : [];

  const headingRow = document.createElement("tr");
  columns.forEach((column) => headingRow.appendChild(createCell("th", column)));
  thead.appendChild(headingRow);

  if (rows.length === 0) {
    const row = document.createElement("tr");
    const cell = createCell(
      "td",
      "No records matched your question. Try a different question.",
    );
    cell.colSpan = Math.max(columns.length, 1);
    row.appendChild(cell);
    tbody.appendChild(row);
  } else {
    rows.forEach((record) => {
      const row = document.createElement("tr");
      columns.forEach((column, index) => {
        const value = Array.isArray(record) ? record[index] : record?.[column];
        row.appendChild(createCell("td", value));
      });
      tbody.appendChild(row);
    });
  }

  const rowCount = Number.isInteger(data.row_count)
    ? data.row_count
    : rows.length;
  document.getElementById("row-count").textContent =
    `${rowCount} ${rowCount === 1 ? "row" : "rows"}`;
  document.getElementById("truncated-note").textContent = data.truncated
    ? "Showing the first 100 rows only. Refine your question to narrow the results."
    : "Results are read directly from your SQLite database.";
}

function renderAttemptHistory(history) {
  attemptList.replaceChildren();
  if (!Array.isArray(history) || history.length === 0) {
    attemptDetails.classList.add("hidden");
    return;
  }

  history.forEach((item, index) => {
    const entry = document.createElement("div");
    entry.className = "attempt-entry";

    const title = document.createElement("strong");
    title.textContent = `Attempt ${item.attempt || index + 1} failed`;

    const query = document.createElement("pre");
    query.textContent = item.sql || "";

    const error = document.createElement("p");
    error.textContent = `SQLite error: ${item.error || "Unknown error"}`;

    entry.append(title, query, error);
    attemptList.appendChild(entry);
  });

  attemptDetails.classList.remove("hidden");
  attemptDetails.open = false;
}

async function runQuestion(event) {
  if (event) event.preventDefault();
  const question = questionInput.value.trim();

  if (!question) {
    showStatus("Please type a question before generating SQL.", "error");
    questionInput.focus();
    return;
  }

  if (question.length > 1000) {
    showStatus("Please keep your question under 1,000 characters.", "error");
    return;
  }

  setLoading(true);
  outputSection.classList.add("hidden");
  emptyState.classList.add("hidden");
  attemptDetails.classList.add("hidden");
  showStatus(
    "AI is reading your database schema and preparing a query…",
    "loading",
  );

  try {
    const response = await fetch("/api/query", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question }),
    });

    let data;
    try {
      data = await response.json();
    } catch {
      throw new Error(
        "The server returned an unreadable response. Check the VS Code terminal.",
      );
    }

    if (!response.ok || !data.success) {
      if (data.last_sql) {
        sqlOutput.textContent = data.last_sql;
        outputSection.classList.remove("hidden");
      }
      const extra = data.details ? ` ${data.details}` : "";
      showStatus(
        `${data.error || "The request could not be completed."}${extra}`,
        "error",
      );
      return;
    }

    sqlOutput.textContent = data.sql || "-- No SQL was returned";
    document.getElementById("query-state").textContent = data.corrected
      ? "SELF-CORRECTED"
      : "EXECUTED";
    document
      .getElementById("query-state")
      .classList.toggle("corrected", Boolean(data.corrected));

    const correctionInfo = document.getElementById("correction-info");
    if (data.corrected) {
      correctionInfo.textContent = `AI corrected the SQL automatically. ${data.corrections || 0} correction attempt(s) used.`;
      correctionInfo.classList.add("corrected");
    } else {
      correctionInfo.textContent =
        "No correction was needed. The generated SQL executed successfully.";
      correctionInfo.classList.remove("corrected");
    }

    renderAttemptHistory(data.attempt_history);
    renderResults(data);
    outputSection.classList.remove("hidden");
    emptyState.classList.add("hidden");
    showStatus(
      data.message || "Query generated and executed successfully.",
      "success",
    );
  } catch (error) {
    showStatus(`Could not complete the request. ${error.message}`, "error");
    if (outputSection.classList.contains("hidden"))
      emptyState.classList.remove("hidden");
  } finally {
    setLoading(false);
  }
}

queryForm.addEventListener("submit", runQuestion);

questionInput.addEventListener("input", () => {
  charCount.textContent = `${questionInput.value.length} / 1000`;
});

questionInput.addEventListener("keydown", (event) => {
  if ((event.ctrlKey || event.metaKey) && event.key === "Enter") {
    runQuestion(event);
  }
});

document.querySelectorAll(".example-card").forEach((button) => {
  button.addEventListener("click", () => {
    questionInput.value = button.dataset.question || "";
    charCount.textContent = `${questionInput.value.length} / 1000`;
    questionInput.focus();
    questionInput.scrollIntoView({ behavior: "smooth", block: "center" });
  });
});

copyButton.addEventListener("click", async () => {
  const sql = sqlOutput.textContent;
  if (!sql) return;

  try {
    await navigator.clipboard.writeText(sql);
    showStatus("SQL query copied to your clipboard.", "success");
  } catch {
    showStatus(
      "Clipboard access was blocked by your browser. Select the SQL text and copy it manually.",
      "error",
    );
  }
});

async function checkServer() {
  const status = document.getElementById("connection-status");
  const label = document.getElementById("connection-label");
  try {
    const response = await fetch("/health", { cache: "no-store" });
    if (!response.ok) throw new Error("Server unavailable");
    status.classList.remove("offline");
    status.classList.add("online");
    label.textContent = "Local server connected";
  } catch {
    status.classList.remove("online");
    status.classList.add("offline");
    label.textContent = "Server connection issue";
  }
}

// Sidebar navigation: scroll to the correct workspace section and keep
// the selected navigation item highlighted.
const sidebarNavLinks = Array.from(
  document.querySelectorAll(".side-nav .nav-link"),
);

function setActiveNav(activeLink) {
  sidebarNavLinks.forEach((link) => {
    const isActive = link === activeLink;
    link.classList.toggle("active", isActive);
    if (isActive) {
      link.setAttribute("aria-current", "page");
    } else {
      link.removeAttribute("aria-current");
    }
  });
}

sidebarNavLinks.forEach((link) => {
  link.addEventListener("click", (event) => {
    const targetSelector = link.getAttribute("href");
    if (!targetSelector || !targetSelector.startsWith("#")) return;

    const target = document.querySelector(targetSelector);
    if (!target) return;

    event.preventDefault();
    setActiveNav(link);
    target.scrollIntoView({ behavior: "smooth", block: "start" });
    history.replaceState(null, "", targetSelector);
  });
});

// Keep the active state in sync when a user scrolls manually. The two
// right-rail sections are observed independently; the workspace link is
// restored when the page is scrolled back to the top.
const navigationTargets = [
  {
    selector: "#schema-overview",
    link: sidebarNavLinks.find((item) => item.hash === "#schema-overview"),
  },
  {
    selector: "#how-it-works",
    link: sidebarNavLinks.find((item) => item.hash === "#how-it-works"),
  },
].filter((item) => item.link && document.querySelector(item.selector));

if ("IntersectionObserver" in window && navigationTargets.length) {
  const navObserver = new IntersectionObserver(
    (entries) => {
      const visible = entries
        .filter((entry) => entry.isIntersecting)
        .sort((a, b) => b.intersectionRatio - a.intersectionRatio)[0];
      if (!visible) return;
      const match = navigationTargets.find(
        (item) => item.selector === `#${visible.target.id}`,
      );
      if (match) setActiveNav(match.link);
    },
    { rootMargin: "-18% 0px -62% 0px", threshold: [0, 0.15, 0.35, 0.6] },
  );

  navigationTargets.forEach((item) =>
    navObserver.observe(document.querySelector(item.selector)),
  );
}

window.addEventListener(
  "scroll",
  () => {
    if (window.scrollY < 80 && sidebarNavLinks[0])
      setActiveNav(sidebarNavLinks[0]);
  },
  { passive: true },
);

checkServer();
