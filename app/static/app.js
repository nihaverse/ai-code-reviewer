const form = document.getElementById("review-form");
const statusEl = document.getElementById("status");
const summaryEl = document.getElementById("summary");
const resultsEl = document.getElementById("results");
const button = document.getElementById("submit-btn");

// Build an element and set text safely (textContent never parses HTML).
function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined && text !== null) node.textContent = text;
  return node;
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
  }
  return card;
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  button.disabled = true;
  summaryEl.replaceChildren();
  resultsEl.replaceChildren();
  statusEl.textContent = "Analysing… this can take a minute for large repos.";

  try {
    const response = await fetch("/review", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        repo_url: document.getElementById("repo-url").value,
        use_llm: document.getElementById("use-llm").checked,
      }),
    });
    const data = await response.json();
    if (!response.ok) {
      statusEl.textContent = "Error: " + (data.detail ? JSON.stringify(data.detail) : response.status);
      return;
    }
    statusEl.textContent = "Done.";
    renderSummary(data);
    resultsEl.replaceChildren(...data.map(renderFinding));
  } catch (err) {
    statusEl.textContent = "Request failed: " + err.message;
  } finally {
    button.disabled = false;
  }
});
