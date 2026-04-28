import axios from 'axios'

const apiTimeoutMs = Number(import.meta.env.VITE_API_TIMEOUT_MS || 300000)

const api = axios.create({
  baseURL: '/api',
  timeout: Number.isFinite(apiTimeoutMs) ? apiTimeoutMs : 120000,
})

// 请求拦截器
api.interceptors.request.use(
  config => {
    return config
  },
  error => {
    return Promise.reject(error)
  }
)

// 响应拦截器
api.interceptors.response.use(
  response => {
    return response.data
  },
  error => {
    const message = error.code === 'ECONNABORTED'
      ? `处理时间超过 ${Math.round(apiTimeoutMs / 1000)} 秒，请稍后重试或查看后端日志确认任务是否仍在执行。`
      : error.response?.data?.detail || error.message || '请求失败'
    return Promise.reject(new Error(message))
  }
)

// Agent 相关 API
export const getAgents = () => api.get('/agents/')

export const getAgentDetail = (agentId) => api.get(`/agents/${agentId}`)

export const reloadAgent = (agentId) => api.post(`/agents/${agentId}/reload`)

// 聊天相关 API
export const sendMessage = (data) => api.post('/chat/send', data)

export const getSessionHistory = (sessionId) => api.get(`/chat/session/${sessionId}/history`)

export const deleteSession = (sessionId) => api.delete(`/chat/session/${sessionId}`)

// 文件相关 API
export const uploadFile = (file, agentId, sessionId) => {
  const formData = new FormData()
  formData.append('file', file)

  return api.post('/files/upload', formData, {
    params: { agent_id: agentId, session_id: sessionId },
    headers: { 'Content-Type': 'multipart/form-data' },
  })
}

export const downloadFile = (fileName) => {
  return `/api/files/download/${fileName}`
}

export default api
