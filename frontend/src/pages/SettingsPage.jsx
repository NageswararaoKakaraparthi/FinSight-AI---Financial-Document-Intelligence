import React, { useEffect, useState } from "react";
import {
  Save,
  RefreshCw,
  CheckCircle2,
  AlertCircle,
  KeyRound,
  Sliders,
  Loader2,
} from "lucide-react";
import { api } from "../services/api";

export default function SettingsPage({ health, onRefreshAll }) {
  const [form, setForm] = useState(null);
  const [saving, setSaving] = useState(false);
  const [reindexing, setReindexing] = useState(false);
  const [feedback, setFeedback] = useState(null);

  useEffect(() => {
    api
      .getSettings()
      .then((res) => setForm(res))
      .catch((err) => setFeedback({ type: "error", message: err.message }));
  }, []);

  const handleSave = async (e) => {
    e.preventDefault();
    if (!form) return;
    setSaving(true);
    setFeedback(null);
    try {
      const updated = await api.updateSettings({
        gemini_model: form.gemini_model,
        gemini_embedding_model: form.gemini_embedding_model,
        embedding_provider: form.embedding_provider,
        local_embedding_model: form.local_embedding_model,
        chunk_size: Number(form.chunk_size),
        chunk_overlap: Number(form.chunk_overlap),
        top_k: Number(form.top_k),
        similarity_threshold: Number(form.similarity_threshold),
      });
      setForm(updated);
      setFeedback({ type: "success", message: "RAG pipeline settings saved successfully." });
      await onRefreshAll?.();
    } catch (err) {
      setFeedback({ type: "error", message: err.message });
    } finally {
      setSaving(false);
    }
  };

  const handleReindex = async () => {
    setReindexing(true);
    setFeedback(null);
    try {
      const res = await api.reindexDocuments();
      setFeedback({
        type: "success",
        message: `Re-indexing complete: ${res.reindexed} document(s) updated, ${res.failed} failed.`,
      });
      await onRefreshAll?.();
    } catch (err) {
      setFeedback({ type: "error", message: err.message });
    } finally {
      setReindexing(false);
    }
  };

  if (!form) {
    return (
      <div className="flex h-64 items-center justify-center text-sm text-slate-500">
        <Loader2 className="mr-2 h-4 w-4 animate-spin text-brand-600" />
        Loading RAG configuration...
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <div>
        <h2 className="text-xl font-bold text-navy-900">Platform Settings</h2>
        <p className="text-sm text-slate-500">
          Configure Gemini LLM models, embedding provider, chunking parameters, and retrieval
          thresholds.
        </p>
      </div>

      {feedback && (
        <div
          className={`flex items-center gap-2 rounded-xl border px-4 py-3 text-sm ${
            feedback.type === "error"
              ? "border-rose-200 bg-rose-50 text-rose-800"
              : "border-emerald-200 bg-emerald-50 text-emerald-800"
          }`}
        >
          {feedback.type === "error" ? (
            <AlertCircle className="h-4 w-4 shrink-0" />
          ) : (
            <CheckCircle2 className="h-4 w-4 shrink-0" />
          )}
          <span>{feedback.message}</span>
        </div>
      )}

      {/* Environment Security Status Card */}
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
          <div className="flex items-start gap-3">
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-navy-900 text-white">
              <KeyRound className="h-5 w-5 text-brand-400" />
            </div>
            <div>
              <h3 className="text-sm font-semibold text-navy-900">
                Gemini API Key Security Status
              </h3>
              <p className="mt-0.5 text-xs text-slate-500">
                API keys are read exclusively on the backend from <code className="rounded bg-slate-100 px-1">backend/.env</code> and never exposed to the browser.
              </p>
            </div>
          </div>
          <span
            className={`inline-flex shrink-0 items-center gap-1.5 rounded-full px-3 py-1 text-xs font-semibold ${
              form.api_key_configured
                ? "bg-emerald-50 text-emerald-700"
                : "bg-amber-50 text-amber-800"
            }`}
          >
            <span
              className={`h-2 w-2 rounded-full ${
                form.api_key_configured ? "bg-emerald-500" : "bg-amber-500"
              }`}
            />
            {form.api_key_configured ? "GEMINI_API_KEY Active" : "GEMINI_API_KEY Not Set"}
          </span>
        </div>
      </div>

      {/* RAG Configuration Form */}
      <form
        onSubmit={handleSave}
        className="space-y-6 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm"
      >
        <div className="flex items-center gap-2 border-b border-slate-100 pb-3">
          <Sliders className="h-4 w-4 text-brand-600" />
          <h3 className="text-sm font-semibold text-navy-900">
            Retrieval & Generation Parameters
          </h3>
        </div>

        <div className="grid grid-cols-1 gap-5 sm:grid-cols-2">
          <div>
            <label className="mb-1.5 block text-xs font-semibold text-slate-700">
              Gemini LLM Model
            </label>
            <select
              value={form.gemini_model}
              onChange={(e) => setForm({ ...form, gemini_model: e.target.value })}
              className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2.5 text-sm text-navy-900 focus:border-brand-500 focus:bg-white focus:outline-none"
            >
              <option value="gemini-3.5-flash-lite">gemini-3.5-flash-lite (Recommended)</option>
              <option value="gemini-3.5-flash">gemini-3.5-flash</option>
              <option value="gemini-2.5-pro">gemini-2.5-pro</option>
            </select>
          </div>

          <div>
            <label className="mb-1.5 block text-xs font-semibold text-slate-700">
              Embedding Provider
            </label>
            <select
              value={form.embedding_provider}
              onChange={(e) => setForm({ ...form, embedding_provider: e.target.value })}
              className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2.5 text-sm text-navy-900 focus:border-brand-500 focus:bg-white focus:outline-none"
            >
              <option value="auto">Auto (Gemini if API key set, else Local)</option>
              <option value="gemini">Google Generative AI Embeddings</option>
              <option value="local">Local SentenceTransformer ({form.local_embedding_model})</option>
            </select>
            <p className="mt-1 text-[11px] text-slate-500">
              Active backend collection: <code className="text-navy-900">{health?.active_collection}</code>
            </p>
          </div>

          <div>
            <label className="mb-1.5 flex justify-between text-xs font-semibold text-slate-700">
              <span>Similarity Threshold</span>
              <span className="tabular-nums text-brand-600">
                {Number(form.similarity_threshold).toFixed(2)}
              </span>
            </label>
            <input
              type="range"
              min="0"
              max="0.90"
              step="0.05"
              value={form.similarity_threshold}
              onChange={(e) =>
                setForm({ ...form, similarity_threshold: parseFloat(e.target.value) })
              }
              className="w-full accent-brand-600"
            />
            <p className="mt-1 text-[11px] text-slate-500">
              Chunks below this cosine similarity score are filtered out to prevent hallucination.
            </p>
          </div>

          <div>
            <label className="mb-1.5 block text-xs font-semibold text-slate-700">
              Top-K Retrieved Chunks
            </label>
            <input
              type="number"
              min={1}
              max={20}
              value={form.top_k}
              onChange={(e) => setForm({ ...form, top_k: parseInt(e.target.value || "5", 10) })}
              className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm text-navy-900 tabular-nums focus:border-brand-500 focus:bg-white focus:outline-none"
            />
          </div>

          <div>
            <label className="mb-1.5 block text-xs font-semibold text-slate-700">
              Chunk Size (characters)
            </label>
            <input
              type="number"
              min={200}
              max={4000}
              step={100}
              value={form.chunk_size}
              onChange={(e) =>
                setForm({ ...form, chunk_size: parseInt(e.target.value || "1000", 10) })
              }
              className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm text-navy-900 tabular-nums focus:border-brand-500 focus:bg-white focus:outline-none"
            />
          </div>

          <div>
            <label className="mb-1.5 block text-xs font-semibold text-slate-700">
              Chunk Overlap (characters)
            </label>
            <input
              type="number"
              min={0}
              max={1000}
              step={50}
              value={form.chunk_overlap}
              onChange={(e) =>
                setForm({ ...form, chunk_overlap: parseInt(e.target.value || "200", 10) })
              }
              className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm text-navy-900 tabular-nums focus:border-brand-500 focus:bg-white focus:outline-none"
            />
          </div>
        </div>

        <div className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 pt-4">
          <button
            type="button"
            disabled={reindexing}
            onClick={handleReindex}
            className="inline-flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-4 py-2.5 text-xs font-semibold text-navy-900 transition hover:bg-slate-50 disabled:opacity-50"
          >
            {reindexing ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <RefreshCw className="h-4 w-4" />
            )}
            Re-index All Documents
          </button>

          <button
            type="submit"
            disabled={saving}
            className="inline-flex items-center gap-2 rounded-xl bg-brand-600 px-5 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-brand-700 disabled:opacity-50"
          >
            {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : <Save className="h-4 w-4" />}
            Save Configuration
          </button>
        </div>
      </form>
    </div>
  );
}
