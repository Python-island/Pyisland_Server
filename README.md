# Pyisland BBS

Django 6.1 + Vue 3 + Arco Design Vue 论坛项目，使用 uv 管理后端、npm 管理前端。目前完成阶段 2：核心模型、Django Admin、公开分页只读接口，以及真实板块、帖子和评论的前端展示。

## 环境

- Python 3.13、uv
- Node.js 22.12+ 或 24 LTS、npm
- Windows PowerShell；以下命令从项目根目录执行

## 首次准备

```powershell
uv sync --locked
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
uv run python -c "import secrets; print(secrets.token_urlsafe(50))"
```

将生成的随机值写入 `.env` 的 `SECRET_KEY`。`.env` 只用于本机，不提交 Git；真实进程环境变量优先于 `.env`。`.env.example` 中其余默认值用于本地开发。

```powershell
Set-Location Pyisland_F
npm.cmd ci
```

新机器配置好 `.env` 后，在项目根目录运行：

```powershell
uv run python manage.py migrate
uv run python manage.py seed_demo
```

当前开发机器已经安装依赖、生成本地 `.env`、完成首次迁移并创建演示数据，可以直接启动。

## 启动

终端一，项目根目录：

```powershell
uv run python manage.py runserver 127.0.0.1:8000
```

终端二，项目根目录：

```powershell
Set-Location Pyisland_F
npm.cmd run dev
```

打开 <http://127.0.0.1:5173>。首页从 Django 读取真实板块和帖子，可进入板块筛选、帖子详情及评论列表。页面中的数量、作者和时间来自数据库；Vite 将 `/api` 代理至 Django。

- 页码写入网址，刷新和浏览器前进/后退保留分页位置；失效页码提供回到第一页的入口。
- 页面分别处理加载、空列表和错误状态；切换路由会取消过期请求，避免慢响应覆盖新页面。
- 页脚“服务状态”进入 <http://127.0.0.1:5173/status>，保留原来的健康检查、重试和 404 提示验证功能。
- Vite 固定在 5173，端口占用会明确报错，不会自动换端口。

## 管理后台

在项目根目录交互式创建自己的管理员，用户名和密码由你设置：

```powershell
uv run python manage.py createsuperuser
```

启动 Django 后打开 <http://127.0.0.1:8000/admin/>，使用 Unfold 主题管理用户、用户组、板块、帖子和评论，支持明暗模式切换。用户新增、密码修改和权限继续使用 Django 原有流程，原有管理员账号可直接登录。没有内置管理员账号或固定密码。

Unfold 在 INSTALLED_APPS 中位于 django.contrib.admin 前，业务管理类继承其 ModelAdmin；用户新增、编辑和密码表单也已适配。登录页的中文标题和返回入口由 templates/unfold/helpers 下两个小模板覆盖，认证表单与认证流程仍复用框架。

后台“返回论坛”通过 `FRONTEND_URL` 配置，本地默认指向 Vite 的 5173 端口；生产默认同域根路径，也可在环境中设置完整站点网址。修改主题或升级依赖后重启 Django，必要时强制刷新浏览器缓存。生产部署仍需执行 `uv run python manage.py collectstatic --noinput` 收集主题样式、脚本和字体；不需要为后台安装 Vue 或额外编译 Tailwind。

`seed_demo` 提供 2 个板块、2 篇帖子和 2 条评论。演示作者 `pyisland_demo` 已停用且没有可用密码，不能登录；该命令仅在 `DEBUG=True` 时可用，重复执行不会覆盖已编辑的正文。在 Admin 中新增或修改内容后刷新对应前端页面，即可看到真实数据变化。

## 公开只读接口

| 方法与地址 | 行为 |
| --- | --- |
| `GET /api/boards/` | 板块分页列表，带真实帖子数量。 |
| `GET /api/boards/{slug}/` | 按网址标识读取板块详情。 |
| `GET /api/posts/` | 帖子分页列表，可用 `board=announcements` 按板块标识筛选。 |
| `GET /api/posts/{id}/` | 帖子详情，返回原文与评论总数，不内嵌所有评论。 |
| `GET /api/posts/{id}/comments/` | 当前帖子的评论分页，按创建时间、id 升序展示。 |

列表统一返回 `count/next/previous/results`，默认每页 10 条，可用 `page` 和 `page_size` 调整页码与页长，上限 50 条；前端板块导航每页 20 条。帖子按置顶优先、创建时间及 id 倒序排列。列表不返回帖子正文，作者仅公开 id 和用户名；查询通过关联加载与聚合计数避免 N+1。

