/**
 * Shared frontend API client for TaxVoice AI.
 * Sends a per-tab X-Session-Id header for isolated multi-user sessions.
 */
const TaxVoiceAPI = (() => {
  const baseUrl = window.TAXVOICE_API_BASE || "/api/v1";

  function getSessionId() {
    let sid = sessionStorage.getItem("taxvoice_session_id");
    if (!sid) {
      sid =
        typeof crypto !== "undefined" && crypto.randomUUID
          ? crypto.randomUUID()
          : `tv-${Date.now()}-${Math.random().toString(36).slice(2, 10)}`;
      sessionStorage.setItem("taxvoice_session_id", sid);
    }
    return sid;
  }

  async function request(path, options = {}) {
    const isFormData = options.body instanceof FormData;
    const headers = {
      "X-Session-Id": getSessionId(),
      ...(isFormData ? {} : { "Content-Type": "application/json" }),
      ...(options.headers || {}),
    };

    // Never leave the UI waiting forever if a serverless request stalls.
    const controller = new AbortController();
    const timeoutMs = options.timeoutMs || 15000;
    const timeoutId = setTimeout(() => controller.abort(), timeoutMs);
    let response;
    try {
      response = await fetch(`${baseUrl}${path}`, {
        ...options,
        signal: controller.signal,
        headers,
      });
    } catch (error) {
      if (error.name === "AbortError") {
        throw new Error(`Request timed out after ${Math.round(timeoutMs / 1000)} seconds. Please try again.`);
      }
      throw new Error(`Network error: ${error.message || "Unable to reach TaxVoice AI"}`);
    } finally {
      clearTimeout(timeoutId);
    }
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
    getReportPdfUrl: () =>
      `${baseUrl}/reports/pdf?session_id=${encodeURIComponent(getSessionId())}`,
  };
})();

window.TaxVoiceAPI = TaxVoiceAPI;
