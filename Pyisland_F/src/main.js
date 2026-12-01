import { createApp } from 'vue'
import { createPinia } from 'pinia'
import { ElAlert, ElButton, ElCard, ElTag } from 'element-plus'
import 'element-plus/dist/index.css'
import './style.css'
import App from './App.vue'
import router from './router'

// Pinia 管理跨页面状态，Router 切换页面；UI 组件按需注册，减少打包体积。
createApp(App)
  .use(createPinia())
  .use(router)
  .use(ElAlert)
  .use(ElButton)
  .use(ElCard)
  .use(ElTag)
  // Vue 将根组件挂载到 index.html 中的 #app 容器。
  .mount('#app')
