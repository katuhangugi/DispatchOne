import { api } from './client'

export const commissionApi = {
  getRules: () => api.get('/api/v1/commission/rules'),
  getLedger: () => api.get('/api/v1/commission/ledger'),
  getSettlements: () => api.get('/api/v1/commission/settlements'),
  auditSettlement: (id, action) => api.post(`/api/v1/commission/settlements/${id}/audit`, { action })
}

export const systemApi = {
  getUsers: () => api.get('/api/v1/system/users'),
  createUser: (user) => api.post('/api/v1/system/users', user),
  updateUser: (id, data) => api.put(`/api/v1/system/users/${id}`, data),
  updateUserRole: (id, role) => api.put(`/api/v1/system/users/${id}`, { role }),
  deleteUser: (id) => api.delete(`/api/v1/system/users/${id}`),
  getRoles: () => api.get('/api/v1/system/roles'),
  getAuditLogs: () => api.get('/api/v1/system/audit-logs'),
  getLeaderboard: () => api.get('/api/v1/stats/leaderboard'),
  getCockpitKpis: () => api.get('/api/v1/stats/cockpit')
}
