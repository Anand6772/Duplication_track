
"use client";

import { useEffect, useState } from "react";

interface PreviewRow {
  sheet: string;
  row: number;
  engagement_name: string;
  classification: "POSITIVE" | "NEGATIVE";
  keyword: string | null;
  matched_text: string | null;
}

interface DownloadFile {
  label: string;
  filename: string;
  url: string;
}

interface Summary {
  total_rows: number;
  delete: number;
  do_not_delete: number;
}
export default function Home() {

  const [file, setFile] = useState<File | null>(null);
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState("");
  const [downloads, setDownloads] = useState<DownloadFile[]>([]);
  const [summary, setSummary] = useState<Summary | null>(null);
  const [preview, setPreview] = useState<PreviewRow[]>([]);
  const [truncated, setTruncated] = useState(false);
  const [showDelete, setShowDelete] = useState(false);
  const [showKeep, setShowKeep] = useState(false);

  const API_URL =
    process.env.NEXT_PUBLIC_API_URL ||
    "http://127.0.0.1:8000";

  useEffect(() => {
    return () => {
      downloads.forEach((file) => window.URL.revokeObjectURL(file.url));
    };
  }, [downloads]);

  const clearPreviousResult = () => {
    setDownloads([]);
    setSummary(null);
    setPreview([]);
    setTruncated(false);
  };

  const handleFileChange = (
    event: React.ChangeEvent<HTMLInputElement>
  ) => {

    const selectedFile = event.target.files?.[0] || null;

    setFile(selectedFile);
    setMessage("");
    clearPreviousResult();

  };

  const handleProcess = async () => {

    if (!file) {
      setMessage("Please select an Excel file.");
      return;
    }

    setLoading(true);
    setMessage("");
    clearPreviousResult();

    try {

      const formData = new FormData();

      formData.append("file", file);

      const response = await fetch(
        `${API_URL}/api/excel/process`,
        {
          method: "POST",
          body: formData
        }
      );

      if (!response.ok) {

        const error = await response.json();

        throw new Error(
          error.detail || "Excel processing failed."
        );

      }

      const data = await response.json();

      const files: DownloadFile[] = data.files.map(
        (f: { label: string; filename: string; file_base64: string }) => {
          const bytes = Uint8Array.from(atob(f.file_base64), (ch) =>
            ch.charCodeAt(0)
          );
          const blob = new Blob([bytes], { type: data.mime_type });
          return {
            label: f.label,
            filename: f.filename,
            url: window.URL.createObjectURL(blob),
          };
        }
      );

      setSummary(data.summary);
      setPreview(data.preview);
      setTruncated(data.preview_truncated);
      setDownloads(files);

      setMessage("Excel processed and ready to download.");

    } catch (error) {

      setMessage(
        error instanceof Error
          ? error.message
          : "Something went wrong."
      );

    } finally {

      setLoading(false);

    }

  };

  // No box ticked (or both ticked) shows every row.
  const visibleRows = preview.filter((row) => {
    if (showDelete === showKeep) return true;
    return showDelete
      ? row.classification === "POSITIVE"
      : row.classification === "NEGATIVE";
  });

  return (

    <main className="layout">

      <section className="upload-card">

        <div className="header">

          <div className="logo">
            <span>EXCEL</span>
          </div>

          <h1>Duplication Track</h1>

          <p>
            Upload an Excel file. Only the engagement_name column is
            analyzed; Delete rows are highlighted.
          </p>

        </div>

        <div className="upload-area">

          <div className="upload-icon">
            <span>↑</span>
          </div>

          <h3>Upload your Excel file</h3>

          <p>
            Select an .xlsx file from your computer
          </p>

          <label className="file-button">

            Choose Excel File

            <input
              type="file"
              accept=".xlsx"
              onChange={handleFileChange}
              disabled={loading}
            />

          </label>

          {file && (

            <div className="selected-file">

              <span>📄</span>

              <span>{file.name}</span>

            </div>

          )}

        </div>

        <button
          className="process-button"
          onClick={handleProcess}
          disabled={!file || loading}
        >

          {loading ? "Processing Excel..." : "Detect & Highlight"}

        </button>

        {message && (

          <div className="status-message">
            {message}
          </div>

        )}

        <div className="footer">

          Multilingual detection on the engagement_name column only.

        </div>

      </section>

      <section className="results-panel">

        {!summary ? (

          <div className="results-empty">
            {loading
              ? "Processing your file..."
              : "Results will appear here after you upload and process a file."}
          </div>

        ) : (

          <>

            <h3>Detection Summary</h3>

            <div className="stat-row">
              <div className="stat">
                <span>Total rows</span>
                <strong>{summary.total_rows}</strong>
              </div>
              <div className="stat stat-delete">
                <span>Delete</span>
                <strong>{summary.delete}</strong>
              </div>
              <div className="stat">
                <span>Do Not Delete</span>
                <strong>{summary.do_not_delete}</strong>
              </div>
            </div>

            <div className="filter-row">
              <span className="summary-label">
                Results Preview
                {truncated ? ` (first ${preview.length} rows)` : ""}
              </span>

              <label>
                <input
                  type="checkbox"
                  checked={showDelete}
                  onChange={(e) => setShowDelete(e.target.checked)}
                />{" "}
                Delete
              </label>

              <label>
                <input
                  type="checkbox"
                  checked={showKeep}
                  onChange={(e) => setShowKeep(e.target.checked)}
                />{" "}
                Do Not Delete
              </label>
            </div>

            <div className="table-scroll">
              <table className="preview-table">
                <thead>
                  <tr>
                    <th>Row</th>
                    <th>engagement_name</th>
                    <th>Result</th>
                  </tr>
                </thead>
                <tbody>
                  {visibleRows.map((row) => (
                    <tr
                      key={`${row.sheet}-${row.row}`}
                      className={
                        row.classification === "POSITIVE" ? "row-positive" : ""
                      }
                    >
                      <td>{row.row}</td>
                      <td>{row.engagement_name}</td>
                      <td>
                        {row.classification === "POSITIVE"
                          ? "Delete"
                          : "Do Not Delete"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="download-row">
              {downloads.map((file) => (
                <a
                  key={file.filename}
                  href={file.url}
                  download={file.filename}
                  className="download-button"
                >
                  Download {file.label} Excel
                </a>
              ))}
            </div>

          </>

        )}

      </section>

    </main>

  );

}
