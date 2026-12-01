# Pyisland 前端

Vue 3 + Vite，使用 JavaScript、Vue Router、Pinia、axios 与 Element Plus。

main.js 按需全局注册 ElAlert、ElButton、ElCard 和 ElTag，后续使用其他 Element Plus 组件时在这里补充注册。

在本目录运行 `npm.cmd ci` 安装依赖，`npm.cmd run dev` 启动本地联调，`npm.cmd run build` 构建。

开发地址为 http://127.0.0.1:5173，`/api` 代理至 http://127.0.0.1:8000。完整启动说明和数据库迁移注意事项见根目录 README.md。
