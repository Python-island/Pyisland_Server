import { createTokenSession } from './tokenSession'

// 教学阶段使用 localStorage；上线前需结合 CSRF 设计评估 HttpOnly Cookie。
let storage
try { storage = window.localStorage } catch { /* 隐私模式可能禁用本地存储。 */ }
export const tokenSession = createTokenSession(storage)
