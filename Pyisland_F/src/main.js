import { createApp } from 'vue'
import { createPinia } from 'pinia'
import { Alert, Avatar, Breadcrumb, Button, Card, Empty, List, Pagination, Spin, Tag } from '@arco-design/web-vue'
import '@arco-design/web-vue/dist/arco.css'
import './style.css'
import App from './App.vue'
import router from './router'

// Pinia 管理跨页面状态，Router 切换页面；Arco 组件按需注册，减少打包体积。
createApp(App)
  .use(createPinia())
  .use(router)
  .use(Alert)
  .use(Avatar)
  .use(Breadcrumb)
  .use(Button)
  .use(Card)
  .use(Empty)
  .use(List)
  .use(Pagination)
  .use(Spin)
  .use(Tag)
  // Vue 将根组件挂载到 index.html 中的 #app 容器。
  .mount('#app')
