import request from './index'

export const advisorApi = {
  getRiskQuestions: () => request.get('/advisor/risk-questions'),
  submitRiskAssessment: (data) => request.post('/advisor/risk-assessment', data),
  getRiskProfile: () => request.get('/advisor/risk-profile'),
  recommend: (data) => request.post('/advisor/recommend', data),
  chat: (data) => request.post('/advisor/chat', data),
  portfolioCheck: () => request.post('/advisor/portfolio-check'),
  history: (params) => request.get('/advisor/history', { params }),
}
