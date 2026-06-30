import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  headers: { 'Content-Type': 'application/json' },
})

// ── Request interceptor — attach JWT token ─────────────────────────────────
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('access_token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

// ── Response interceptor — auto-refresh on 401 ────────────────────────────
api.interceptors.response.use(
  (res) => res,
  async (error) => {
    const original = error.config
    if (error.response?.status === 401 && !original._retry) {
      original._retry = true
      const refresh = localStorage.getItem('refresh_token')
      if (refresh) {
        try {
          const { data } = await axios.post('/api/auth/refresh/', { refresh })
          localStorage.setItem('access_token', data.access)
          original.headers.Authorization = `Bearer ${data.access}`
          return api(original)
        } catch {
          localStorage.clear()
          window.location.href = '/login'
        }
      }
    }
    return Promise.reject(error)
  }
)

export default api

// ── Auth ───────────────────────────────────────────────────────────────────
export const authApi = {
  register: (data: { username: string; email: string; password: string; password_confirm: string }) =>
    api.post('/auth/register/', data),
  login: (data: { email: string; password: string }) =>
    api.post('/auth/login/', data),
  me: () => api.get('/auth/me/'),
}

// ── Resume ─────────────────────────────────────────────────────────────────
export const resumeApi = {
  upload: (file: File) => {
    const fd = new FormData()
    fd.append('file', file)
    return api.post('/resume/upload/', fd, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },
  get: () => api.get('/resume/'),
  addProject: (data: { title: string; tech_stack: string[]; start_date: string; end_date: string; github_url?: string; bullets: string[] }) =>
    api.post('/resume/projects/', data),
  updateProject: (id: number, data: { title?: string; tech_stack?: string[]; start_date?: string; end_date?: string; github_url?: string; bullets?: string[] }) =>
    api.put(`/resume/projects/${id}/`, data),
  deleteProject: (id: number) =>
    api.delete(`/resume/projects/${id}/`),
}

// ── Job Description ────────────────────────────────────────────────────────
export const jdApi = {
  analyze: (text: string, company_name = '') =>
    api.post('/jd/analyze/', { text, company_name }),
  list: () => api.get('/jd/'),
}

// ── Generate ───────────────────────────────────────────────────────────────
export const generateApi = {
  generate: (jd_id: number) => api.post('/generate/', { jd_id }),
  get: (id: number) => api.get(`/generate/${id}/`),
  ollamaStatus: () => api.get('/generate/ollama/'),
}

// ── Analytics ──────────────────────────────────────────────────────────────
export const analyticsApi = {
  ats: (id: number) => api.get(`/analytics/${id}/`),
}

// ── History ────────────────────────────────────────────────────────────────
export const historyApi = {
  list: () => api.get('/history/'),
  delete: (id: number) => api.delete(`/history/${id}/`),
}

// ── Downloads ──────────────────────────────────────────────────────────────
export const downloadApi = {
  docx: (id: number) => `/api/output/${id}/download/docx/`,
  pdf: (id: number) => `/api/output/${id}/download/pdf/`,
}
