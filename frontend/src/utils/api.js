import axios from 'axios'

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000'

const api = axios.create({
  baseURL: API_BASE,
  headers: { 'Content-Type': 'application/json' },
  timeout: 120000,
})

// Attach token to every request
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

// Handle 401 globally (except when already attempting to log in)
api.interceptors.response.use(
  (res) => res,
  (err) => {
    const isLoginRequest = err.config?.url?.includes('/api/auth/login')
    if (err.response?.status === 401 && !isLoginRequest) {
      localStorage.removeItem('token')
      localStorage.removeItem('user')
      if (typeof window !== 'undefined' && window.location.pathname !== '/login') {
        window.location.href = '/login'
      }
    }
    return Promise.reject(err)
  }
)

export default api

// ─── Auth ──────────────────────────────────────────────────────────────────
export const authAPI = {
  register: (data) => api.post('/api/auth/register', data),
  login: (email, password) => {
    const params = new URLSearchParams()
    params.append('username', (email || '').trim())
    params.append('password', password || '')
    return api.post('/api/auth/login', params, {
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' }
    })
  },
  me: () => api.get('/api/auth/me'),
  saveApiKey: (provider, key) => api.post('/api/auth/api-keys', { provider, api_key: key }),
  listApiKeys: () => api.get('/api/auth/api-keys'),
  deleteApiKey: (provider) => api.delete(`/api/auth/api-keys/${provider}`),
}

// ─── Files ─────────────────────────────────────────────────────────────────
export const filesAPI = {
  upload: (file, onProgress) => {
    const form = new FormData()
    form.append('file', file)
    return api.post('/api/files/upload', form, {
      headers: { 'Content-Type': 'multipart/form-data' },
      onUploadProgress: (e) => onProgress && onProgress(Math.round((e.loaded * 100) / e.total)),
    })
  },
  list: () => api.get('/api/files/'),
  get: (id) => api.get(`/api/files/${id}`),
  delete: (id) => api.delete(`/api/files/${id}`),
}

// ─── Analytics ─────────────────────────────────────────────────────────────
export const analyticsAPI = {
  dashboard: (fileId) => api.get(`/api/analytics/dashboard/${fileId}`),
  kpis: (fileId) => api.get(`/api/analytics/kpis/${fileId}`),
  chart: (fileId, xCol, yCol, type = 'line') =>
    api.get(`/api/analytics/chart/${fileId}`, { params: { x_col: xCol, y_col: yCol, chart_type: type } }),
}

// ─── Forecasting ───────────────────────────────────────────────────────────
export const forecastAPI = {
  run: (data) => api.post('/api/forecast/run', data),
  history: () => api.get('/api/forecast/history'),
  get: (id) => api.get(`/api/forecast/${id}`),
}

// ─── Sentiment ─────────────────────────────────────────────────────────────
export const sentimentAPI = {
  run: (data) => api.post('/api/sentiment/run', data),
  analyzeText: (text) => api.post('/api/sentiment/analyze-text', null, { params: { text } }),
  history: () => api.get('/api/sentiment/history'),
}

// ─── Anomaly ───────────────────────────────────────────────────────────────
export const anomalyAPI = {
  run: (data) => api.post('/api/anomaly/run', data),
  history: () => api.get('/api/anomaly/history'),
  get: (id) => api.get(`/api/anomaly/${id}`),
}

// ─── RAG ───────────────────────────────────────────────────────────────────
export const ragAPI = {
  ingest: (fileId) => api.post('/api/rag/ingest', { file_id: fileId }),
  chat: (data) => api.post('/api/rag/chat', data),
  sessions: () => api.get('/api/rag/sessions'),
  messages: (sessionId) => api.get(`/api/rag/sessions/${sessionId}/messages`),
  deleteSession: (sessionId) => api.delete(`/api/rag/sessions/${sessionId}`),
}

// ─── Agents ────────────────────────────────────────────────────────────────
export const agentsAPI = {
  analyze: (data) => api.post('/api/agents/analyze', data),
}

// ─── Reports ───────────────────────────────────────────────────────────────
export const reportsAPI = {
  pdf: (data) => api.post('/api/reports/pdf', data, { responseType: 'blob' }),
  pptx: (data) => api.post('/api/reports/pptx', data, { responseType: 'blob' }),
  history: () => api.get('/api/reports/history'),
  download: (id) => api.get(`/api/reports/download/${id}`, { responseType: 'blob' }),
}
