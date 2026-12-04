<script setup>
import { onMounted, onUnmounted, watch } from 'vue'
import { RouterLink, RouterView, useRouter } from 'vue-router'
import { Message } from '@arco-design/web-vue'
import { IconCompass, IconNotification } from '@arco-design/web-vue/es/icon'
import { useAuthStore } from './stores/auth'
import { useNotificationStore } from './stores/notifications'
import UserAvatar from './components/UserAvatar.vue'

const auth = useAuthStore()
const notifications = useNotificationStore()
const router = useRouter()
let notificationTimer

// 原型阶段用 60 秒轮询未读数；登录状态变化时立即刷新，退出时清零。
onMounted(() => {
  notifications.refresh()
  notificationTimer = setInterval(() => notifications.refresh(), 60000)
})
onUnmounted(() => clearInterval(notificationTimer))
watch(() => auth.isLoggedIn, () => notifications.refresh())
async function logout() {
  try { await auth.logout() }
  catch { Message.warning('本机已退出，但服务端撤销失败，原令牌将按有效期过期。') }
  // 退出后受保护页面不再保留，公开页面维持当前阅读位置。
  if (router.currentRoute.value.meta.requiresAuth) await router.replace('/')
}
</script>

<template>
  <!-- 全站公共布局；具体页面由 RouterView 根据地址切换。 -->
  <header class="site-header">
    <div class="header-inner">
      <RouterLink class="brand" to="/" aria-label="Pyisland 论坛首页">
        <span class="brand-symbol" aria-hidden="true">P</span>
        <span>Pyisland <span class="brand-caption">论坛</span></span>
      </RouterLink>
      <nav class="header-nav" aria-label="主导航">
        <RouterLink class="nav-home" to="/" :class="{ 'nav-active': ['home', 'board', 'post'].includes($route.name) }"><IconCompass aria-hidden="true" />社区首页</RouterLink>
        <template v-if="auth.isLoggedIn">
          <RouterLink class="nav-write" :to="{ name: 'post-create' }">写帖子</RouterLink>
          <RouterLink class="nav-favorites" :to="{ name: 'favorites' }">我的收藏</RouterLink>
          <RouterLink class="nav-notifications" :to="{ name: 'notifications' }" aria-label="通知">
            <a-badge :count="notifications.unread" :max-count="99">
              <span class="notification-bell"><IconNotification aria-hidden="true" /></span>
            </a-badge>
          </RouterLink>
          <RouterLink class="nav-account" to="/account">
            <UserAvatar :user="auth.user" :size="28" />
            <span>{{ auth.user.username }}</span>
          </RouterLink>
          <a-button size="small" :loading="auth.busy" @click="logout">退出</a-button>
        </template>
        <template v-else>
          <RouterLink :to="{ name: 'login' }">登录</RouterLink>
          <RouterLink class="nav-register" :to="{ name: 'register' }">注册</RouterLink>
        </template>
      </nav>
    </div>
  </header>
  <main class="page-container">
    <!-- 后续的板块、帖子详情等页面复用同一个导航和页脚。 -->
    <RouterView :key="$route.path" />
  </main>
  <footer class="site-footer"><span>Pyisland · 分享知识，连接彼此</span><RouterLink :to="{ name: 'status' }">服务状态</RouterLink></footer>
</template>
