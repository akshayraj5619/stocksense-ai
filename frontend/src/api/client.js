const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "";

export async function analyzeAsset(query, forceRefresh = false) {
  const response = await fetch(`${API_BASE_URL}/api/analyze`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify({ query, force_refresh: forceRefresh })
  });

  if (response.status === 429) {
    throw new Error("Rate limit reached. Please wait a minute and try again.");
  }

  if (!response.ok) {
    let detail = "Analysis failed. Please try another asset.";
    try {
      const payload = await response.json();
      detail = payload.detail || detail;
    } catch {
      // Ignore malformed error responses.
    }
    throw new Error(detail);
  }

  return response.json();
}

