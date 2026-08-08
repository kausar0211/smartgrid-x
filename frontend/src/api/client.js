import axios from 'axios'

// Base axios instance — all requests go through here
const api = axios.create({
  baseURL: 'http://127.0.0.1:8000',
  timeout: 60000, // 60s — copilot needs time to generate
  headers: {
    'Content-Type': 'application/json',
  },
})

// ── Health ───────────────────────────────────────────
export const fetchHealth = async () => {
  const { data } = await api.get('/api/health')
  return data
}

// ── Forecast ─────────────────────────────────────────
export const fetchForecast = async (params) => {
  const { data } = await api.post('/api/forecast', params)
  return data
}

// ── Simulate ─────────────────────────────────────────
export const fetchSimulation = async (params) => {
  const { data } = await api.post('/api/simulate', params)
  return data
}

// ── Explain ──────────────────────────────────────────
export const fetchExplanation = async (modelType) => {
  const { data } = await api.get(`/api/explain/${modelType}`)
  return data
}

// ── History ──────────────────────────────────────────
export const fetchHistory = async (limit = 5) => {
  const { data } = await api.get(`/api/history?limit=${limit}`)
  return data
}

// ── Copilot ──────────────────────────────────────────
export const fetchCopilot = async (params) => {
  const { data } = await api.post('/api/copilot', params)
  return data
}

export default api