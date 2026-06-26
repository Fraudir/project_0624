import request from './index'

export const fundApi = {
  list: (params = {}) => request.get('/funds', { params }),
  get: (id) => request.get(`/funds/${id}`),
  create: (data) => request.post('/funds', data),
  update: (id, data) => request.put(`/funds/${id}`, data),
  delete: (id) => request.delete(`/funds/${id}`),
}

export const productApi = {
  list: (params = {}) => request.get('/products', { params }),
  get: (id) => request.get(`/products/${id}`),
  create: (data) => request.post('/products', data),
  update: (id, data) => request.put(`/products/${id}`, data),
  delete: (id) => request.delete(`/products/${id}`),
}

export const knowledgeApi = {
  search: (data) => request.post('/knowledge/search', data),
}
