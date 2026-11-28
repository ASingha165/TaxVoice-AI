/**
 * Shared frontend API client for TaxVoice AI.
 * Connects static UI pages to the FastAPI backend via same-origin proxy (/api/v1).
 */
const TaxVoiceAPI = (() => {
  const baseUrl = window.TAXVOICE_API_BASE || "/api/v1";

  async function request(path, options = {}) {
    const response = await fetch(`${baseUrl}${path}`, {
      headers: { "Content-Type": "application/json", ...(options.headers || {}) },
      ...options,
    });
    if (!response.ok) {
      throw new Error(`API error ${response.status}: ${response.statusText}`);
    }
    return response.json();
  }

  return {
    getProfile: () => request("/profile"),
    getDocuments: () => request("/documents"),
    compareRegimes: (profile) =>
      request("/tax/compare", { method: "POST", body: JSON.stringify(profile) }),
    queryVoice: (transcript, profile = null) =>
      request("/voice/query", {
        method: "POST",
        body: JSON.stringify({ transcript, profile }),
      }),
    getReportSummary: () => request("/reports/summary"),
  };
})();

window.TaxVoiceAPI = TaxVoiceAPI;
