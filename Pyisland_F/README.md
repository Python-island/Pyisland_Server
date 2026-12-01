# Pyisland 前端

Vue 3 + Vite，使用 JavaScript、Vue Router、Pinia、axios 与 Arco Design Vue。

main.js 按需全局注册 Arco 的 Alert、Button、Card 和 Tag，模板使用 a-alert、a-button、a-card、a-tag；后续使用其他组件时在这里补充注册。组件样式统一加载 arco.css，主题色在 style.css 中通过 Arco 的 RGB 色阶变量设置。

此次组件库更换仅作用于 Vue 论坛前端；Django Admin 继续使用 Django 自带的管理页面。

在本目录运行 `npm.cmd ci` 安装依赖，`npm.cmd run dev` 启动本地联调，`npm.cmd run build` 构建。

切换或升级组件库后，如果开发页面出现依赖文件 504，请先停止旧的 Vite，再运行 `npm.cmd run dev -- --force` 重建依赖缓存。在 Windows 上运行中的 Vite 还可能占用构建工具文件，安装依赖前应先停止它。

开发地址为 http://127.0.0.1:5173，`/api` 代理至 http://127.0.0.1:8000。完整启动说明和数据库迁移注意事项见根目录 README.md。
