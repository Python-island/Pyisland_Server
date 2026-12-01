// 独立于页面的令牌容器，便于测试刷新竞争；这里只保存令牌，不保存密码。
export function createTokenSession(storage, key = 'pyisland.auth') {
  let tokens = null
  let version = 0
  let generation = 0
  const listeners = new Set()
  const valid = (value) => value && typeof value.access === 'string' && value.access.length > 0
    && typeof value.refresh === 'string' && value.refresh.length > 0
  try {
    const saved = JSON.parse(storage?.getItem(key) || 'null')
    if (valid(saved)) tokens = { access: saved.access, refresh: saved.refresh }
    else storage?.removeItem(key)
  } catch {
    // 禁用存储或损坏数据都不能阻止页面启动，也不在日志中输出令牌。
    try { storage?.removeItem(key) } catch { /* 浏览器禁止存储时退回内存。 */ }
  }

  return {
    snapshot: () => ({ tokens: tokens && { ...tokens }, version, generation }),
    replace(value, { rotation = false } = {}) {
      if (value !== null && !valid(value)) throw new Error('服务返回的登录令牌不完整。')
      tokens = value && { access: value.access, refresh: value.refresh }
      version += 1
      // 轮换属于同一次登录；重新登录或退出才更换会话代数。
      if (!rotation) generation += 1
      try {
        if (tokens) storage?.setItem(key, JSON.stringify(tokens))
        else storage?.removeItem(key)
      } catch { /* 本地存储不可用时仍允许本次会话使用内存令牌。 */ }
      for (const listener of listeners) listener(this.snapshot())
    },
    subscribe(listener) {
      listeners.add(listener)
      return () => listeners.delete(listener)
    },
  }
}
