import vue from '@vitejs/plugin-vue'
import { defineConfig } from 'vite'

// 开发服务固定本机地址和端口，端口被占用时明确报错，避免联调地址悄悄变化。
export default defineConfig({
  plugins: [vue()],
  server: {
    host: '127.0.0.1',
    port: 5173,
    strictPort: true,
    // 保留 /api 路径转发到 Django，让页面始终通过同源地址请求接口。
    proxy: {
      '/api': {
        // 隔离联调时可指定另一个本地后端，默认仍使用日常开发服务。
        target: process.env.API_PROXY_TARGET || 'http://127.0.0.1:8000',
        // 将请求 Host 改为代理目标，匹配 Django 的本地 ALLOWED_HOSTS 配置。
        changeOrigin: true,
      },
    },
  },
})
