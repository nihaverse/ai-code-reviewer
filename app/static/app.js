const form = document.getElementById("review-form");
const statusEl = document.getElementById("status");
const summaryEl = document.getElementById("summary");
const resultsEl = document.getElementById("results");
const button = document.getElementById("submit-btn");
const filtersEl = document.getElementById("filters");
const categoryEl = document.getElementById("filter-category");
const severityEl = document.getElementById("filter-severity");
const hideFpEl = document.getElementById("hide-fp");
const shownCountEl = document.getElementById("shown-count");
let allFindings = [];
let llmUsed = true;

// Build an element and set text safely (textContent never parses HTML).
function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined && text !== null) node.textContent = text;
  return node;
}

function noteFor(f) {
  if (f.category === "style") {
    return "Style issue: see the tool message above. No AI call needed.";
  }
  if (f.severity === "low") {
    return "No AI explanation: repeated low-severity finding. See the first examples of this rule above.";
  }
  return "No AI explanation available for this finding.";
}

function renderSummary(findings) {
  const counts = { security: 0, bug: 0, style: 0 };
  let falsePositives = 0;
  for (const f of findings) {
    counts[f.category] += 1;
    if (f.likely_false_positive) falsePositives += 1;
  }
  summaryEl.replaceChildren(
    el("span", "chip", `${findings.length} findings`),
    el("span", "chip", `${counts.security} security`),
    el("span", "chip", `${counts.bug} bugs`),
    el("span", "chip", `${counts.style} style`),
    el("span", "chip", `${falsePositives} likely false positives`)
  );
}

function showWarnings(warnings) {
  const box = document.getElementById("warning");
  box.textContent = (warnings || []).join(" ");
  box.hidden = box.textContent === "";
}

function renderFinding(f) {
  const card = el("article", `card sev-${f.severity}` + (f.likely_false_positive ? " fp" : ""));

  const head = el("div", "card-head");
  head.append(
    el("span", `badge sev-${f.severity}`, f.severity),
    el("span", `badge cat-${f.category}`, f.category),
    el("span", "rule", `${f.rule_id} · ${f.source}`)
  );
  if (f.likely_false_positive) head.append(el("span", "badge fp-tag", "likely false positive"));
  card.append(head);

  card.append(el("div", "loc", `${f.file}:${f.line}`));
  card.append(el("p", "msg", f.message));

  if (f.explanation) {
    const box = el("div", "ai");
    box.append(el("strong", null, "Explanation"), el("p", null, f.explanation));
    if (f.suggested_fix) {
      box.append(el("strong", null, "Suggested fix"), el("pre", null, f.suggested_fix));
    }
    if (f.confidence !== null) {
      box.append(el("small", null, `LLM confidence: ${Math.round(f.confidence * 100)}%`));
    }
    card.append(box);
    } else if (llmUsed) {
    card.append(el("p", "note", noteFor(f)));
  }
  return card;
}

function applyFilters() {
  const shown = allFindings.filter(
    (f) =>
      (categoryEl.value === "all" || f.category === categoryEl.value) &&
      (severityEl.value === "all" || f.severity === severityEl.value) &&
      !(hideFpEl.checked && f.likely_false_positive)
  );
  shownCountEl.textContent = `Showing ${shown.length} of ${allFindings.length}`;
  resultsEl.replaceChildren(...shown.map(renderFinding));
}

filtersEl.addEventListener("change", applyFilters);

function errorMessage(data, status) {
  if (typeof data.detail === "string") return data.detail;
  if (Array.isArray(data.detail) && data.detail.length > 0) {
    return data.detail.map((d) => d.msg.replace(/^Value error, /, "")).join("; ");
  }
  return `Request failed (status ${status}).`;
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  button.disabled = true;
  summaryEl.replaceChildren();
  resultsEl.replaceChildren();
  filtersEl.hidden = true;
  document.getElementById("warning").hidden = true;
  statusEl.textContent = "Analysing… this can take a minute for large repos.";
  statusEl.textContent = "Analysing… this can take a minute for large repos.";

  llmUsed = document.getElementById("use-llm").checked;

  try {
    const response = await fetch("/review", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        repo_url: document.getElementById("repo-url").value,
        use_llm: document.getElementById("use-llm").checked,
      }),
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
      statusEl.textContent = "Error: " + errorMessage(data, response.status);
      return;
    }
    statusEl.textContent = "Done.";
    allFindings = data.findings;
    renderSummary(data.findings);
    showWarnings(data.warnings);
    filtersEl.hidden = false;
    applyFilters();
  } catch (err) {
    statusEl.textContent = "Request failed: " + err.message;
  } finally {
    button.disabled = false;
  }
});
