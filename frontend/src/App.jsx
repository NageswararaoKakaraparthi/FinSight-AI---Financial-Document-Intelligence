import React, { useCallback, useEffect, useState } from "react";
import { Menu, RefreshCw } from "lucide-react";
import Sidebar from "./components/Sidebar";
import DashboardPage from "./pages/DashboardPage";
import DocumentLibraryPage from "./pages/DocumentLibraryPage";
import AssistantPage from "./pages/AssistantPage";
import InsightsPage from "./pages/InsightsPage";
import SettingsPage from "./pages/SettingsPage";
import { api } from "./services/api";

const PAGE_TITLES = {
  dashboard: "Dashboard",
  documents: "Document Library",
  assistant: "AI Financial Assistant",
  insights: "Financial Insights",
  settings: "Settings",
};

export default function App() {
  const [activePage, setActivePage] = useState("dashboard");
  const [mobileOpen, setMobileOpen] = useState(false);
  const [health, setHealth] = useState(null);
  const [documents, setDocuments] = useState([]);
  const [analytics, setAnalytics] = useState(null);
  const [refreshing, setRefreshing] = useState(false);
  const [backendError, setBackendError] = useState(null);

  const refreshAll = useCallback(async () => {
    setRefreshing(true);
    try {
      const [h, d, a] = await Promise.all([
        api.getHealth(),
        api.getDocuments(),
        api.getAnalytics(),
      ]);
      setHealth(h);
      setDocuments(d.documents || []);
      setAnalytics(a);
      setBackendError(null);
    } catch (err) {
      setBackendError(err.message || "Unable to connect to FastAPI backend.");
    } finally {
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    refreshAll();
  }, [refreshAll]);

  return (
    <div className="flex min-h-screen bg-slate-50 text-slate-900">
      <Sidebar
        activePage={activePage}
        onNavigate={setActivePage}
        health={health}
        mobileOpen={mobileOpen}
        onCloseMobile={() => setMobileOpen(false)}
      />

      <div className="flex min-w-0 flex-1 flex-col">
        {/* Top Header */}
        <header className="sticky top-0 z-30 flex h-16 items-center justify-between border-b border-slate-200 bg-white/90 px-4 backdrop-blur sm:px-6">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileOpen(true)}
              className="rounded-lg p-2 text-slate-600 hover:bg-slate-100 lg:hidden"
              aria-label="Open menu"
            >
              <Menu className="h-5 w-5" />
            </button>
            <h1 className="text-base font-semibold text-navy-900">
              {PAGE_TITLES[activePage]}
            </h1>
          </div>

          <div className="flex items-center gap-3">
            {backendError && (
              <span className="hidden rounded-lg bg-rose-50 px-2.5 py-1 text-xs font-medium text-rose-700 sm:inline">
                Backend Offline
              </span>
            )}
            <button
              type="button"
              onClick={refreshAll}
              disabled={refreshing}
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 transition hover:bg-slate-50"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${refreshing ? "animate-spin" : ""}`} />
              Sync
            </button>
          </div>
        </header>

        {/* Main Workspace */}
        <main className="flex-1 p-4 sm:p-6">
          {backendError && (
            <div className="mb-5 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">
              <strong>Backend Connection Error:</strong> {backendError} — Ensure the FastAPI server
              is running on <code className="rounded bg-rose-100 px-1">http://localhost:8000</code>.
            </div>
          )}

          {activePage === "dashboard" && (
            <DashboardPage
              analytics={analytics}
              documents={documents}
              health={health}
              onNavigate={setActivePage}
            />
          )}
          {activePage === "documents" && (
            <DocumentLibraryPage documents={documents} onRefresh={refreshAll} />
          )}
          {activePage === "assistant" && (
            <AssistantPage documents={documents} onAnalyticsRefresh={refreshAll} />
          )}
          {activePage === "insights" && (
            <InsightsPage analytics={analytics} documents={documents} />
          )}
          {activePage === "settings" && (
            <SettingsPage health={health} onRefreshAll={refreshAll} />
          )}
        </main>
      </div>
    </div>
  );
}