接口仅开放读取，即使管理员登录也不能通过这些路由增删改内容；管理操作继续使用 Django Admin。无效页码及不存在的资源返回 404；未知板块的帖子筛选返回空列表，非法板块筛选格式返回 400。阶段 2 的详情读取不增加浏览量。

前端路由为 `/`、`/boards/{slug}`、`/posts/{id}`、`/status`；帖子列表使用 `page`，评论使用 `comments_page`，侧边板块导航使用 `boards_page`。数据较少时，可打开 <http://127.0.0.1:5173/?page_size=1> 验证真实分页，无需额外写入测试帖子。

正文与评论目前用 Vue 插值按纯文本安全展示，保留换行，用户 HTML 不会被执行；Markdown 展示在阶段 5 加入消毒渲染。注册登录在阶段 3、发帖评论在阶段 4 实现。

## 模型关系与校验

| 模型 | 职责与删除规则 |
| --- | --- |
| `accounts.User` | 继承 AbstractUser，增加头像与简介；仍拥有帖子或评论的用户受到删除保护，可通过停用账号限制登录。 |
| `forum.Board` | 板块名称、网址标识唯一；有帖子时不能直接删除，先迁移或处理其帖子。 |
| `forum.Post` | 必须关联作者和板块；保存 Markdown 原文；删除时级联删除其评论。 |
| `forum.Comment` | 必须关联作者和帖子；父评论可空；删除父评论时保留回复并解除父子关系。 |

评论只允许回复同一帖子中的顶级评论，不能回复自己、不能超过两级；已发布评论不能移动到另一帖子，有回复的顶级评论不能改为回复。后台表单会执行这些模型校验；**直接使用 ORM 的 save 不会自动调用 full_clean**，后续写接口必须显式复用校验，不能靠前端按钮保证关系合法。

模型提供稳定的次级排序键，并为按板块查帖子、按帖子查评论建立索引。头像字段及开发期媒体路径已准备好，前台上传入口与文件大小限制在阶段 5 实现。

自定义用户已在 `accounts/0001_initial.py` 中建立，`AUTH_USER_MODEL` 已配置为 `accounts.User`。不要改回默认 User，也不要通过删除数据库或已有迁移来处理后续结构变化。

## 检查与构建

项目根目录：

```powershell
uv run python manage.py check
uv run python manage.py makemigrations --check --dry-run
uv run python manage.py migrate --check
uv run pytest -q
curl.exe -i http://127.0.0.1:8000/api/health/
curl.exe -i http://127.0.0.1:5173/api/health/
curl.exe -i http://127.0.0.1:8000/api/posts/
curl.exe -i "http://127.0.0.1:5173/api/posts/?board=announcements&page=1"
```

前端目录：

```powershell
npm.cmd run build
```

构建输出在 `Pyisland_F/dist`。`vite preview` 仅预览构建产物，当前没有 API 反向代理；完整联调使用 `npm.cmd run dev`。生产环境的 Nginx、HTTPS、数据库和媒体存储在阶段 7 配置。

测试使用独立数据库，当前共 80 项，覆盖模型约束、删除策略、评论关系、后台表单与密码修改、用户组和受限职员权限、主题模板及静态资源、公开字段隐私、筛选分页、只读接口的写方法限制和关联查询数量；不会修改本机数据。pytest 在测试期间默认关闭 DEBUG，演示命令的测试会单独开启调试设置。

## 目录

- `pyisland_bbs/`：Django 配置、路由与无数据库依赖的健康检查。
- `accounts/`：自定义用户、用户后台和首次迁移。
- `templates/unfold/helpers/`：登录页的少量中文展示适配。
- `forum/`：板块、帖子、评论模型、后台、公开序列化器、只读视图、分页、演示命令和迁移。
- `tests/`：模型、后台、只读接口及演示数据命令测试。
- `Pyisland_F/src/`：Vue 页面、Router 和 axios 客户端；Pinia 和 Arco Design Vue 已注册，Django Admin 保持独立。
- `.env.example`：本地配置模板。
- `ROADMAP.md`：经审查修订的分阶段开发计划。
- `AGENTS.md`：持续遵守的项目协作规则，包括自有代码的中文注释要求。

提交 `uv.lock`、`Pyisland_F/package-lock.json` 和未来的数据库迁移文件。不要提交 `.env`、SQLite 数据库、上传文件、依赖目录或构建产物。
