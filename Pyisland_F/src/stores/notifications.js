// 未读通知数在导航栏和通知页共享；轮询失败保持上一次数值，不打扰阅读。
import { ref } from 'vue'
import { defineStore } from 'pinia'
import { getUnreadNotificationCount } from '../api/forum'
import { useAuthStore } from './auth'

export const useNotificationStore = defineStore('notifications', () => {
  const unread = ref(0)

  async function refresh() {
    const auth = useAuthStore()
    if (!auth.isLoggedIn) {
      unread.value = 0
      return
    }
    try {
      unread.value = (await getUnreadNotificationCount()).count
    } catch {
      // 轮询失败不覆盖已有未读数，下一次轮询会自动重试。
    }
  }

  function setCount(count) {
    unread.value = Math.max(0, Number(count) || 0)
  }

  return { unread, refresh, setCount }
})
