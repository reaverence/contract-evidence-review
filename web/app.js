const apiKeyInput = document.querySelector("#api-key");
const loadSourcesButton = document.querySelector("#load-sources");
const sourceSelect = document.querySelector("#source-id");
const reviewForm = document.querySelector("#review-form");
const reviewButton = document.querySelector("#review-button");
const requestMessage = document.querySelector("#request-message");
const results = document.querySelector("#results");
const documentFileInput = document.querySelector("#document-file");
const runEvaluationButton = document.querySelector("#run-evaluation");
const evaluationMessage = document.querySelector("#evaluation-message");

function apiHeaders() {
  const key = apiKeyInput.value.trim();
  return key ? { "X-API-Key": key } : {};
}

function showMessage(message, kind = "") {
  requestMessage.textContent = message;
  requestMessage.className = `message ${kind}`;
}

function showEvaluationMessage(message, kind = "") {
  evaluationMessage.textContent = message;
  evaluationMessage.className = `message ${kind}`;
}

async function requestJson(path, options = {}) {
  const response = await fetch(path, {
    ...options,
    headers: {
      ...apiHeaders(),
      ...(options.headers || {}),
    },
  });
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(payload.detail || `Request failed with status ${response.status}`);
  }
  return payload;
}

function addText(parent, tag, text, className = "") {
  const element = document.createElement(tag);
  element.textContent = text || "";
  if (className) element.className = className;
  parent.appendChild(element);
  return element;
}

function clear(element) {
  element.replaceChildren();
}

function updateReviewButton() {
  reviewButton.disabled = !documentFileInput.files.length && sourceSelect.disabled;
}

function buildCitationNumbers(passages) {
  return new Map(passages.map((passage, index) => [passage.passage_id, index + 1]));
}

function addCitationReferences(parent, label, passageIds, citationNumbers) {
  const line = addText(parent, "p", "", "citation-id");
  addText(line, "span", `${label}: `);
  passageIds.forEach((passageId, index) => {
    const citationNumber = citationNumbers.get(passageId);
    const chip = addText(
      line,
      "span",
      citationNumber ? `Citation [${citationNumber}]` : passageId,
      "citation-chip",
    );
    chip.title = `Passage ID: ${passageId}`;
    if (index < passageIds.length - 1) addText(line, "span", ", ");
  });
}

function renderSources(sources) {
  const contracts = sources.filter((source) => source.source_kind === "synthetic_contract");
  clear(sourceSelect);
  if (!contracts.length) {
    addText(sourceSelect, "option", "No synthetic contracts available");
    sourceSelect.disabled = true;
    updateReviewButton();
    return;
  }
  contracts.forEach((source) => {
    const option = document.createElement("option");
    option.value = source.source_id;
    option.textContent = `${source.title} · ${source.version_label}`;
    sourceSelect.appendChild(option);
  });
  sourceSelect.disabled = false;
  updateReviewButton();
  reviewButton.disabled = false;
  showMessage(`${contracts.length} synthetic document(s) loaded.`, "success");
}

function renderObligations(obligations) {
  const container = document.querySelector("#obligations");
  clear(container);
  if (!obligations.length) {
    addText(container, "p", "No obligations were extracted.", "empty-state");
    return;
  }
  obligations.forEach((obligation, index) => {
    const card = document.createElement("article");
    card.className = "evidence-card";
    addText(card, "h3", `Obligation ${index + 1}`);
    const action = obligation.action.trim();
    const object = obligation.object.trim();
    const actionEndsWithObject = action.toLowerCase().endsWith(object.toLowerCase());
    const statement = actionEndsWithObject
      ? `${obligation.subject} must ${action}.`
      : `${obligation.subject} must ${action} ${object}.`;
    addText(card, "p", statement, "large-text");
    if (obligation.condition) addText(card, "p", `Condition: ${obligation.condition}`, "muted");
    if (obligation.deadline) addText(card, "p", `Deadline: ${obligation.deadline}`, "muted");
    addText(card, "p", `Contract passage: ${obligation.source_passage_ids.join(", ")}`, "citation-id");
    container.appendChild(card);
  });
}

function renderFindings(findings, citationNumbers) {
  const container = document.querySelector("#findings");
  clear(container);
  findings.forEach((finding) => {
    const card = document.createElement("article");
    card.className = `finding-card finding-${finding.status}`;
    addText(card, "h3", finding.status.replaceAll("_", " ").toUpperCase());
    addText(card, "p", finding.reason);
    if (finding.authority_passage_ids.length) {
      addCitationReferences(card, "Authority citations", finding.authority_passage_ids, citationNumbers);
    } else {
      addText(card, "p", "No authority passage was cited.", "muted");
    }
    container.appendChild(card);
  });
}

