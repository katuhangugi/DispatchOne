import { api } from './client'
import { encryptPayload } from '../utils/crypto'

export const authApi = {
  /**
   * Enterprise Encrypted Login:
   * Encrypts username, password, timestamp and nonce using AES-256-GCM
   * Prevents plaintext leakage across network, proxies and browser inspect tools.
   */
  login: async (credentials) => {
    const encryptedBody = await encryptPayload(credentials)
    return api.post('/api/v1/auth/login', encryptedBody)
  },

  /**
   * Enterprise Encrypted Registration:
   * Encrypts user sensitive profile information using AES-256-GCM
   */
  register: async (userData) => {
    const encryptedBody = await encryptPayload(userData)
    return api.post('/api/v1/auth/register', encryptedBody)
  },

  getMe: () => api.get('/api/v1/auth/me'),
  logout: () => api.post('/api/v1/auth/logout', {}),
  healthCheck: () => api.get('/api/v1/health')
}
