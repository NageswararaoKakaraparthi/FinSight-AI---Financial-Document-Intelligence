import React, { useEffect, useRef, useState } from "react";
import {
  Send,
  Sparkles,
  BookOpen,
  FileText,
  Trash2,
  Bot,
  User,
  Copy,
  Check,
  AlertTriangle,
  Filter,
  Loader2,
} from "lucide-react";
import { api } from "../services/api";

const SAMPLE_QUESTIONS = [
  "What was the company's total revenue in 2025?",
  "Compare revenue and net profit across two financial years.",
  "What are the company's major liabilities?",
  "Explain the company's cash flow position.",
  "What was the year-over-year revenue growth?",
  "Summarize the management discussion section.",
  "Identify the major financial risks mentioned in the report.",
];

export default function AssistantPage({ documents, onAnalyticsRefresh }) {
  const indexedDocs = (documents || []).filter((d) => d.status === "indexed");
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [selectedDocIds, setSelectedDocIds] = useState([]);
  const [activeSources, setActiveSources] = useState([]);
  const [selectedMessageId, setSelectedMessageId] = useState(null);
  const [copiedId, setCopiedId] = useState(null);
  const endRef = useRef(null);

  useEffect(() => {
    let mounted = true;
    api
      .getChatHistory("default")
      .then((res) => {
        if (!mounted || !res?.turns?.length) return;
        const hydrated = [];
        for (const turn of res.turns) {
          hydrated.push({
            id: `${turn.id}-u`,
            role: "user",
            content: turn.question,
            timestamp: turn.timestamp,
          });
          hydrated.push({
            id: turn.id,
            role: "assistant",
            content: turn.answer,
            sources: turn.sources || [],
            modelUsed: turn.model_used,
            insufficientContext: turn.insufficient_context,
            timestamp: turn.timestamp,
          });
        }
        setMessages(hydrated);
        const lastAssistant = [...hydrated].reverse().find((m) => m.role === "assistant");
        if (lastAssistant) {
          setActiveSources(lastAssistant.sources || []);
          setSelectedMessageId(lastAssistant.id);
        }
      })
      .catch(() => {});
    return () => {
      mounted = false;
    };
  }, []);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  const toggleDocFilter = (docId) => {
    setSelectedDocIds((prev) =>
      prev.includes(docId) ? prev.filter((id) => id !== docId) : [...prev, docId]
    );
  };

  const handleSend = async (questionOverride = null) => {
    const query = (questionOverride ?? input).trim();
    if (!query || loading) return;

    setError(null);
    if (!questionOverride) setInput("");

    const userMsg = {
      id: `user-${Date.now()}`,
      role: "user",
      content: query,
      timestamp: new Date().toISOString(),
    };

    const historyPayload = messages.slice(-8).map((m) => ({
      role: m.role,
      content: m.content,
    }));

    setMessages((prev) => [...prev, userMsg]);
    setLoading(true);

    try {
      const res = await api.askQuestion({
        question: query,
        session_id: "default",
        document_ids: selectedDocIds.length > 0 ? selectedDocIds : null,
        conversation_history: historyPayload,
      });

      const assistantMsg = {
        id: `ast-${Date.now()}`,
        role: "assistant",
        content: res.answer,
        sources: res.sources || [],
        modelUsed: res.model_used,
        llmConfigured: res.llm_configured,
        insufficientContext: res.insufficient_context,
        thresholdUsed: res.threshold_used,
        timestamp: res.timestamp,
      };

      setMessages((prev) => [...prev, assistantMsg]);
      setActiveSources(assistantMsg.sources);
      setSelectedMessageId(assistantMsg.id);
      await onAnalyticsRefresh?.();
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleClearChat = async () => {
    try {
      await api.clearChatHistory("default");
      setMessages([]);
      setActiveSources([]);
      setSelectedMessageId(null);
      setError(null);
    } catch (err) {
      setError(err.message);
    }
  };

  const handleCopy = (id, text) => {
    navigator.clipboard?.writeText(text);
    setCopiedId(id);
    setTimeout(() => setCopiedId(null), 1500);
  };

  return (
    <div className="flex h-[calc(100vh-7.5rem)] flex-col gap-4 lg:flex-row">
      {/* Main Chat Panel */}
      <div className="flex min-h-0 flex-1 flex-col rounded-2xl border border-slate-200 bg-white shadow-sm">
        {/* Chat Top Bar */}
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 px-5 py-3.5">
          <div className="flex items-center gap-2.5">
            <div className="flex h-8 w-8 items-center justify-center rounded-xl bg-navy-900 text-white">
              <Sparkles className="h-4 w-4 text-brand-400" />
            </div>
            <div>
              <h2 className="text-sm font-semibold text-navy-900">AI Financial Assistant</h2>
              <p className="text-[11px] text-slate-500">
                Grounded in {indexedDocs.length} indexed PDF{indexedDocs.length === 1 ? "" : "s"}
                {selectedDocIds.length > 0 ? ` (${selectedDocIds.length} selected)` : ""}
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            {messages.length > 0 && (
              <button
                type="button"
                onClick={handleClearChat}
                className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 px-2.5 py-1.5 text-xs font-medium text-slate-600 hover:bg-slate-50 hover:text-rose-600"
              >
                <Trash2 className="h-3.5 w-3.5" />
                Clear History
              </button>
            )}
          </div>
        </div>

        {/* Document Scope Filter Strip */}
        {indexedDocs.length > 0 && (
          <div className="flex items-center gap-2 overflow-x-auto border-b border-slate-100 bg-slate-50/70 px-5 py-2">
            <span className="flex shrink-0 items-center gap-1 text-[11px] font-semibold text-slate-500">
              <Filter className="h-3 w-3" /> Scope:
            </span>
            <button
              type="button"
              onClick={() => setSelectedDocIds([])}
              className={`shrink-0 rounded-full px-2.5 py-0.5 text-[11px] font-medium transition ${
                selectedDocIds.length === 0
                  ? "bg-navy-900 text-white"
                  : "bg-white text-slate-600 ring-1 ring-slate-200 hover:bg-slate-100"
              }`}
            >
              All Documents ({indexedDocs.length})
            </button>
            {indexedDocs.map((doc) => {
              const active = selectedDocIds.includes(doc.document_id);
              return (
                <button
                  key={doc.document_id}
                  type="button"
                  onClick={() => toggleDocFilter(doc.document_id)}
                  className={`shrink-0 truncate rounded-full px-2.5 py-0.5 text-[11px] font-medium transition ${
                    active
                      ? "bg-brand-600 text-white"
                      : "bg-white text-slate-600 ring-1 ring-slate-200 hover:bg-slate-100"
                  }`}
                >
                  {doc.filename}
                </button>
              );
            })}
          </div>
        )}

        {/* Messages Thread */}
        <div className="flex-1 space-y-5 overflow-y-auto px-5 py-5">
          {messages.length === 0 ? (
            <div className="mx-auto flex max-w-2xl flex-col items-center justify-center py-8 text-center">
              <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-2xl bg-brand-50 text-brand-600">
                <Bot className="h-6 w-6" />
              </div>
              <h3 className="text-base font-semibold text-navy-900">
                Ask Anything About Your Financial Documents
              </h3>
              <p className="mt-1 text-xs text-slate-500">
                Every response is strictly retrieved from ChromaDB vector chunks and cited with
                exact document names and page numbers.
              </p>

              <div className="mt-6 grid w-full grid-cols-1 gap-2 sm:grid-cols-2">
                {SAMPLE_QUESTIONS.map((q) => (
                  <button
                    key={q}
                    type="button"
                    onClick={() => handleSend(q)}
                    className="rounded-xl border border-slate-200 bg-slate-50/70 px-3.5 py-2.5 text-left text-xs font-medium text-slate-700 transition hover:border-brand-300 hover:bg-brand-50/50 hover:text-brand-700"
                  >
                    {q}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            messages.map((msg) => {
              const isUser = msg.role === "user";
              const isSelected = selectedMessageId === msg.id;
              return (
                <div
                  key={msg.id}
                  className={`flex gap-3 ${isUser ? "justify-end" : "justify-start"}`}
                >
                  {!isUser && (
                    <div className="mt-1 flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-navy-900 text-white">
                      <Bot className="h-4 w-4 text-brand-400" />
                    </div>
                  )}

                  <div
                    onClick={() => {
                      if (!isUser) {
                        setActiveSources(msg.sources || []);
                        setSelectedMessageId(msg.id);
                      }
                    }}
                    className={`group relative max-w-[85%] rounded-2xl px-4 py-3 text-sm leading-relaxed ${
                      isUser
                        ? "bg-brand-600 text-white shadow-sm"
                        : `cursor-pointer border bg-slate-50 text-slate-800 ${
                            isSelected ? "border-brand-400 ring-2 ring-brand-100" : "border-slate-200"
                          }`
                    }`}
                  >
                    <div className="whitespace-pre-wrap">{msg.content}</div>

                    {!isUser && (
                      <div className="mt-3 flex flex-wrap items-center justify-between gap-2 border-t border-slate-200/80 pt-2 text-[11px] text-slate-500">
                        <div className="flex flex-wrap items-center gap-1.5">
                          {msg.sources && msg.sources.length > 0 ? (
                            msg.sources.map((src, idx) => (
                              <span
                                key={`${src.document_id}-${src.page_number}-${idx}`}
                                className="inline-flex items-center gap-1 rounded-md bg-white px-2 py-0.5 font-medium text-navy-900 ring-1 ring-slate-200"
                              >
                                <FileText className="h-3 w-3 text-brand-600" />
                                {src.document_name} (p.{src.page_number})
                              </span>
                            ))
                          ) : (
                            <span className="text-amber-700">No citations matched threshold</span>
                          )}
                        </div>
                        <button
                          type="button"
                          onClick={(e) => {
                            e.stopPropagation();
                            handleCopy(msg.id, msg.content);
                          }}
                          className="inline-flex items-center gap-1 rounded px-1.5 py-0.5 text-slate-400 hover:bg-white hover:text-slate-700"
                        >
                          {copiedId === msg.id ? (
                            <>
                              <Check className="h-3 w-3 text-emerald-600" /> Copied
                            </>
                          ) : (
                            <>
                              <Copy className="h-3 w-3" /> Copy
                            </>
                          )}
                        </button>
                      </div>
                    )}
                  </div>

                  {isUser && (
                    <div className="mt-1 flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-slate-200 text-navy-900">
                      <User className="h-4 w-4" />
                    </div>
                  )}
                </div>
              );
            })
          )}

          {loading && (
            <div className="flex items-start gap-3">
              <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-navy-900 text-white">
                <Bot className="h-4 w-4 text-brand-400" />
              </div>
              <div className="flex items-center gap-2 rounded-2xl border border-slate-200 bg-slate-50 px-4 py-3 text-xs text-slate-600">
                <Loader2 className="h-4 w-4 animate-spin text-brand-600" />
                Searching ChromaDB embeddings and synthesizing grounded answer...
              </div>
            </div>
          )}

          {error && (
            <div className="flex items-center gap-2 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs text-rose-800">
              <AlertTriangle className="h-4 w-4 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          <div ref={endRef} />
        </div>

        {/* Input Box */}
        <form
          onSubmit={(e) => {
            e.preventDefault();
            handleSend();
          }}
          className="border-t border-slate-200 p-4"
        >
          <div className="flex items-end gap-2">
            <textarea
              rows={1}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" && !e.shiftKey) {
                  e.preventDefault();
                  handleSend();
                }
              }}
              placeholder={
                indexedDocs.length > 0
                  ? "Ask a financial question or follow-up (Enter to send)..."
                  : "Upload a financial PDF in Document Library first..."
              }
              className="max-h-32 flex-1 resize-none rounded-xl border border-slate-200 bg-slate-50 px-4 py-3 text-sm text-navy-900 placeholder-slate-400 focus:border-brand-500 focus:bg-white focus:outline-none"
            />
            <button
              type="submit"
              disabled={loading || !input.trim()}
              className="inline-flex h-11 items-center gap-2 rounded-xl bg-brand-600 px-4 text-sm font-semibold text-white shadow-sm transition hover:bg-brand-700 disabled:cursor-not-allowed disabled:opacity-50"
            >
              <Send className="h-4 w-4" />
              <span className="hidden sm:inline">Send</span>
            </button>
          </div>
        </form>
      </div>

      {/* Right Source References Panel */}
      <aside className="flex w-full shrink-0 flex-col rounded-2xl border border-slate-200 bg-white shadow-sm lg:w-96">
        <div className="flex items-center justify-between border-b border-slate-200 px-4 py-3.5">
          <div className="flex items-center gap-2">
            <BookOpen className="h-4 w-4 text-brand-600" />
            <h3 className="text-sm font-semibold text-navy-900">Source References</h3>
          </div>
          <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[11px] font-semibold text-slate-600 tabular-nums">
            {activeSources.length} Citation{activeSources.length === 1 ? "" : "s"}
          </span>
        </div>

        <div className="flex-1 space-y-3 overflow-y-auto p-4">
          {activeSources.length === 0 ? (
            <div className="flex h-full min-h-[180px] flex-col items-center justify-center rounded-xl border border-dashed border-slate-200 p-6 text-center">
              <BookOpen className="mb-2 h-7 w-7 text-slate-300" />
              <p className="text-xs font-medium text-slate-600">No source chunks selected</p>
              <p className="mt-1 text-[11px] text-slate-400">
                Ask a question or click any assistant response to inspect exact PDF pages,
                similarity scores, and retrieved excerpts.
              </p>
            </div>
          ) : (
            activeSources.map((src, idx) => (
              <div
                key={`${src.document_id}-${src.chunk_index}-${idx}`}
                className="rounded-xl border border-slate-200 bg-slate-50/70 p-3.5 transition hover:border-brand-300"
              >
                <div className="flex items-start justify-between gap-2">
                  <div className="min-w-0">
                    <p className="truncate text-xs font-semibold text-navy-900">
                      {src.document_name}
                    </p>
                    <p className="mt-0.5 text-[11px] text-slate-500">
                      Page {src.page_number} • Chunk #{src.chunk_index}
                    </p>
                  </div>
                  <span className="shrink-0 rounded-full bg-brand-50 px-2 py-0.5 text-[11px] font-semibold text-brand-700 tabular-nums">
                    {(src.similarity_score * 100).toFixed(0)}% match
                  </span>
                </div>
                <p className="mt-2.5 rounded-lg bg-white p-2.5 text-xs leading-relaxed text-slate-700 ring-1 ring-slate-200/70">
                  “{src.excerpt}”
                </p>
              </div>
            ))
          )}
        </div>
      </aside>
    </div>
  );
}
