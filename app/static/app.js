const form = document.getElementById("review-form");
const statusEl = document.getElementById("status");
const outputEl = document.getElementById("output");
const button = document.getElementById("submit-btn");

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  button.disabled = true;
  outputEl.textContent = "";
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
    statusEl.textContent = `Done: ${data.length} findings.`;
    outputEl.textContent = JSON.stringify(data, null, 2);
  } catch (err) {
    statusEl.textContent = "Request failed: " + err.message;
  } finally {
    button.disabled = false;
  }
});
