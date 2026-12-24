const $ = (id) => document.getElementById(id);

const fileInput = $("file-input");
const processButton = $("process-button");
const message = $("status-message");

let preview = [];
let downloadUrl = null;

function setMessage(text) {
  message.textContent = text;
  message.hidden = !text;
}

function clearResult() {
  if (downloadUrl) URL.revokeObjectURL(downloadUrl);
  downloadUrl = null;
  preview = [];
  $("results").hidden = true;
  $("results-empty").hidden = false;
}

function setLoading(loading) {
  fileInput.disabled = loading;
  processButton.disabled = loading || !fileInput.files[0];
  processButton.textContent = loading ? "Processing Excel..." : "Detect & Highlight";
  $("results-empty").textContent = loading
    ? "Processing your file..."
    : "Results will appear here after you upload and process a file.";
}

// No box ticked (or both ticked) shows every row.
function renderRows() {
  const showDelete = $("show-delete").checked;
  const showKeep = $("show-keep").checked;
  const body = $("preview-body");
  body.replaceChildren();

  for (const row of preview) {
    const isDelete = row.classification === "Delete";
    if (showDelete !== showKeep && isDelete !== showDelete) continue;

    const tr = document.createElement("tr");
    if (isDelete) tr.className = "delete-row";
    for (const value of [row.row, row.engagement_name, row.classification]) {
      const td = document.createElement("td");
      td.textContent = value;
      tr.appendChild(td);
    }
    body.appendChild(tr);
  }
}

function showResult(data) {
  preview = data.preview;

  $("total-rows").textContent = data.summary.total_rows;
  $("delete-count").textContent = data.summary.delete;
  $("keep-count").textContent = data.summary.do_not_delete;
  $("preview-label").textContent =
    "Results Preview" + (data.preview_truncated ? ` (first ${preview.length} rows)` : "");

  const bytes = Uint8Array.from(atob(data.file.file_base64), (ch) => ch.charCodeAt(0));
  downloadUrl = URL.createObjectURL(new Blob([bytes]));
  $("download-link").href = downloadUrl;
  $("download-link").download = data.file.filename;

  renderRows();
  $("results-empty").hidden = true;
  $("results").hidden = false;
}

fileInput.addEventListener("change", () => {
  const file = fileInput.files[0];
  $("file-name").textContent = file ? file.name : "";
  $("selected-file").hidden = !file;
  processButton.disabled = !file;
  setMessage("");
  clearResult();
});

processButton.addEventListener("click", async () => {
  const file = fileInput.files[0];
  if (!file) {
    setMessage("Please select an Excel file.");
    return;
  }

  setMessage("");
  clearResult();
  setLoading(true);

  try {
    const formData = new FormData();
    formData.append("file", file);

    const response = await fetch("/api/excel/process", { method: "POST", body: formData });
    if (!response.ok) {
      const error = await response.json().catch(() => ({}));
      throw new Error(error.detail || "Excel processing failed.");
    }

    showResult(await response.json());
    setMessage("Excel processed and ready to download.");
  } catch (error) {
    setMessage(error instanceof Error ? error.message : "Something went wrong.");
  } finally {
    setLoading(false);
  }
});

$("show-delete").addEventListener("change", renderRows);
$("show-keep").addEventListener("change", renderRows);