function renderPassages(passages, findings, sources) {
  const container = document.querySelector("#passages");
  clear(container);
  if (!passages.length) {
    addText(container, "p", "No authority passage was accepted as evidence.", "empty-state");
    return;
  }
  const sourceById = new Map(sources.map((source) => [source.source_id, source]));
  passages.forEach((passage, index) => {
    const card = document.createElement("article");
    card.className = "passage-card";
    addText(card, "h3", `Citation [${index + 1}] · ${passage.heading}`);
    const source = sourceById.get(passage.source_id);
    addText(
      card,
      "p",
      source ? `${source.title} · ${source.version_label}` : passage.source_id,
      "large-text",
    );
    addText(card, "p", `Locator: ${passage.locator} · Source ID: ${passage.source_id}`, "citation-id");
    const usedBy = findings
      .map((finding, findingIndex) =>
        finding.authority_passage_ids.includes(passage.passage_id) ? findingIndex + 1 : null,
      )
      .filter((findingIndex) => findingIndex !== null);
    if (usedBy.length) addText(card, "p", `Used for obligation(s): ${usedBy.join(", ")}`, "muted");
    const preview = passage.text.length > 360 ? `${passage.text.slice(0, 360)}…` : passage.text;
    addText(card, "p", preview, "passage-text");
    if (passage.text.length > 360) {
      const details = document.createElement("details");
      addText(details, "summary", "Show full passage text");
      addText(details, "p", passage.text, "passage-text");
      card.appendChild(details);
    }
    addText(card, "p", `Passage ID: ${passage.passage_id}`, "muted");
    container.appendChild(card);
  });
}

function renderSourceProvenance(sources) {
  const container = document.querySelector("#source-provenance");
  clear(container);
  if (!sources.length) {
    addText(container, "p", "No source provenance is available because no authority passage was accepted.", "empty-state");
    return;
  }
  sources.forEach((source) => {
    const card = document.createElement("article");
    card.className = "source-card";
    addText(card, "h3", source.title);
    addText(card, "p", `${source.authority} Â· ${source.source_kind}`, "large-text");
    addText(card, "p", `Jurisdiction: ${source.jurisdiction}`, "muted");
    addText(
      card,
      "p",
      `Version: ${source.version_label} Â· Effective: ${source.effective_from} to ${source.effective_to || "present"}`,
      "muted",
    );
    addText(card, "p", `Retrieved: ${source.retrieved_at}`, "muted");
    if (source.source_url) addText(card, "p", `Official URL: ${source.source_url}`, "muted");
    addText(card, "p", `Content hash: ${source.content_hash}`, "citation-id");
    if (source.snapshot_sha256) addText(card, "p", `Snapshot hash: ${source.snapshot_sha256}`, "citation-id");
    addText(card, "p", `Usage note: ${source.usage_note}`, "muted");
    container.appendChild(card);
  });
}

function renderRetrievalAudit(candidates, citationNumbers) {
  const container = document.querySelector("#retrieval-audit");
  clear(container);
  if (!candidates.length) {
    addText(container, "p", "No authority candidates were returned by retrieval.", "empty-state");
    return;
  }
  candidates.forEach((candidate) => {
    const accepted = candidate.accepted_as_evidence;
    const card = document.createElement("article");
    card.className = `audit-card ${accepted ? "audit-accepted" : "audit-rejected"}`;
    const citationNumber = citationNumbers.get(candidate.passage_id);
    addText(
      card,
      "h3",
      accepted ? `Citation [${citationNumber}] · USED AS EVIDENCE` : "RETRIEVED ONLY",
    );
    addText(card, "p", candidate.heading, "large-text");
    addText(card, "p", `${candidate.source_id} Â· ${candidate.locator}`, "citation-id");
    addText(card, "p", `Passage ID: ${candidate.passage_id}`, "muted");
    addText(card, "p", candidate.reason, "muted");
    container.appendChild(card);
  });
}

