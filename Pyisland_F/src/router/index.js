import { createRouter, createWebHistory } from 'vue-router'
import HomeView from '../views/HomeView.vue'
import NotFoundView from '../views/NotFoundView.vue'

export default createRouter({
  // 使用普通网址；部署时需要让 Nginx 对页面路由回退到 index.html。
  history: createWebHistory(),
  routes: [
    { path: '/', name: 'home', component: HomeView },
    // 兜底路由必须放在具体页面之后，统一展示不存在的页面。
    { path: '/:pathMatch(.*)*', name: 'not-found', component: NotFoundView },
  ],
})
