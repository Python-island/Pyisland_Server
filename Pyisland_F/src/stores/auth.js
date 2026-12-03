import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import api, { authTransport } from '../api/client'
import { tokenSession } from '../auth/session'

// 令牌管理和用户资料分开：公开作者不含邮箱，本人资料只在认证后读取。
export const useAuthStore = defineStore('auth', () => {
  const user = ref(null)
  const hasSession = ref(Boolean(tokenSession.snapshot().tokens))
  const busy = ref(false)
  let operation = 0
  let pendingMe = null
  tokenSession.subscribe(({ tokens }) => {
    hasSession.value = Boolean(tokens)
    if (!tokens) user.value = null
  })
  const isLoggedIn = computed(() => hasSession.value && Boolean(user.value))

  async function ensureUser() {
    const snapshot = tokenSession.snapshot()
    if (!snapshot.tokens) return null
    if (user.value) return user.value
    if (pendingMe?.generation === snapshot.generation) return pendingMe.promise
    const entry = { generation: snapshot.generation }
    entry.promise = api.get('auth/me/', { quiet: true }).then(({ data }) => {
      if (tokenSession.snapshot().generation === entry.generation) user.value = data
      return user.value
    }).finally(() => { if (pendingMe === entry) pendingMe = null })
    pendingMe = entry
    return entry.promise
  }

  async function login(credentials) {
    const current = ++operation
    user.value = null
    const { data } = await api.post('auth/login/', credentials, { skipAuth: true, quiet: true })
    if (current !== operation) return null
    tokenSession.replace(data)
    return ensureUser()
  }

  async function register(fields) {
    // 注册只创建普通账号，随后走正常登录接口取得令牌，不持久化表单密码。
    const { data } = await api.post('auth/register/', fields, { skipAuth: true, quiet: true })
    return data
  }

  async function logout() {
    const current = ++operation
    busy.value = true
    try {
      try { await authTransport.waitForRefresh() } catch { /* 刷新失败已清理本地状态。 */ }
      if (current !== operation) return
      const refresh = tokenSession.snapshot().tokens?.refresh
      tokenSession.replace(null)
      if (refresh) await api.post('auth/logout/', { refresh }, { skipAuth: true, quiet: true })
    } finally { busy.value = false }
  }

  async function updateProfile(payload) {
    // 资料与头像走同一 PATCH 接口；头像用 FormData，成功响应就是最新本人资料。
    const { data } = await api.patch('auth/me/', payload, { quiet: true })
    user.value = data
    return data
  }

  return { user, hasSession, isLoggedIn, busy, login, register, logout, ensureUser, updateProfile }
})
