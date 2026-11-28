/**
 * Shared frontend API client for TaxVoice AI.
 * Connects static UI pages to the FastAPI backend via same-origin proxy (/api/v1).
 */
const TaxVoiceAPI = (() => {
  const baseUrl = window.TAXVOICE_API_BASE || "/api/v1";

  async function request(path, options = {}) {
    const isFormData = options.body instanceof FormData;
    const headers = isFormData
      ? { ...(options.headers || {}) }
      : { "Content-Type": "application/json", ...(options.headers || {}) };

    const response = await fetch(`${baseUrl}${path}`, {
      ...options,
      headers,
    });
    if (!response.ok) {
      let detail = response.statusText;
      try {
        const errBody = await response.json();
        detail = errBody.detail || detail;
      } catch (_) {}
      throw new Error(`API error ${response.status}: ${detail}`);
    }
    return response.json();
  }

  return {
    getProfile: () => request("/profile"),
    updateProfile: (profile) =>
      request("/profile", { method: "PUT", body: JSON.stringify(profile) }),
    resetProfile: () => request("/profile/reset", { method: "POST" }),
    getDocuments: () => request("/documents"),
    uploadDocument: (file) => {
      const formData = new FormData();
      formData.append("file", file);
      return request("/documents/upload", { method: "POST", body: formData });
    },
    confirmDocument: (docId, payload) =>
      request(`/documents/${encodeURIComponent(docId)}/confirm`, {
        method: "PUT",
        body: JSON.stringify(payload),
      }),
    clearDocuments: () => request("/documents", { method: "DELETE" }),
    compareRegimes: (profile) =>
      request("/tax/compare", { method: "POST", body: JSON.stringify(profile) }),
    queryVoice: (transcript, profile = null) =>
      request("/voice/query", {
        method: "POST",
        body: JSON.stringify({ transcript, profile }),
      }),
    getReportSummary: () => request("/reports/summary"),
    getReportPdfUrl: () => `${baseUrl}/reports/pdf`,
  };
})();

window.TaxVoiceAPI = TaxVoiceAPI;
