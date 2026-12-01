import { createRouter, createWebHistory } from 'vue-router'
import ForumView from '../views/ForumView.vue'
import PostDetailView from '../views/PostDetailView.vue'
import StatusView from '../views/StatusView.vue'
import NotFoundView from '../views/NotFoundView.vue'

export default createRouter({
  // 使用普通网址；部署时需要让 Nginx 对页面路由回退到 index.html。
  history: createWebHistory(),
  routes: [
    { path: '/', name: 'home', component: ForumView },
    { path: '/boards/:slug', name: 'board', component: ForumView },
    { path: '/posts/:id(\\d+)', name: 'post', component: PostDetailView },
    { path: '/status', name: 'status', component: StatusView },
    // 兜底路由必须放在具体页面之后，统一展示不存在的页面。
    { path: '/:pathMatch(.*)*', name: 'not-found', component: NotFoundView },
  ],
  // 翻页滚动到内容开头；浏览器后退时优先恢复之前的滚动位置。
  scrollBehavior: (_to, _from, savedPosition) => savedPosition || { top: 0 },
})
