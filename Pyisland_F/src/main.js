import { createApp } from 'vue'
import { createPinia } from 'pinia'
import { Alert, Avatar, Badge, Breadcrumb, Button, Card, Empty, Form, Input, InputTag, List, Message, Modal, Pagination, Select, Spin, Tag, Textarea } from '@arco-design/web-vue'
import '@arco-design/web-vue/dist/arco.css'
import './style.css'
import App from './App.vue'
import router from './router'
import { setAuthExpiredHandler } from './api/client'

// 认证失效统一返回登录页；登录/注册自身失败不会反复跳转。
setAuthExpiredHandler(() => {
  const current = router.currentRoute.value
  // 首次导航尚未完成时由守卫记录目标页，不能把深层链接误改成首页。
  if (!current.matched.length || current.name === 'login' || current.name === 'register') return
  Message.info({ id: 'session-expired', content: '登录已失效，请重新登录。' })
  void router.replace({ name: 'login', query: { redirect: current.fullPath } })
})

// Pinia 管理跨页面状态，Router 切换页面；Arco 组件按需注册，减少打包体积。
createApp(App)
  .use(createPinia())
  .use(router)
  .use(Alert)
  .use(Avatar)
  .use(Badge)
  .use(Breadcrumb)
  .use(Button)
  .use(Card)
  .use(Empty)
  .use(Form)
  .use(Input)
  // InputTag 与 Textarea 一样是独立组件，需要单独注册。
  .use(InputTag)
  .use(List)
  .use(Modal)
  .use(Pagination)
  .use(Select)
  .use(Spin)
  .use(Tag)
  // Textarea 是 Arco 的独立组件，不随 Input 插件注册，需单独安装才能使用 a-textarea。
  .use(Textarea)
  // Vue 将根组件挂载到 index.html 中的 #app 容器。
  .mount('#app')
