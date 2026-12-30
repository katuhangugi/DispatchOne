import { api } from './client'

export const dispatchApi = {
  getPendingTasks: () => api.get('/api/v1/dispatch-pool/tasks?status=PENDING'),
  getAllTasks: () => api.get('/api/v1/dispatch-pool/tasks'),
  executeDispatch: (taskIds) => api.post('/api/v1/dispatch-pool/execute', { task_ids: taskIds }),
  deleteTask: (taskId) => api.delete(`/api/v1/dispatch-pool/tasks/${taskId}`),
  batchDeleteTasks: (taskIds) => api.post('/api/v1/dispatch-pool/tasks/batch-delete', { task_ids: taskIds }),
  importExcelTasks: (tasks) => api.post('/api/v1/dispatch-pool/import-excel', { tasks }),
  getStrategyRules: () => api.get('/api/v1/strategy/rules'),
  saveStrategyRules: (rules) => api.post('/api/v1/strategy/rules', rules),
  createManualOrder: (order) => api.post('/api/v1/orders/manual', order),
  importOrderFile: (formData) => api.post('/api/v1/orders/import-excel', formData)
}
