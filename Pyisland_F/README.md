# Pyisland 前端

Vue 3 + Vite，使用 JavaScript、Vue Router、Pinia、axios 与 Arco Design Vue。

main.js 按需全局注册 Arco 的 Alert、Avatar、Breadcrumb、Button、Card、Empty、List、Pagination、Spin 和 Tag。Breadcrumb、List 会一起注册各自的子项组件；后续使用其他组件时在入口补充注册。组件样式统一加载 arco.css，主题色在 style.css 中通过 Arco 的 RGB 色阶变量设置。

Arco 仅用于 Vue 论坛前端；Django Admin 通过独立的 Unfold 主题展示，两者不共用组件或构建流程。

在本目录运行 `npm.cmd ci` 安装依赖，`npm.cmd run dev` 启动本地联调，`npm.cmd run build` 构建。

切换或升级组件库后，如果开发页面出现依赖文件 504，请先停止旧的 Vite，再运行 `npm.cmd run dev -- --force` 重建依赖缓存。在 Windows 上运行中的 Vite 还可能占用构建工具文件，安装依赖前应先停止它。

开发地址为 http://127.0.0.1:5173，`/api` 代理至 http://127.0.0.1:8000。完整启动说明和数据库迁移注意事项见根目录 README.md。

页面说明：

- ForumView 复用于首页和板块页，BoardSidebar 独立加载板块分页，PostList 只负责帖子摘要展示。
- PostDetailView 分开加载正文与评论，评论请求失败时正文仍可阅读；正文和评论均使用安全插值，保留换行。
- StatusView 保留工程初期的健康检查，入口在页脚“服务状态”。
- api/forum.js 封装业务请求，useAsyncResource 管理加载、错误、重试和路由切换时的 AbortController 取消。
- 主列表 `page`、评论 `comments_page`、板块导航 `boards_page` 通过网址驱动；默认页长 10，`page_size` 可在 1～50 间调整。
- axios 统一生成中文错误，网络和服务错误使用去重 Message 提示；400/404 由各页面就地解释，不重复弹出错误。
