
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

interface Summary {
  total_rows: number;
  positive_delete: number;
  negative_delete: number;
}
export default function Home() {

  const [file, setFile] = useState<File | null>(null);
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState("");
  const [downloadUrl, setDownloadUrl] = useState<string | null>(null);
  const [downloadFilename, setDownloadFilename] = useState<string>("");
  const [summary, setSummary] = useState<Summary | null>(null);
  const [preview, setPreview] = useState<PreviewRow[]>([]);
  const [truncated, setTruncated] = useState(false);
  const [positiveOnly, setPositiveOnly] = useState(false);

  const API_URL =
    process.env.NEXT_PUBLIC_API_URL ||
    "http://127.0.0.1:8000";

  useEffect(() => {
    return () => {
      if (downloadUrl) {
        window.URL.revokeObjectURL(downloadUrl);
      }
    };
  }, [downloadUrl]);

  const clearPreviousResult = () => {
    if (downloadUrl) {
      window.URL.revokeObjectURL(downloadUrl);
    }
    setDownloadUrl(null);
    setDownloadFilename("");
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

      const bytes = Uint8Array.from(atob(data.file_base64), (ch) =>
        ch.charCodeAt(0)
      );
      const blob = new Blob([bytes], { type: data.mime_type });

      setSummary(data.summary);
      setPreview(data.preview);
      setTruncated(data.preview_truncated);
      setDownloadUrl(window.URL.createObjectURL(blob));
      setDownloadFilename(data.filename);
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

  const visibleRows = positiveOnly
    ? preview.filter((row) => row.classification === "POSITIVE")
    : preview;

  return (

    <main className="main-container">

      <div className="upload-card">

        <div className="header">

          <div className="logo">
            <span>EXCEL</span>
          </div>

          <h1>Duplication Track</h1>

          <p>
            Upload an Excel file. Only the engagement_name column is
            analyzed; positive Delete rows are highlighted.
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

          {loading
            ? "Processing Excel..."
            : "Detect &amp; Highlight"}

        </button>

        {message && (

          <div className="status-message">
            {message}
          </div>

        )}

        {summary && (

          <div className="results">

            <h3>Detection Summary</h3>

            <div className="result-item">
              <span>Total rows processed</span>
              <strong>{summary.total_rows}</strong>
            </div>

            <div className="result-item">
              <span>Positive Delete</span>
              <strong>{summary.positive_delete}</strong>
            </div>

            <div className="result-item">
              <span>Negative Delete</span>
              <strong>{summary.negative_delete}</strong>
            </div>

            <div className="summary-section">
              <div className="summary-label">
                Results Preview{truncated ? ` (first ${preview.length} rows)` : ""}
              </div>

              <label>
                <input
                  type="checkbox"
                  checked={positiveOnly}
                  onChange={(e) => setPositiveOnly(e.target.checked)}
                />{" "}
                Show positive rows only
              </label>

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
                      <td>{row.classification}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            {downloadUrl && (
              <a
                href={downloadUrl}
                download={downloadFilename}
                className="download-button"
              >
                Download Processed Excel (.xlsx)
              </a>
            )}

          </div>

        )}
        <div className="footer">

          Multilingual detection on the engagement_name column only.

        </div>

      </div>

    </main>

  );

}

