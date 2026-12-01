import axios from 'axios'
import { Message } from '@arco-design/web-vue'
import { tokenSession } from '../auth/session'
import { installAuthTransport } from '../auth/transport'

// 统一接口前缀和超时；开发期由 Vite 代理，生产期由 Nginx 代理。
const api = axios.create({
  baseURL: '/api/',
  timeout: 10000,
  headers: { Accept: 'application/json' },
})

// 独立刷新实例杜绝递归；跳转由 main 注入，避免客户端和 Router 互相引用。
const refreshApi = axios.create({ baseURL: '/api/', timeout: 10000 })
let handleExpired = () => {}
export const authTransport = installAuthTransport(api, refreshApi, tokenSession, {
  origin: window.location.origin,
  onExpired: () => handleExpired(),
})
export function setAuthExpiredHandler(handler) { handleExpired = handler }

api.interceptors.response.use(
  (response) => response,
  (error) => {
    // 路由切换引发的主动取消不属于请求故障，不弹提示也不重写错误信息。
    if (axios.isCancel(error)) return Promise.reject(error)
    // 把网络故障和 HTTP 错误转换成可读提示，页面仍可按状态码做针对性处理。
    const status = error.response?.status
    if (error.code === 'ECONNABORTED') {
      error.message = '请求超时，请稍后重试。'
    } else if (!error.response) {
      error.message = '无法连接服务，请确认前端和后端服务均已启动。'
    } else if (status === 404) {
      error.message = '未找到请求的内容或页码（404），请检查地址。'
    } else if (status >= 500) {
      error.message = `服务暂时不可用（${status}），请检查后端是否正常运行。`
    } else {
      error.message =
        typeof error.response.data?.detail === 'string'
          ? error.response.data.detail
          : `请求失败（${status}），请检查输入后重试。`
    }
    // 多个请求同时失败时复用同一条消息；预期的 400/404 由页面就地解释。
    if (!error.config?.quiet && status !== 400 && status !== 404 && status !== 401) {
      Message.error({ id: 'api-error', content: error.message })
    }
    // 保留原始 response.data，后续登录、发帖表单需要逐字段回显校验错误。
    return Promise.reject(error)
  },
)

export default api
