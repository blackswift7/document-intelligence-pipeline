"use strict";

const element = id => document.getElementById(id);
const labels = {
  document_name: "Document name",
  parties: "Parties",
  agreement_date: "Agreement date",
  governing_law: "Governing law",
  renewal_notice_period: "Renewal notice period",
};
const reasons = {
  absent_key: "No candidate field was supplied.",
  explicit_null: "The candidate was null.",
  no_supported_page_witness: "The supplied pages did not satisfy the evidence rule for this value.",
  int_type: "The duration must use an integer.",
  greater_than: "The duration must be positive.",
  literal_error: "The value does not use a supported unit.",
  string_type: "The field must be text.",
  list_type: "Parties must be a list of names.",
  too_short: "Supply at least two party names.",
  value_error: "The value failed the field validation rule.",
};
let displayed;
let busy = false;

function notice(message, error = false) {
  const status = element("status");
  status.textContent = message;
  status.className = error ? "alert alert-danger mb-0 py-2" : "mb-0 text-body-secondary";
}

function setBusy(next) {
  busy = next;
  element("submit").disabled = next;
  element("submit").textContent = next ? "Working…" : "Review PDF";
  element("example").disabled = next;
  element("review-form").setAttribute("aria-busy", String(next));
}

function node(tag, name, text) {
  const result = document.createElement(tag);
  if (name) result.className = name;
  if (text !== undefined) result.textContent = text;
  return result;
}

function renderSource(number, quote = "", jump = false) {
  const page = displayed.pages.find(item => item.page === number);
  if (!page) return;
  for (const button of element("pages").children) {
    if (Number(button.dataset.page) === number) button.setAttribute("aria-current", "page");
    else button.removeAttribute("aria-current");
  }
  const caption = element("source-caption");
  caption.textContent = "Page " + number + (quote ? ", evidence highlighted" : ", extracted text");
  const body = element("text");
  const text = quote ? page.text.trim().replace(/\s+/gu, " ") : page.text;
  const index = quote ? text.indexOf(quote) : -1;
  body.replaceChildren();
  if (index >= 0) {
    body.append(text.slice(0, index), node("mark", "", quote), text.slice(index + quote.length));
  } else {
    body.textContent = text || "No text on this page.";
  }
  body.scrollTop = 0;
  if (jump) {
    element("source").scrollIntoView({block: "nearest"});
    body.focus({preventScroll: true});
    const highlight = body.querySelector("mark");
    if (highlight) highlight.scrollIntoView({block: "nearest"});
  }
}

// The sign repeats what the colour says, for people who cannot tell the colours apart.
function statusBadge(status) {
  const [style, sign] = {verified: ["verified", "✓"], invalid: ["invalid", "✕"]}[status] || ["review", "!"];
  const badge = node("span", "badge fw-semibold status-" + style);
  const mark = node("span", "me-1", sign);
  mark.setAttribute("aria-hidden", "true");
  badge.append(mark, status[0].toUpperCase() + status.slice(1));
  return badge;
}

function displayValue(value) {
  if (Array.isArray(value)) return value.join("; ");
  if (value !== null && typeof value === "object" && Object.hasOwn(value, "unit")) return String(value.value) + " " + value.unit;
  return typeof value === "string" ? value : JSON.stringify(value);
}

