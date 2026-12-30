// API Client Wrapper using Fetch
const API_BASE = ''

export async function request(endpoint, options = {}) {
  const url = `${API_BASE}${endpoint}`
  const token = localStorage.getItem('token')

  const headers = {
    'Content-Type': 'application/json',
    ...(token ? { 'Authorization': `Bearer ${token}` } : {}),
    ...(options.headers || {})
  }

  const config = {
    ...options,
    headers
  }

  if (config.body && typeof config.body === 'object' && !(config.body instanceof FormData)) {
    config.body = JSON.stringify(config.body)
  }

  try {
    const res = await fetch(url, config)
    if (res.status === 401) {
      localStorage.removeItem('token')
      localStorage.removeItem('user')
      if (window.location.pathname !== '/login' && window.location.hash !== '#/login') {
        window.location.href = '/login'
      }
    }
    
    const data = await res.json().catch(() => ({}))
    
    if (!res.ok) {
      const errorMsg = data?.detail || data?.message || `HTTP Error ${res.status}`
      throw new Error(errorMsg)
    }

    return data
  } catch (err) {
    console.error(`[API Error] ${endpoint}:`, err)
    throw err
  }
}

export const api = {
  get: (url, options) => request(url, { ...options, method: 'GET' }),
  post: (url, body, options) => request(url, { ...options, method: 'POST', body }),
  put: (url, body, options) => request(url, { ...options, method: 'PUT', body }),
  delete: (url, options) => request(url, { ...options, method: 'DELETE' }),
}

export default api
