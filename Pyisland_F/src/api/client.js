import axios from 'axios'

// 统一接口前缀和超时；开发期由 Vite 代理，生产期由 Nginx 代理。
const api = axios.create({
  baseURL: '/api/',
  timeout: 10000,
  headers: { Accept: 'application/json' },
})

api.interceptors.response.use(
  (response) => response,
  (error) => {
    // 把网络故障和 HTTP 错误转换成可读提示，页面仍可按状态码做针对性处理。
    const status = error.response?.status
    if (error.code === 'ECONNABORTED') {
      error.message = '请求超时，请稍后重试。'
    } else if (!error.response) {
      error.message = '无法连接服务，请确认前端和后端服务均已启动。'
    } else if (status === 404) {
      error.message = '请求的接口不存在（404），请检查地址。'
    } else if (status >= 500) {
      error.message = `服务暂时不可用（${status}），请检查后端是否正常运行。`
    } else {
      error.message =
        typeof error.response.data?.detail === 'string'
          ? error.response.data.detail
          : `请求失败（${status}），请检查输入后重试。`
    }
    // 保留原始 response.data，后续登录、发帖表单需要逐字段回显校验错误。
    return Promise.reject(error)
  },
)

export default api
