import React from "react";
import {
  FileText,
  Layers,
  MessageSquare,
  CheckCircle2,
  UploadCloud,
  ArrowRight,
  AlertTriangle,
  Clock,
} from "lucide-react";
import FinancialCharts from "../components/FinancialCharts";
import { formatBytes, formatDateTime } from "../utils/format";

export default function DashboardPage({ analytics, documents, health, onNavigate }) {
  const status = analytics?.processing_status || { indexed: 0, processing: 0, failed: 0 };

  const cards = [
    {
      label: "Uploaded Documents",
      value: analytics?.total_documents ?? 0,
      sub: `${status.indexed} indexed in knowledge base`,
      icon: FileText,
      accent: "bg-brand-50 text-brand-600",
    },
    {
      label: "Indexed Vector Chunks",
      value: analytics?.total_chunks ?? 0,
      sub: `Stored in ChromaDB (${health?.active_embedding_provider || "auto"})`,
      icon: Layers,
      accent: "bg-navy-900/5 text-navy-900",
    },
    {
      label: "Questions Asked",
      value: analytics?.total_questions_asked ?? 0,
      sub: "Context-grounded RAG queries",
      icon: MessageSquare,
      accent: "bg-sky-50 text-sky-600",
    },
    {
      label: "Processing Health",
      value: status.failed === 0 ? "100%" : `${status.indexed}/${analytics?.total_documents || 0}`,
      sub:
        status.failed > 0
          ? `${status.failed} failed • ${status.processing} active`
          : `${status.indexed} ready • ${status.processing} processing`,
      icon: status.failed > 0 ? AlertTriangle : CheckCircle2,
      accent: status.failed > 0 ? "bg-amber-50 text-amber-600" : "bg-emerald-50 text-emerald-600",
    },
  ];

  const recentDocs = (documents || []).slice(0, 5);

  return (
    <div className="space-y-6">
      {/* Hero Banner */}
      <div className="flex flex-col justify-between gap-4 rounded-2xl bg-gradient-to-r from-navy-950 via-navy-900 to-navy-800 p-6 text-white shadow-lg sm:flex-row sm:items-center">
        <div>
          <span className="inline-flex items-center gap-1.5 rounded-full bg-brand-500/20 px-3 py-1 text-xs font-medium text-brand-100">
            Retrieval-Augmented Generation Platform
          </span>
          <h2 className="mt-2.5 text-2xl font-bold tracking-tight">
            Financial Document Intelligence
          </h2>
          <p className="mt-1 max-w-2xl text-sm text-slate-300">
            Upload annual reports, balance sheets, income statements, and cash flow PDFs to index
            semantic embeddings in ChromaDB and ask cited questions powered by Gemini.
          </p>
        </div>
        <div className="flex shrink-0 flex-wrap gap-2.5">
          <button
            type="button"
            onClick={() => onNavigate("documents")}
            className="inline-flex items-center gap-2 rounded-xl bg-white/10 px-4 py-2.5 text-sm font-medium text-white backdrop-blur transition hover:bg-white/20"
          >
            <UploadCloud className="h-4 w-4" />
            Upload PDF
          </button>
          <button
            type="button"
            onClick={() => onNavigate("assistant")}
            className="inline-flex items-center gap-2 rounded-xl bg-brand-600 px-4 py-2.5 text-sm font-medium text-white shadow-md shadow-brand-600/30 transition hover:bg-brand-500"
          >
            Ask AI Assistant
            <ArrowRight className="h-4 w-4" />
          </button>
        </div>
      </div>

      {/* Gemini API Key Notice when unconfigured */}
      {health && !health.gemini_configured && (
        <div className="flex flex-col justify-between gap-3 rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-900 sm:flex-row sm:items-center">
          <div className="flex items-start gap-2.5">
            <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-600" />
            <div>
              <span className="font-semibold">Gemini API Key Not Detected:</span>{" "}
              Vector indexing & semantic search are active using local embeddings, but Gemini LLM
              answer synthesis requires setting <code className="rounded bg-amber-100 px-1 py-0.5 text-xs">GEMINI_API_KEY</code> in{" "}
              <code className="rounded bg-amber-100 px-1 py-0.5 text-xs">backend/.env</code>.
            </div>
          </div>
          <button
            type="button"
            onClick={() => onNavigate("settings")}
            className="shrink-0 rounded-lg border border-amber-300 bg-white px-3 py-1.5 text-xs font-semibold text-amber-900 hover:bg-amber-100"
          >
            View Settings
          </button>
        </div>
      )}

      {/* KPI Cards */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {cards.map((card) => {
          const Icon = card.icon;
          return (
            <div
              key={card.label}
              className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm transition hover:border-slate-300"
            >
              <div className="flex items-center justify-between">
                <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                  {card.label}
                </p>
                <div className={`flex h-9 w-9 items-center justify-center rounded-xl ${card.accent}`}>
                  <Icon className="h-4 w-4" />
                </div>
              </div>
              <p className="mt-3 text-3xl font-bold tracking-tight text-navy-900 tabular-nums">
                {card.value}
              </p>
              <p className="mt-1 text-xs text-slate-500">{card.sub}</p>
            </div>
          );
        })}
      </div>

      {/* Financial Visualizations (strictly document-backed) */}
      <div>
        <div className="mb-3 flex items-center justify-between">
          <div>
            <h3 className="text-base font-semibold text-navy-900">
              Extracted Financial Analytics
            </h3>
            <p className="text-xs text-slate-500">
              Charts render exclusively from metrics verified in your uploaded financial documents.
            </p>
          </div>
          <button
            type="button"
            onClick={() => onNavigate("insights")}
            className="text-xs font-semibold text-brand-600 hover:text-brand-700"
          >
            View Full Provenance →
          </button>
        </div>
        <FinancialCharts analytics={analytics} />
      </div>

      {/* Recent Document Queue */}
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="mb-4 flex items-center justify-between">
          <div>
            <h3 className="text-base font-semibold text-navy-900">Recent Document Activity</h3>
            <p className="text-xs text-slate-500">Latest PDFs ingested into the vector store</p>
          </div>
          <button
            type="button"
            onClick={() => onNavigate("documents")}
            className="text-xs font-semibold text-brand-600 hover:text-brand-700"
          >
            Manage Library →
          </button>
        </div>

        {recentDocs.length === 0 ? (
          <div className="flex flex-col items-center justify-center rounded-xl border border-dashed border-slate-200 py-10 text-center">
            <FileText className="mb-2 h-8 w-8 text-slate-300" />
            <p className="text-sm font-medium text-slate-700">No financial documents uploaded yet</p>
            <p className="mt-1 text-xs text-slate-500">
              Head to the Document Library to upload annual reports or financial statements.
            </p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead>
                <tr className="border-b border-slate-200 text-xs font-semibold uppercase tracking-wider text-slate-500">
                  <th className="pb-3 pr-4">Document</th>
                  <th className="pb-3 pr-4">Category</th>
                  <th className="pb-3 pr-4">Pages / Chunks</th>
                  <th className="pb-3 pr-4">Size</th>
                  <th className="pb-3 pr-4">Status</th>
                  <th className="pb-3">Uploaded</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {recentDocs.map((doc) => (
                  <tr key={doc.document_id} className="hover:bg-slate-50/80">
                    <td className="py-3 pr-4 font-medium text-navy-900">{doc.filename}</td>
                    <td className="py-3 pr-4 text-xs text-slate-600">{doc.document_type}</td>
                    <td className="py-3 pr-4 text-xs text-slate-600 tabular-nums">
                      {doc.page_count} pages • {doc.chunk_count} chunks
                    </td>
                    <td className="py-3 pr-4 text-xs text-slate-600 tabular-nums">
                      {formatBytes(doc.file_size_bytes)}
                    </td>
                    <td className="py-3 pr-4">
                      <span
                        className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-medium ${
                          doc.status === "indexed"
                            ? "bg-emerald-50 text-emerald-700"
                            : doc.status === "failed"
                            ? "bg-rose-50 text-rose-700"
                            : "bg-amber-50 text-amber-700"
                        }`}
                      >
                        {doc.status === "processing" && <Clock className="h-3 w-3 animate-spin" />}
                        {doc.status}
                      </span>
                    </td>
                    <td className="py-3 text-xs text-slate-500">{formatDateTime(doc.uploaded_at)}</td>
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