function render(data) {
  displayed = data;
  const audit = data.audit;
  element("report").hidden = false;
  element("contract-title").textContent = data.name;
  element("origin").textContent = data.origin + ", " + data.pages.length + (data.pages.length === 1 ? " page" : " pages");
  const verified = Object.values(audit.fields).filter(field => field.status === "verified").length;
  element("count").textContent = verified + " of " + Object.keys(labels).length + " fields verified";
  element("json").textContent = JSON.stringify(audit.accepted, null, 2);
  const fields = element("fields");
  fields.replaceChildren();
  for (const [key, label] of Object.entries(labels)) {
    const item = audit.fields[key];
    const article = node("article", "p-3 border-bottom");
    const header = node("div", "d-flex align-items-center justify-content-between gap-2 mb-1");
    header.append(node("h4", "h6 mb-0", label), statusBadge(item.status));
    article.append(header);
    if (item.status === "verified") {
      article.append(node("p", "mb-0 text-break-anywhere", displayValue(item.value)));
    } else {
      const summary = item.candidate === null ? "No value accepted" : "Withheld candidate: " + (item.status === "invalid" ? JSON.stringify(item.candidate) : displayValue(item.candidate));
      article.append(node("p", "mb-0 text-break-anywhere", summary));
      if (item.reason) article.append(node("p", "small text-body-secondary mb-0", reasons[item.reason] || "The field needs review (" + item.reason + ")."));
    }
    if (item.evidence) {
      const {page, quote} = item.evidence;
      const block = node("blockquote", "evidence small text-body-secondary text-break-anywhere ps-3 mt-2 mb-0");
      const button = node("button", "btn btn-sm btn-quiet me-2", "Page " + page);
      button.type = "button";
      button.setAttribute("aria-label", "Show evidence for " + label.toLowerCase() + " on page " + page);
      button.addEventListener("click", () => renderSource(page, quote, true));
      block.append(button, " “" + quote + "”");
      article.append(block);
    }
    fields.append(article);
  }
  const pages = element("pages");
  pages.replaceChildren();
  for (const page of data.pages) {
    const button = node("button", "btn btn-sm btn-quiet", String(page.page));
    button.dataset.page = String(page.page);
    button.type = "button";
    button.setAttribute("aria-label", "Read page " + page.page);
    button.addEventListener("click", () => renderSource(page.page));
    pages.append(button);
  }
  if (data.pages.length) renderSource(data.pages[0].page);
  const ignored = audit.unexpected_fields.length ? " Ignored unknown keys: " + audit.unexpected_fields.join(", ") + "." : "";
  notice("Review ready." + ignored);
}

async function getReview(url, options) {
  const response = await fetch(url, options);
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || "Review could not be completed.");
  render(data);
}

async function loadExample() {
  if (busy) return;
  setBusy(true);
  notice("Loading example…");
  try { await getReview("/api/example"); }
  catch (error) { notice(error.message, true); }
  finally { setBusy(false); }
}

function encodeFile(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.addEventListener("load", () => resolve(reader.result.split(",", 2)[1]));
    reader.addEventListener("error", () => reject(new Error("The selected file could not be read.")));
    reader.readAsDataURL(file);
  });
}

element("review-form").addEventListener("submit", async event => {
  event.preventDefault();
  if (busy) return;
  const file = element("pdf").files[0];
  if (!file || file.size > 8 * 1024 * 1024) {
    notice("Select a PDF of at most 8 MiB.", true);
    return;
  }
  const draft = element("prediction").value.trim();
  let prediction = null;
  if (draft) {
    try {
      prediction = JSON.parse(draft);
      if (!prediction || typeof prediction !== "object" || Array.isArray(prediction)) throw new Error();
    } catch (error) {
      notice("Candidate JSON must be a valid JSON object.", true);
      return;
    }
  }
  setBusy(true);
  notice("Reviewing PDF. OCR and local inference can take a minute or longer.");
  try {
    const payload = {name: file.name, pdf: await encodeFile(file), method: element("method").value, prediction};
    await getReview("/api/audit", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(payload)});
  } catch (error) {
    notice(error.message, true);
  } finally {
    setBusy(false);
  }
});

element("copy").addEventListener("click", async () => {
  try {
    await navigator.clipboard.writeText(element("json").textContent);
    notice("Accepted JSON copied.");
  } catch (error) {
    const range = document.createRange();
    range.selectNodeContents(element("json"));
    const selection = window.getSelection();
    selection.removeAllRanges();
    selection.addRange(range);
    notice("JSON selected. Use your keyboard to copy it.");
  }
});
element("example").addEventListener("click", loadExample);
loadExample();
