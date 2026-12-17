import React from "react";
import {
  LayoutDashboard,
  FileText,
  MessageSquareText,
  TrendingUp,
  Settings,
  ShieldCheck,
  X,
  Database,
} from "lucide-react";

const NAV_ITEMS = [
  { id: "dashboard", label: "Dashboard", icon: LayoutDashboard },
  { id: "documents", label: "Document Library", icon: FileText },
  { id: "assistant", label: "AI Financial Assistant", icon: MessageSquareText },
  { id: "insights", label: "Financial Insights", icon: TrendingUp },
  { id: "settings", label: "Settings", icon: Settings },
];

export default function Sidebar({
  activePage,
  onNavigate,
  health,
  mobileOpen,
  onCloseMobile,
}) {
  const sidebarContent = (
    <div className="flex h-full flex-col bg-navy-900 text-slate-100">
      {/* Brand Header */}
      <div className="flex items-center justify-between border-b border-navy-700/80 px-5 py-5">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-brand-600 shadow-lg shadow-brand-600/25">
            <ShieldCheck className="h-5 w-5 text-white" />
          </div>
          <div>
            <h1 className="text-base font-bold tracking-tight text-white">FinSight AI</h1>
            <p className="text-xs text-slate-400">Financial RAG Platform</p>
          </div>
        </div>
        <button
          type="button"
          onClick={onCloseMobile}
          className="rounded-lg p-1.5 text-slate-400 hover:bg-navy-800 hover:text-white lg:hidden"
          aria-label="Close navigation"
        >
          <X className="h-5 w-5" />
        </button>
      </div>

      {/* Navigation Links */}
      <nav className="flex-1 space-y-1.5 px-3 py-5">
        <p className="px-3 pb-2 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
          Workspace
        </p>
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          const isActive = activePage === item.id;
          return (
            <button
              key={item.id}
              type="button"
              onClick={() => {
                onNavigate(item.id);
                onCloseMobile?.();
              }}
              className={`flex w-full items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium transition-all duration-150 ${
                isActive
                  ? "bg-brand-600 text-white shadow-md shadow-brand-600/20"
                  : "text-slate-300 hover:bg-navy-800 hover:text-white"
              }`}
            >
              <Icon className={`h-4 w-4 shrink-0 ${isActive ? "text-white" : "text-slate-400"}`} />
              <span className="truncate">{item.label}</span>
            </button>
          );
        })}
      </nav>

      {/* System Telemetry Footer */}
      <div className="border-t border-navy-700/80 p-4">
        <div className="rounded-xl bg-navy-800/90 p-3.5 text-xs">
          <div className="mb-2 flex items-center justify-between">
            <span className="flex items-center gap-1.5 font-medium text-slate-300">
              <Database className="h-3.5 w-3.5 text-brand-500" />
              Vector Engine
            </span>
            <span
              className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[10px] font-semibold ${
                health?.status === "healthy"
                  ? "bg-emerald-500/15 text-emerald-300"
                  : "bg-amber-500/15 text-amber-300"
              }`}
            >
              <span
                className={`h-1.5 w-1.5 rounded-full ${
                  health?.status === "healthy" ? "bg-emerald-400" : "bg-amber-400"
                }`}
              />
              {health?.status === "healthy" ? "Online" : "Checking"}
            </span>
          </div>
          <div className="space-y-1 text-[11px] text-slate-400">
            <div className="flex justify-between">
              <span>LLM (Gemini):</span>
              <span className={health?.gemini_configured ? "text-emerald-300" : "text-amber-300"}>
                {health?.gemini_configured ? "Connected" : "Key Needed"}
              </span>
            </div>
            <div className="flex justify-between">
              <span>Embeddings:</span>
              <span className="text-slate-200 capitalize">
                {health?.active_embedding_provider || "—"}
              </span>
            </div>
            <div className="flex justify-between tabular-nums">
              <span>Chroma Chunks:</span>
              <span className="text-slate-200">{health?.vector_store_chunks ?? 0}</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );

  return (
    <>
      {/* Desktop Sidebar */}
      <aside className="hidden w-64 shrink-0 border-r border-navy-800 lg:block">
        {sidebarContent}
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div
            className="fixed inset-0 bg-navy-950/60 backdrop-blur-sm"
            onClick={onCloseMobile}
          />
          <aside className="relative z-10 w-64 max-w-[80vw] shadow-2xl">{sidebarContent}</aside>
        </div>
      )}
    </>
  );
}
