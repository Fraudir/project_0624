import request from './index'

export const portfolioApi = {
  list: () => request.get('/portfolios'),
  create: (data) => request.post('/portfolios', data),
  update: (id, data) => request.put(`/portfolios/${id}`, data),
  delete: (id) => request.delete(`/portfolios/${id}`),
}

export const transactionApi = {
  list: (params) => request.get('/transactions', { params }),
  create: (data) => request.post('/transactions', data),
}
