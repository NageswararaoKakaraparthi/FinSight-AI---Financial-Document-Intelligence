import React, { useState } from "react";
import { Sparkles, FileSpreadsheet, Loader2, ShieldAlert, FileText } from "lucide-react";
import FinancialCharts from "../components/FinancialCharts";
import { api } from "../services/api";
import { formatCurrencyMillions } from "../utils/format";

export default function InsightsPage({ analytics, documents }) {
  const [brief, setBrief] = useState(null);
  const [loadingBrief, setLoadingBrief] = useState(false);
  const [briefError, setBriefError] = useState(null);

  const indexedCount = (documents || []).filter((d) => d.status === "indexed").length;
  const metrics = analytics?.extracted_metrics || [];

  const generateBrief = async () => {
    setLoadingBrief(true);
    setBriefError(null);
    try {
      const res = await api.askQuestion({
        question:
          "Provide a structured executive summary of revenue, profitability, balance sheet liabilities, cash flow position, and key financial risks mentioned across the uploaded documents.",
        session_id: "insights-brief",
        top_k: 8,
      });
      setBrief(res);
    } catch (err) {
      setBriefError(err.message);
    } finally {
      setLoadingBrief(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
        <div>
          <h2 className="text-xl font-bold text-navy-900">Financial Insights</h2>
          <p className="text-sm text-slate-500">
            Verified quantitative metrics and grounded executive risk analysis extracted directly
            from uploaded PDFs.
          </p>
        </div>
        <button
          type="button"
          disabled={loadingBrief || indexedCount === 0}
          onClick={generateBrief}
          className="inline-flex items-center gap-2 rounded-xl bg-brand-600 px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-brand-700 disabled:cursor-not-allowed disabled:opacity-50"
        >
          {loadingBrief ? (
            <Loader2 className="h-4 w-4 animate-spin" />
          ) : (
            <Sparkles className="h-4 w-4" />
          )}
          Generate Grounded Executive Brief
        </button>
      </div>

      {briefError && (
        <div className="flex items-center gap-2 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">
          <ShieldAlert className="h-4 w-4 shrink-0" />
          <span>{briefError}</span>
        </div>
      )}

      {brief && (
        <div className="rounded-2xl border border-brand-200 bg-white p-5 shadow-sm">
          <div className="mb-3 flex items-center justify-between">
            <h3 className="flex items-center gap-2 text-sm font-semibold text-navy-900">
              <Sparkles className="h-4 w-4 text-brand-600" />
              RAG Executive Financial & Risk Brief
            </h3>
            <span className="rounded-full bg-brand-50 px-2.5 py-0.5 text-[11px] font-medium text-brand-700">
              Model: {brief.model_used}
            </span>
          </div>
          <div className="whitespace-pre-wrap text-sm leading-relaxed text-slate-700">
            {brief.answer}
          </div>
          {brief.sources && brief.sources.length > 0 && (
            <div className="mt-4 flex flex-wrap gap-1.5 border-t border-slate-100 pt-3">
              {brief.sources.map((src, i) => (
                <span
                  key={`${src.document_id}-${src.page_number}-${i}`}
                  className="inline-flex items-center gap-1 rounded-md bg-slate-100 px-2 py-0.5 text-[11px] font-medium text-navy-900"
                >
                  <FileText className="h-3 w-3 text-brand-600" />
                  {src.document_name} (p.{src.page_number})
                </span>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Charts */}
      <FinancialCharts analytics={analytics} />

      {/* Metric Provenance Table */}
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="mb-4 flex items-center justify-between">
          <div>
            <h3 className="text-sm font-semibold text-navy-900">
              Extracted Financial Metrics Provenance
            </h3>
            <p className="text-xs text-slate-500">
              Every plotted metric below is traceable to an exact document line and page number.
            </p>
          </div>
          <span className="rounded-full bg-slate-100 px-2.5 py-1 text-xs font-semibold text-slate-700 tabular-nums">
            {metrics.length} Verified Data Point{metrics.length === 1 ? "" : "s"}
          </span>
        </div>

        {metrics.length === 0 ? (
          <div className="flex flex-col items-center justify-center rounded-xl border border-dashed border-slate-200 py-10 text-center">
            <FileSpreadsheet className="mb-2 h-8 w-8 text-slate-300" />
            <p className="text-sm font-medium text-slate-700">
              No quantitative financial metrics extracted yet
            </p>
            <p className="mt-1 max-w-md text-xs text-slate-500">
              Upload financial statements (Income Statement, Balance Sheet, Cash Flow Statement, or
              Annual Report) in the Document Library to inspect extracted figures and citations.
            </p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead>
                <tr className="border-b border-slate-200 text-xs font-semibold uppercase tracking-wider text-slate-500">
                  <th className="pb-3 pr-4">Metric</th>
                  <th className="pb-3 pr-4">Period</th>
                  <th className="pb-3 pr-4">Normalized Value</th>
                  <th className="pb-3 pr-4">Source Document</th>
                  <th className="pb-3 pr-4">Page</th>
                  <th className="pb-3">Source Line Evidence</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {metrics.map((m, idx) => (
                  <tr key={`${m.document_id}-${m.metric_key}-${m.period}-${idx}`} className="hover:bg-slate-50/70">
                    <td className="py-3 pr-4 font-medium text-navy-900">{m.metric_label}</td>
                    <td className="py-3 pr-4 text-xs font-semibold text-slate-700">{m.period}</td>
                    <td className="py-3 pr-4 text-xs font-semibold text-brand-700 tabular-nums">
                      {formatCurrencyMillions(m.value)}
                    </td>
                    <td className="py-3 pr-4 text-xs text-slate-700">{m.document_name}</td>
                    <td className="py-3 pr-4 text-xs text-slate-600 tabular-nums">
                      p.{m.page_number}
                    </td>
                    <td className="max-w-md truncate py-3 text-xs text-slate-500" title={m.evidence_snippet}>
                      {m.evidence_snippet}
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
