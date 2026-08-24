const BASE_URL = import.meta.env.VITE_API_URL || "http://localhost:5000"

async function request(path, options = {}) {
  const res = await fetch(`${BASE_URL}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  })

  if (!res.ok) {
    let message = `Request failed (${res.status})`
    try {
      const body = await res.json()
      if (body?.error) message = body.error
    } catch {
      // response had no JSON body
    }
    throw new Error(message)
  }

  if (res.status === 204) return null
  return res.json()
}

export const api = {
  health: () => request("/api/health"),

  getLiveReadings: () => request("/api/readings/live"),
  getHistory: (granularity = "hourly", limit = 24) =>
    request(`/api/readings/history?granularity=${granularity}&limit=${limit}`),

  getPredictedBill: () => request("/api/predict/bill"),

  getAppliances: () => request("/api/appliances"),
  createAppliance: (data) =>
    request("/api/appliances", { method: "POST", body: JSON.stringify(data) }),
  updateAppliance: (id, data) =>
    request(`/api/appliances/${id}`, { method: "PUT", body: JSON.stringify(data) }),
  toggleAppliance: (id) => request(`/api/appliances/${id}/toggle`, { method: "PATCH" }),
  deleteAppliance: (id) => request(`/api/appliances/${id}`, { method: "DELETE" }),

  getLoadSheddingRecommendation: (targetKw) =>
    request(`/api/loadshedding/recommend?target_kw=${targetKw}`),
}
