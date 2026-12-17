const API_BASE = import.meta.env.VITE_API_BASE_URL || "/api";

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, options);
  const contentType = response.headers.get("content-type") || "";
  const data = contentType.includes("application/json")
    ? await response.json()
    : await response.text();

  if (!response.ok) {
    const detail =
      typeof data === "object" && data !== null
        ? data.detail || data.message || JSON.stringify(data)
        : String(data).trim();
    if (response.status === 500 && !detail) {
      throw new Error(
        "Backend server is unreachable on http://localhost:8000 (proxy returned 500). Start FastAPI first."
      );
    }
    throw new Error(detail || `Request failed with status ${response.status}`);
  }
  return data;
}

export const api = {
  getHealth: () => request("/health"),

  getDocuments: () => request("/documents"),

  uploadDocument: (file, documentType = "Auto-Detect") => {
    const formData = new FormData();
    formData.append("file", file);
    formData.append("document_type", documentType);
    return request("/upload", {
      method: "POST",
      body: formData,
    });
  },

  deleteDocument: (documentId) =>
    request(`/documents/${encodeURIComponent(documentId)}`, {
      method: "DELETE",
    }),

  reindexDocuments: () =>
    request("/documents/reindex", {
      method: "POST",
    }),

  askQuestion: (payload) =>
    request("/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),

  getChatHistory: (sessionId = "default") =>
    request(`/chat/history?session_id=${encodeURIComponent(sessionId)}`),

  clearChatHistory: (sessionId = "default") =>
    request(`/chat/history?session_id=${encodeURIComponent(sessionId)}`, {
      method: "DELETE",
    }),

  getAnalytics: () => request("/analytics"),

  getSettings: () => request("/settings"),

  updateSettings: (payload) =>
    request("/settings", {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
};
