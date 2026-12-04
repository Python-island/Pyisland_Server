import { createRouter, createWebHistory } from 'vue-router'
import ForumView from '../views/ForumView.vue'
import PostDetailView from '../views/PostDetailView.vue'
import PostEditView from '../views/PostEditView.vue'
import StatusView from '../views/StatusView.vue'
import NotFoundView from '../views/NotFoundView.vue'
import AuthView from '../views/AuthView.vue'
import AccountView from '../views/AccountView.vue'
import UserProfileView from '../views/UserProfileView.vue'
import FavoritesView from '../views/FavoritesView.vue'
import NotificationsView from '../views/NotificationsView.vue'
import { useAuthStore } from '../stores/auth'
import { safeReturnPath } from '../auth/redirect'

const router = createRouter({
  // 使用普通网址；部署时需要让 Nginx 对页面路由回退到 index.html。
  history: createWebHistory(),
  routes: [
    { path: '/', name: 'home', component: ForumView },
    { path: '/boards/:slug', name: 'board', component: ForumView },
    { path: '/posts/new', name: 'post-create', component: PostEditView, meta: { requiresAuth: true } },
    { path: '/posts/:id(\\d+)/edit', name: 'post-edit', component: PostEditView, meta: { requiresAuth: true } },
    { path: '/posts/:id(\\d+)', name: 'post', component: PostDetailView },
    { path: '/users/:id(\\d+)', name: 'user', component: UserProfileView },
    { path: '/favorites', name: 'favorites', component: FavoritesView, meta: { requiresAuth: true } },
    { path: '/notifications', name: 'notifications', component: NotificationsView, meta: { requiresAuth: true } },
    { path: '/status', name: 'status', component: StatusView },
    { path: '/login', name: 'login', component: AuthView, meta: { guestOnly: true } },
    { path: '/register', name: 'register', component: AuthView, meta: { guestOnly: true } },
    { path: '/account', name: 'account', component: AccountView, meta: { requiresAuth: true } },
    // 兜底路由必须放在具体页面之后，统一展示不存在的页面。
    { path: '/:pathMatch(.*)*', name: 'not-found', component: NotFoundView },
  ],
  // 翻页滚动到内容开头；浏览器后退时优先恢复之前的滚动位置。
  scrollBehavior: (_to, _from, savedPosition) => savedPosition || { top: 0 },
})

router.beforeEach(async (to) => {
  const auth = useAuthStore()
  // 有持久化令牌时先读取本人资料；过期 access 的刷新由请求层统一处理。
  try { await auth.ensureUser() } catch {
    // 刷新失败会清理令牌；首次打开站点也保留正在访问的回跳目标。
    if (!auth.hasSession && !to.meta.guestOnly) return { name: 'login', query: { redirect: to.fullPath } }
  }
  if (to.meta.requiresAuth && !auth.isLoggedIn) {
    return { name: 'login', query: { redirect: to.fullPath } }
  }
  if (to.meta.guestOnly && auth.isLoggedIn) return safeReturnPath(to.query.redirect)
})

export default router
