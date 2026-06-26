import request from './index'

export const articleApi = {
  list: (params) => request.get('/articles', { params }),
  get: (id) => request.get(`/articles/${id}`),
  create: (data) => request.post('/articles', data),
  update: (id, data) => request.put(`/articles/${id}`, data),
  delete: (id) => request.delete(`/articles/${id}`),
}