function renderEvaluation(report) {
  const summary = document.querySelector("#evaluation-summary");
  const categories = document.querySelector("#evaluation-categories");
  const cases = document.querySelector("#evaluation-results");
  clear(summary);
  clear(categories);
  clear(cases);

  const summaryCard = document.createElement("article");
  summaryCard.className = `evaluation-card ${report.all_passed ? "evaluation-passed" : "evaluation-failed"}`;
  addText(summaryCard, "h3", `${report.passed}/${report.cases} cases passed`);
  addText(summaryCard, "p", `Pass rate: ${(report.pass_rate * 100).toFixed(0)}% across ${report.cases} cases`, "large-text");
  addText(summaryCard, "p", report.disclaimer, "muted");
  summary.appendChild(summaryCard);

  report.categories.forEach((category) => {
    const card = document.createElement("article");
    card.className = "evaluation-category";
    addText(card, "h3", category.category.replaceAll("_", " "));
    addText(card, "p", `${category.passed}/${category.cases} passed Â· ${category.failed} failed`, "muted");
    categories.appendChild(card);
  });

  report.results.forEach((result) => {
    const card = document.createElement("article");
    card.className = `evaluation-case ${result.passed ? "evaluation-passed" : "evaluation-failed"}`;
    addText(card, "h3", `${result.passed ? "PASS" : "FAIL"} Â· ${result.id}`);
    addText(card, "p", `${result.category.replaceAll("_", " ")} Â· ${result.operation}`, "muted");
    if (result.operation === "review") {
      addText(card, "p", `Expected status: ${result.expected_status || "error"} Â· Actual: ${result.actual_status || result.error_type || "none"}`);
      addText(card, "p", `Expected citations: ${result.expected_authority_passage_ids.join(", ") || "none"} Â· Actual: ${result.actual_authority_passage_ids.join(", ") || "none"}`, "citation-id");
      addText(card, "p", `Candidates: ${result.retrieval_candidate_count} Â· Accepted evidence: ${result.accepted_evidence_count} Â· Sources: ${result.authority_source_count}`, "muted");
    } else {
      addText(card, "p", `Expected passages: ${result.expected_passage_ids.join(", ") || "none"} Â· Actual: ${result.actual_passage_ids.join(", ") || "none"}`, "citation-id");
    }
    if (result.expected_error) addText(card, "p", `Expected refusal; observed: ${result.error_type || "no error"}`, "muted");
    cases.appendChild(card);
  });
}

function renderReview(payload) {
  const citationNumbers = buildCitationNumbers(payload.authority_passages || []);
  const status = payload.findings.length && payload.findings.every(
    (finding) => finding.status === "supported",
  )
    ? "supported"
    : payload.findings.length
      ? "incomplete"
      : "human_review_required";
  const statusBadge = document.querySelector("#result-status");
  statusBadge.textContent = status.replaceAll("_", " ").toUpperCase();
  statusBadge.className = `status-badge status-${status}`;
  document.querySelector("#result-request").textContent = payload.request.requirement_text;
  document.querySelector("#explanation").textContent = payload.explanation;
  document.querySelector("#raw-response").textContent = JSON.stringify(payload, null, 2);
  renderObligations(payload.obligations);
  renderFindings(payload.findings, citationNumbers);
  renderPassages(payload.authority_passages, payload.findings, payload.authority_sources || []);
  renderSourceProvenance(payload.authority_sources || []);
  renderRetrievalAudit(payload.retrieval_candidates || [], citationNumbers);
  results.hidden = false;
  results.scrollIntoView({ behavior: "smooth", block: "start" });
}

loadSourcesButton.addEventListener("click", async () => {
  if (!apiKeyInput.value.trim()) {
    showMessage("Enter the local API key first.", "error");
    return;
  }
  loadSourcesButton.disabled = true;
  showMessage("Loading allow-listed documents...", "loading");
  try {
    renderSources(await requestJson("/sources"));
  } catch (error) {
    showMessage(error.message, "error");
  } finally {
    loadSourcesButton.disabled = false;
  }
});

reviewForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  reviewButton.disabled = true;
  showMessage("Retrieving evidence and running the local review...", "loading");
  try {
    const selectedFile = documentFileInput.files[0];
    let path = "/review";
    let body;
    if (selectedFile) {
      if (selectedFile.size > 100_000) {
        throw new Error("The selected file is larger than the 100 KB limit.");
      }
      path = "/review-upload";
      body = JSON.stringify({
        document_name: selectedFile.name,
        document_text: await selectedFile.text(),
        requirement_text: document.querySelector("#requirement").value.trim(),
        jurisdiction: "SG",
        as_of: document.querySelector("#as-of").value,
      });
    } else {
      body = JSON.stringify({
        document_id: sourceSelect.value,
        requirement_text: document.querySelector("#requirement").value.trim(),
        jurisdiction: "SG",
        as_of: document.querySelector("#as-of").value,
      });
    }
    const payload = await requestJson(path, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body,
    });
    renderReview(payload);
    const documentLabel = payload.request.document_name || payload.request.document_id;
    showMessage(`Review complete for ${documentLabel}. Inspect the evidence before making a decision.`, "success");
  } catch (error) {
    showMessage(error.message, "error");
  } finally {
    reviewButton.disabled = false;
  }
});

documentFileInput.addEventListener("change", () => {
  updateReviewButton();
  if (documentFileInput.files.length) {
    showMessage(`Using ${documentFileInput.files[0].name} for the next review.`, "success");
  }
});

runEvaluationButton.addEventListener("click", async () => {
  if (!apiKeyInput.value.trim()) {
    showEvaluationMessage("Enter the local API key first.", "error");
    return;
  }
  runEvaluationButton.disabled = true;
  showEvaluationMessage("Running deterministic evaluation cases...", "loading");
  try {
    renderEvaluation(await requestJson("/evaluation"));
    showEvaluationMessage("Evaluation complete.", "success");
  } catch (error) {
    showEvaluationMessage(error.message, "error");
  } finally {
    runEvaluationButton.disabled = false;
  }
});
