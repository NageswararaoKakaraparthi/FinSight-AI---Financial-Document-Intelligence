import React, { useRef, useState } from "react";
import {
  UploadCloud,
  FileText,
  Trash2,
  Search,
  CheckCircle2,
  AlertCircle,
  Loader2,
  FileSpreadsheet,
} from "lucide-react";
import { api } from "../services/api";
import { formatBytes, formatDateTime } from "../utils/format";

const DOC_TYPES = [
  "Auto-Detect",
  "Annual Report",
  "Balance Sheet",
  "Income Statement",
  "Cash Flow Statement",
  "Financial Research Report",
];

export default function DocumentLibraryPage({ documents, onRefresh }) {
  const fileInputRef = useRef(null);
  const [selectedType, setSelectedType] = useState("Auto-Detect");
  const [isDragging, setIsDragging] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [deletingId, setDeletingId] = useState(null);
  const [searchQuery, setSearchQuery] = useState("");
  const [feedback, setFeedback] = useState(null);

  const handleFiles = async (fileList) => {
    if (!fileList || fileList.length === 0) return;
    setFeedback(null);
    setUploading(true);

    const results = [];
    const errors = [];

    for (const file of Array.from(fileList)) {
      if (!file.name.toLowerCase().endsWith(".pdf")) {
        errors.push(`${file.name}: Only PDF files are supported.`);
        continue;
      }
      try {
        const res = await api.uploadDocument(file, selectedType);
        results.push(res.message);
      } catch (err) {
        errors.push(`${file.name}: ${err.message}`);
      }
    }

    setUploading(false);
    if (fileInputRef.current) fileInputRef.current.value = "";
    await onRefresh();

    if (errors.length > 0) {
      setFeedback({ type: "error", message: errors.join(" | ") });
    } else if (results.length > 0) {
      setFeedback({ type: "success", message: results.join(" ") });
    }
  };

  const handleDelete = async (doc) => {
    setDeletingId(doc.document_id);
    setFeedback(null);
    try {
      const res = await api.deleteDocument(doc.document_id);
      setFeedback({ type: "success", message: res.message });
      await onRefresh();
    } catch (err) {
      setFeedback({ type: "error", message: err.message });
    } finally {
      setDeletingId(null);
    }
  };

  const filteredDocs = (documents || []).filter((doc) => {
    const q = searchQuery.trim().toLowerCase();
    if (!q) return true;
    return (
      doc.filename.toLowerCase().includes(q) ||
      doc.document_type.toLowerCase().includes(q) ||
      doc.status.toLowerCase().includes(q)
    );
  });

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
        <div>
          <h2 className="text-xl font-bold text-navy-900">Document Library</h2>
          <p className="text-sm text-slate-500">
            Upload financial PDFs to automatically extract text, chunk pages, compute embeddings,
            and persist vectors in ChromaDB.
          </p>
        </div>
        <div className="flex items-center gap-2 text-xs text-slate-500">
          <span className="rounded-lg border border-slate-200 bg-white px-3 py-1.5 font-medium text-navy-900">
            {documents.length} Total Document{documents.length === 1 ? "" : "s"}
          </span>
        </div>
      </div>

      {/* Feedback Banner */}
      {feedback && (
        <div
          className={`flex items-start gap-2.5 rounded-xl border px-4 py-3 text-sm ${
            feedback.type === "error"
              ? "border-rose-200 bg-rose-50 text-rose-800"
              : "border-emerald-200 bg-emerald-50 text-emerald-800"
          }`}
        >
          {feedback.type === "error" ? (
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
          ) : (
            <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" />
          )}
          <span>{feedback.message}</span>
        </div>
      )}

      {/* Upload Dropzone Card */}
      <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="mb-4 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h3 className="text-sm font-semibold text-navy-900">Upload Financial PDF</h3>
            <p className="text-xs text-slate-500">
              Supports annual reports, balance sheets, income statements, cash flow statements, and
              research reports (up to 50 MB).
            </p>
          </div>
          <div className="flex items-center gap-2">
            <label htmlFor="doc-type-select" className="text-xs font-medium text-slate-600">
              Document Type:
            </label>
            <select
              id="doc-type-select"
              value={selectedType}
              onChange={(e) => setSelectedType(e.target.value)}
              className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs font-medium text-navy-900 focus:border-brand-500 focus:outline-none"
            >
              {DOC_TYPES.map((t) => (
                <option key={t} value={t}>
                  {t}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div
          onDragOver={(e) => {
            e.preventDefault();
            setIsDragging(true);
          }}
          onDragLeave={() => setIsDragging(false)}
          onDrop={(e) => {
            e.preventDefault();
            setIsDragging(false);
            handleFiles(e.dataTransfer.files);
          }}
          onClick={() => !uploading && fileInputRef.current?.click()}
          className={`flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed px-6 py-10 text-center transition ${
            isDragging
              ? "border-brand-500 bg-brand-50/60"
              : "border-slate-300 bg-slate-50/70 hover:border-brand-400 hover:bg-slate-50"
          } ${uploading ? "pointer-events-none opacity-75" : ""}`}
        >
          <input
            ref={fileInputRef}
            type="file"
            accept=".pdf,application/pdf"
            multiple
            className="hidden"
            onChange={(e) => handleFiles(e.target.files)}
          />
          {uploading ? (
            <>
              <Loader2 className="mb-3 h-9 w-9 animate-spin text-brand-600" />
              <p className="text-sm font-semibold text-navy-900">
                Extracting, chunking, and indexing PDF into ChromaDB...
              </p>
              <p className="mt-1 text-xs text-slate-500">
                This runs PyPDF extraction, LangChain chunking, and vector embedding generation.
              </p>
            </>
          ) : (
            <>
              <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-2xl bg-brand-50 text-brand-600">
                <UploadCloud className="h-6 w-6" />
              </div>
              <p className="text-sm font-semibold text-navy-900">
                Drag and drop PDF files here, or{" "}
                <span className="text-brand-600 underline">browse files</span>
              </p>
              <p className="mt-1 text-xs text-slate-500">
                Duplicate documents are automatically detected via SHA-256 checksum
              </p>
            </>
          )}
        </div>
      </div>

      {/* Document Table */}
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="mb-4 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <h3 className="text-sm font-semibold text-navy-900">Indexed Documents</h3>
          <div className="relative w-full sm:w-72">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search filename, type, or status..."
              className="w-full rounded-xl border border-slate-200 bg-slate-50 py-2 pl-9 pr-3 text-xs text-navy-900 placeholder-slate-400 focus:border-brand-500 focus:bg-white focus:outline-none"
            />
          </div>
        </div>

        {filteredDocs.length === 0 ? (
          <div className="flex flex-col items-center justify-center rounded-xl border border-dashed border-slate-200 py-12 text-center">
            <FileSpreadsheet className="mb-2.5 h-8 w-8 text-slate-300" />
            <p className="text-sm font-medium text-slate-700">
              {documents.length === 0
                ? "Your Document Library is empty"
                : "No documents match your filter"}
            </p>
            <p className="mt-1 text-xs text-slate-500">
              {documents.length === 0
                ? "Upload a financial PDF above or try the sample PDFs in sample_documents/."
                : "Try clearing the search query."}
            </p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead>
                <tr className="border-b border-slate-200 text-xs font-semibold uppercase tracking-wider text-slate-500">
                  <th className="pb-3 pr-4">Document</th>
                  <th className="pb-3 pr-4">Type</th>
                  <th className="pb-3 pr-4">Size</th>
                  <th className="pb-3 pr-4">Pages</th>
                  <th className="pb-3 pr-4">Chunks</th>
                  <th className="pb-3 pr-4">Metrics</th>
                  <th className="pb-3 pr-4">Status</th>
                  <th className="pb-3 pr-4">Uploaded</th>
                  <th className="pb-3 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {filteredDocs.map((doc) => (
                  <tr key={doc.document_id} className="hover:bg-slate-50/70">
                    <td className="py-3.5 pr-4">
                      <div className="flex items-center gap-2.5">
                        <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-navy-900/5 text-navy-900">
                          <FileText className="h-4 w-4" />
                        </div>
                        <div>
                          <p className="font-medium text-navy-900">{doc.filename}</p>
                          <p className="text-[11px] text-slate-400">ID: {doc.document_id}</p>
                        </div>
                      </div>
                    </td>
                    <td className="py-3.5 pr-4">
                      <span className="rounded-md bg-slate-100 px-2 py-0.5 text-xs font-medium text-slate-700">
                        {doc.document_type}
                      </span>
                    </td>
                    <td className="py-3.5 pr-4 text-xs text-slate-600 tabular-nums">
                      {formatBytes(doc.file_size_bytes)}
                    </td>
                    <td className="py-3.5 pr-4 text-xs text-slate-600 tabular-nums">
                      {doc.page_count}
                    </td>
                    <td className="py-3.5 pr-4 text-xs text-slate-600 tabular-nums">
                      {doc.chunk_count}
                    </td>
                    <td className="py-3.5 pr-4 text-xs text-slate-600 tabular-nums">
                      {doc.extracted_metrics_count}
                    </td>
                    <td className="py-3.5 pr-4">
                      <span
                        className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-medium ${
                          doc.status === "indexed"
                            ? "bg-emerald-50 text-emerald-700"
                            : doc.status === "failed"
                            ? "bg-rose-50 text-rose-700"
                            : "bg-amber-50 text-amber-700"
                        }`}
                        title={doc.error_message || ""}
                      >
                        {doc.status}
                      </span>
                    </td>
                    <td className="py-3.5 pr-4 text-xs text-slate-500">
                      {formatDateTime(doc.uploaded_at)}
                    </td>
                    <td className="py-3.5 text-right">
                      <button
                        type="button"
                        disabled={deletingId === doc.document_id}
                        onClick={() => handleDelete(doc)}
                        className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1.5 text-xs font-medium text-rose-600 transition hover:border-rose-200 hover:bg-rose-50 disabled:opacity-50"
                      >
                        {deletingId === doc.document_id ? (
                          <Loader2 className="h-3.5 w-3.5 animate-spin" />
                        ) : (
                          <Trash2 className="h-3.5 w-3.5" />
                        )}
                        Delete
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
