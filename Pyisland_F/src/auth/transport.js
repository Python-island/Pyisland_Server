// 安装可独立测试的 JWT 拦截器；不引用 Pinia、Router 或 UI，避免循环依赖。
export function installAuthTransport(api, refreshApi, session, { origin, onExpired = () => {} }) {
  let pendingRefresh = null

  function isOwnApi(config) {
    try {
      const target = new URL(api.getUri(config), origin)
      return target.origin === origin && target.pathname.startsWith('/api/')
    } catch { return false }
  }

  function expire(snapshot) {
    // 旧请求失败不能清掉后来重新登录的会话。
    if (session.snapshot().version === snapshot.version) {
      session.replace(null)
      onExpired()
    }
  }

  function refresh() {
    const snapshot = session.snapshot()
    if (pendingRefresh?.token === snapshot.tokens?.refresh) return pendingRefresh.promise
    if (!snapshot.tokens) return Promise.reject(new Error('请先登录。'))
    const entry = { token: snapshot.tokens.refresh }
    entry.promise = (async () => {
      try {
        // 使用无认证拦截器的实例，刷新失败不会再次刷新自身。
        const { data } = await refreshApi.post('auth/refresh/', { refresh: entry.token })
        if (session.snapshot().version !== snapshot.version) {
          throw new Error('登录状态已改变，请重新操作。')
        }
        session.replace(data, { rotation: true })
        return data.access
      } catch (error) {
        expire(snapshot)
        throw error
      } finally {
        if (pendingRefresh === entry) pendingRefresh = null
      }
    })()
    pendingRefresh = entry
    return entry.promise
  }

  api.interceptors.request.use((config) => {
    if (!config.skipAuth && isOwnApi(config)) {
      const { tokens } = session.snapshot()
      config._usedAccess = tokens?.access
      if (tokens) config.headers.set('Authorization', `Bearer ${tokens.access}`)
      else config.headers.delete('Authorization')
    }
    return config
  })

  api.interceptors.response.use((response) => response, async (error) => {
    const config = error.config
    if (error.response?.status !== 401 || !config || config.skipAuth || !isOwnApi(config)) throw error
    const snapshot = session.snapshot()
    if (!snapshot.tokens) throw error
    if (config._authRetried) {
      if (config._usedAccess === snapshot.tokens.access) expire(snapshot)
      throw error
    }
    config._authRetried = true
    // 较晚返回的旧 401 直接使用已经轮换的新 access，无须再次消耗 refresh。
    if (config._usedAccess === snapshot.tokens.access) await refresh()
    return api.request(config)
  })

  return {
    // 退出先等待已有刷新，再撤销最新 refresh，避免撤销被轮换的旧值。
    waitForRefresh: () => pendingRefresh?.promise || Promise.resolve(),
  }
}
