# Pyisland BBS

Django 6.1 + Vue 3 + Arco Design Vue 论坛项目，使用 uv 管理后端、npm 管理前端。目前完成阶段 6.4：核心模型、Unfold 管理后台、公开分页阅读、JWT 认证、发帖评论与作者权限，Markdown 渲染、搜索、个人主页、资料编辑、头像上传与压缩，点赞与收藏，标签和按标签筛选，站内通知与未读数轮询，以及两级楼中楼回复。

代码仓库：<https://github.com/Python-island/Pyisland_Server.git>。其他开发人员可 clone 后向 `main` 分支提交；有写权限可直接推送，无权限请提交 Pull Request，提交前请运行下方的检查和测试。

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

## 论坛主题

论坛采用经典蓝与灰白配色：主色 `#165DFF`、页面背景 `#F7F8FA`、白色内容卡片；参考 [Arco 官网](https://arco.design/)、[官方客户案例](https://arco.design/showcase)、[Arco Pro](https://arco.design/vue/docs/pro/start)与 [DesignLab](https://arco.design/themes)的视觉层次与配色体系。导航、板块选中态、按钮、链接、分页及作者头像保持一致，成功、警告和错误仍使用各自的功能色。

全站颜色集中定义在 `Pyisland_F/src/style.css` 顶部，Arco 的 primary 色阶复用组件库内置的 arcoblue 变量；新增页面优先复用这些变量。欢迎区及认证页使用本地 SVG 对话插画，不依赖远程图片。桌面采用板块与帖子两栏、登录介绍与表单两栏；手机自动调整为单栏，隐藏装饰插画以保留阅读空间。

本次主题检查覆盖首页、板块、详情评论、登录注册和服务状态；390px 各主要页面，以及 320px 的首页、详情与注册页均无横向溢出。仅改变论坛前端视觉，现有认证、数据接口及 Unfold 后台继续按原流程使用。

## 管理后台

在项目根目录交互式创建自己的管理员，用户名和密码由你设置：

```powershell
uv run python manage.py createsuperuser
```

启动 Django 后打开 <http://127.0.0.1:8000/admin/>，使用 Unfold 主题管理用户、用户组、板块、帖子和评论，支持明暗模式切换。用户新增、密码修改和权限继续使用 Django 原有流程，原有管理员账号可直接登录。没有内置管理员账号或固定密码。

Unfold 在 INSTALLED_APPS 中位于 django.contrib.admin 前，业务管理类继承其 ModelAdmin；用户新增、编辑和密码表单也已适配。登录页的中文标题和返回入口由 templates/unfold/helpers 下两个小模板覆盖，认证表单与认证流程仍复用框架。

后台“返回论坛”通过 `FRONTEND_URL` 配置，本地默认指向 Vite 的 5173 端口；生产默认同域根路径，也可在环境中设置完整站点网址。修改主题或升级依赖后重启 Django，必要时强制刷新浏览器缓存。生产部署仍需执行 `uv run python manage.py collectstatic --noinput` 收集主题样式、脚本和字体；不需要为后台安装 Vue 或额外编译 Tailwind。

`seed_demo` 提供 2 个板块、2 篇帖子和 2 条评论。演示作者 `pyisland_demo` 已停用且没有可用密码，不能登录；该命令仅在 `DEBUG=True` 时可用，重复执行不会覆盖已编辑的正文。在 Admin 中新增或修改内容后刷新对应前端页面，即可看到真实数据变化。

## 论坛接口

| 方法与地址 | 行为 |
| --- | --- |
| `GET /api/boards/` | 板块分页列表，带真实帖子数量。 |
| `GET /api/boards/{slug}/` | 按网址标识读取板块详情。 |
| `GET /api/posts/` | 帖子分页列表，可用 `board=announcements` 按板块筛选，`author={id}` 按作者筛选，`q=关键词` 搜索标题与正文，`tag=Django` 按标签筛选（不区分大小写），`favorited=1` 读取本人收藏（需登录）。 |
| `GET /api/tags/` | 公开标签分页列表，按帖子使用次数从多到少，返回 `id`、`name`、`post_count`。 |
| `GET /api/notifications/` | 当前登录用户的通知分页，按最新优先；只返回发给自己的记录。 |
| `GET /api/notifications/unread_count/` | 当前用户未读通知数，返回 `{count}`，供导航栏轮询。 |
| `POST /api/notifications/{id}/read/` | 单条标为已读，幂等；返回剩余未读数。 |
| `POST /api/notifications/read-all/` | 当前用户全部标为已读，返回本次影响条数。 |
| `POST /api/posts/` | 登录后发帖，只接收 `board`（slug）、`title`、`content` 和可选 `tags`（最多 5 个名称）；作者由服务端填入。 |
| `GET /api/posts/{id}/` | 帖子详情，返回原文与评论总数，不内嵌所有评论；每次访问浏览量加一。 |
| `PATCH/PUT /api/posts/{id}/` | 仅作者本人可改，白名单外字段（作者、置顶、加精、浏览量）不可写。 |
| `DELETE /api/posts/{id}/` | 仅作者本人可删，返回 204，评论按级联策略一并删除。 |
| `GET /api/posts/{id}/comments/` | 当前帖子的顶级评论分页，按创建时间、id 升序；每条评论内嵌其二级回复 `replies`。 |
| `POST /api/posts/{id}/comments/` | 登录后在指定帖子下评论，接收 `content` 与可选 `parent_id`；父评论必须属于同一帖子且自身是顶级评论。 |
| `POST /api/posts/{id}/like/` | 登录后切换点赞；返回 `is_liked`、`like_count`、`is_favorited`、`favorite_count`。 |
| `POST /api/posts/{id}/favorite/` | 登录后切换收藏，返回结构同上；收藏列表用 `GET /api/posts/?favorited=1`。 |
| `GET /api/users/{id}/` | 公开用户资料，返回昵称、简介、头像、加入时间及帖子/评论总数；停用账号返回 404。 |
| `GET /api/users/{id}/comments/` | 该用户发表的评论分页，附带 `post_id` 与 `post_title`，按最新优先。 |

列表统一返回 `count/next/previous/results`，默认每页 10 条，可用 `page` 和 `page_size` 调整页码与页长，上限 50 条；前端板块导航每页 20 条。帖子按置顶优先、创建时间及 id 倒序排列。列表不返回帖子正文，作者仅公开 id、用户名和头像；查询通过关联加载、标签预取与聚合计数避免 N+1。搜索对标题和正文做包含匹配，关键词上限 100 字符，空白关键词视为不筛选。标签筛选不区分大小写，标签名称最多 30 字符；标签与板块、作者、搜索、收藏筛选可以组合。点赞与收藏计数对所有读者公开，`is_liked`/`is_favorited` 只反映当前登录用户；匿名用户即使携带 `favorited=1` 也会收到 401。

阅读接口对匿名用户开放；写接口必须登录，对象改删只有作者本人放行，其他登录用户与管理员走 API 均返回 403。板块不提供任何 API 写方法（返回 405），管理操作继续使用 Django Admin。写入前服务端显式执行模型 `full_clean`，空白标题正文等返回逐字段 400 错误；无效页码及不存在的资源返回 404；未知板块的帖子筛选返回空列表，非法板块筛选格式返回 400。浏览量通过 `F()` 表达式在数据库端自增，避免并发覆盖，列表读取不计数。

前端路由为 `/`、`/boards/{slug}`、`/posts/new`、`/posts/{id}`、`/posts/{id}/edit`、`/users/{id}`、`/favorites`、`/notifications`、`/account`、`/status`；发帖、编辑、收藏、通知与账号页要求登录，未登录访问会跳转登录并带回跳地址。帖子列表使用 `page`，评论使用 `comments_page`，侧边板块导航使用 `boards_page`，个人主页的帖子与评论分别使用 `posts_page`、`comments_page`，收藏页使用 `page`，标签筛选使用 `/?tag=标签名`。数据较少时，可打开 <http://127.0.0.1:5173/?page_size=1> 验证真实分页，无需额外写入测试帖子。

评论支持两级结构：顶级评论下方直接展示回复，回复不能再被回复。评论分页只统计顶级评论，二级回复随父评论一次返回，不会因为分页把同一串回复拆开；回复框一次只展开一个，未登录点击“回复”会先跳转登录。回复只通知被回复的评论作者，顶级评论仍通知帖子作者。

帖子正文以 Markdown 编写：编辑页提供“编辑/预览”切换，详情页经 markdown-it 渲染，再用 DOMPurify 允许列表消毒后展示；原始 HTML 在 markdown-it 层即被转义，`<script>` 等内容只会显示为文本。评论仍按纯文本保留换行展示，不解析 Markdown。

帖子可选最多 5 个标签，编辑页用标签输入框按回车添加；提交时自动去掉开头的 `#`、空白和重复名称。标签展示在列表与详情中，点击即跳到 `/?tag=标签名` 的筛选结果；社区侧边栏按使用次数展示热门标签。标签随发帖自动创建，删除帖子不会删除标签本身。

他人的评论或点赞会给自己生成站内通知；回复时通知被回复的评论作者。作者评论或点赞自己的帖子、自己回复自己的评论不通知，取消点赞会收回对应通知。导航栏铃铛显示未读数，前端每 60 秒轮询一次；`/notifications` 按最新优先分页展示，可单条或全部标为已读。当前不做 WebSocket 和邮件推送，通知只在站内可见。

## 注册与登录

首页导航提供“登录”和“注册”。注册需要用户名、密码与确认密码，邮箱选填；用户名遵守 Django 规则并做 Unicode 规范化，密码复用 Django 的长度、常见密码、纯数字和相似性校验。注册成功后转到登录页，自动填入新用户名；密码不会进入网址或持久化存储。后端字段错误逐项显示在 Arco 表单下。

登录后导航显示用户名、头像和退出按钮，“我的账号”位于 `/account`，可修改邮箱、个人简介并上传头像，同时提供公开主页入口 `/users/{id}`。未登录访问账号页会跳转登录，成功后回到原站内地址；外站回跳和认证页循环会被拒绝。头像支持 JPEG、PNG、WebP，上限 2 MB；上传后由服务端缩放到最长边 256px、转 WebP、去除 EXIF 并以 UUID 命名，单张目标不超过 30 KB，原图不保留。没有头像时显示用户名首字母。

| 方法与地址 | 输入及行为 |
| --- | --- |
| `POST /api/auth/register/` | `username`、`password`、`password_confirm`，可选 `email`；201 返回普通用户资料，不签发令牌。 |
| `POST /api/auth/login/` | `username`、`password`；200 返回 `access` 和 `refresh`。 |
| `POST /api/auth/refresh/` | `refresh`；200 返回新的两个令牌，旧 refresh 加入黑名单。 |
| `POST /api/auth/logout/` | 当前 `refresh`；204 表示服务端撤销成功，不要求 access 仍有效。 |
| `GET /api/auth/me/` | 请求头 `Authorization: Bearer <access>`；返回本人资料，无有效 JWT 时 401。 |
| `PATCH /api/auth/me/` | 修改本人 `email`、`bio`、`avatar`；用户名与加入时间只读，JSON 或 multipart 均可。 |

access 有效期 5 分钟，refresh 有效期 1 天，每次刷新重新计算 refresh 的有效期。退出撤销当前 refresh，本地同时清理状态；已经签发的 access 最长仍可使用到过期。停用、删除账号或修改密码后，旧 access 和 refresh 都无法继续认证。网络故障导致退出撤销失败时，页面会明确提示，不把本地退出显示成服务端撤销成功。

API 默认使用 JWT 并要求登录，公开阅读视图单独放行；Django Admin 继续使用原有会话和权限，后台登录不会替代论坛 JWT 登录。认证入口不读取过期的 Authorization 头，避免旧 access 妨碍重新登录或退出。

前端由 Pinia 管理用户资料，本站 `/api/` 请求才自动附加令牌。一个标签页内同时发生的 401 共用一个刷新请求，较晚返回的旧 401 复用新 access，每个请求最多重试一次；登录、注册、退出和刷新自身不递归刷新。旧请求和迟到的刷新响应不能清理或恢复后来重新登录的会话。刷新失败会清理状态并返回登录页。

当前教学阶段使用 localStorage 保存两个令牌，刷新页面可恢复登录。它可被页面脚本读取，存在 XSS 盗取风险；上线前评估 HttpOnly/Secure Cookie，并一起设计 CSRF、SameSite、跨标签页协调及刷新接口，不能只替换存储位置。

认证入口按来源 IP 基础限流：登录 5 次/分钟、注册 3 次/小时、刷新与退出各 30 次/分钟，失败尝试同样计入，超限返回 429 和 Retry-After。当前使用 Django 默认进程内缓存，不信任请求自带的 X-Forwarded-For；部署阶段需要按可信代理和共享缓存重新配置，不能把这层限流视为完整的抗攻击方案。

黑名单依赖 SimpleJWT 的数据库表，新环境须运行 `uv run python manage.py migrate`。上线时用服务器计划任务每天执行以下命令，清理已过期的令牌与黑名单记录；当前不创建本机定时任务：

```powershell
uv run python manage.py flushexpiredtokens
```

轮换及清理机制参考 [SimpleJWT 配置说明](https://django-rest-framework-simplejwt.readthedocs.io/en/stable/settings.html)与[黑名单说明](https://django-rest-framework-simplejwt.readthedocs.io/en/stable/blacklist_app.html)。

## 模型关系与校验

| 模型 | 职责与删除规则 |
| --- | --- |
| `accounts.User` | 继承 AbstractUser，增加头像与简介；仍拥有帖子或评论的用户受到删除保护，可通过停用账号限制登录。 |
| `forum.Board` | 板块名称、网址标识唯一；有帖子时不能直接删除，先迁移或处理其帖子。 |
| `forum.Post` | 必须关联作者和板块；保存 Markdown 原文，可带最多 5 个标签；删除时级联删除其评论与点赞收藏记录，标签本身保留。 |
| `forum.Tag` | 标签名称不区分大小写唯一；随发帖自动创建，删除帖子只解除关联；不能通过 API 单独写入。 |
| `forum.Notification` | 评论或点赞触发，记录接收人、触发人、帖子与评论；同一人对同一帖的点赞通知唯一，删帖级联清理，评论删除后摘要置空。 |
| `forum.PostInteraction` | 点赞/收藏记录，`kind` 区分两种行为；同一用户同一帖子同一种行为唯一，随帖子或用户删除级联清理。 |
| `forum.Comment` | 必须关联作者和帖子；`parent` 可空，最多两级；删除父评论时保留回复并解除父子关系。 |

评论只允许回复同一帖子中的顶级评论，不能回复自己、不能超过两级；已发布评论不能移动到另一帖子，有回复的顶级评论不能改为回复。后台表单会执行这些模型校验；**直接使用 ORM 的 save 不会自动调用 full_clean**，后续写接口必须显式复用校验，不能靠前端按钮保证关系合法。

模型提供稳定的次级排序键，并为按板块查帖子、按帖子查评论建立索引。头像通过 `PATCH /api/auth/me/` 上传，服务端限制 JPEG/PNG/WebP、2 MB，用 Pillow 验证图片内容并重新编码；开发期媒体文件由 Django 的 `MEDIA_URL` 提供，生产环境由 Nginx 托管。新上传不会再保留原图，历史头像可用下方命令批量压缩，孤立文件也可清理。

## 媒体文件与维护命令

头像落盘为 WebP（最长边 256px、目标 ≤30 KB），数据库只存相对路径，文件名带 UUID，便于后续设置长期缓存。原图只在内存中处理，不写入媒体目录。

已有头像和媒体目录可用两个可重复执行的命令维护；两者默认都是 dry-run，确认输出后再加执行参数：

```powershell
# 预览需要压缩的历史头像
uv run python manage.py compress_avatars
# 实际压缩并删除旧文件
uv run python manage.py compress_avatars --apply

# 列出未被任何用户引用的头像文件
uv run python manage.py cleanup_media
# 确认后删除孤立文件
uv run python manage.py cleanup_media --delete
```

执行前建议先备份 `media`；`cleanup_media` 目前只遍历 `avatars/`，不会触碰其他媒体。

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
npm.cmd test
npm.cmd run build
```

构建输出在 `Pyisland_F/dist`。`vite preview` 仅预览构建产物，当前没有 API 反向代理；完整联调使用 `npm.cmd run dev`。生产环境的 Nginx、HTTPS、数据库和媒体存储在阶段 7 配置。

后端 152 项测试使用独立数据库，覆盖模型、管理后台、公开接口、写操作权限，以及注册校验、权限字段隔离、登录失败、令牌有效期、轮换黑名单、退出、停用/删除/改密、基础限流和过期清理，不会修改本机数据。只读测试覆盖关键词搜索、板块内搜索、作者筛选、公开用户主页、停用用户不可见、用户评论分页与查询数量；认证测试覆盖资料字段白名单、邮箱与简介校验、头像真实图片/大小/类型校验；媒体测试覆盖上传压缩到 WebP、256px 与 30 KB 上限、透明通道、唯一文件名、超大尺寸拒绝，以及历史头像压缩和孤立文件清理命令；互动测试覆盖点赞/收藏切换、计数、匿名 401、收藏列表隔离、个人状态标记、唯一约束与删帖级联；标签测试覆盖名称规范化、大小写重复、数量与长度上限、修改替换、筛选与标签计数；通知测试覆盖评论/点赞触发、自评论不通知、取消点赞收回、接收人隔离、未读数、单条与全部已读；楼中楼测试覆盖回复嵌套、同帖父评论、三级拒绝与回复通知对象。写操作测试覆盖匿名 401、作者/他人/管理员四种角色、伪造作者与管理字段、越权改删、空白内容模型校验、浏览量自增和删帖级联。pytest 默认关闭 DEBUG，演示命令测试单独开启调试设置。媒体测试使用临时媒体目录，不写入项目 `media`。前端 9 项 Node 测试直接使用 axios 拦截器，覆盖并发刷新、最多重试一次、外站隔离、刷新期间退出或重新登录、存储故障与安全回跳，不新增测试依赖。

需要隔离联调时可先将 Django 的 `DATABASE_URL` 指向临时数据库，迁移后运行到另一个端口，再在单独的前端终端设置 `API_PROXY_TARGET` 指向它。日常启动不设置此变量，仍代理至 8000。多 Vite 实例需显式指定不同端口并使用 Vite 的 `--bypass-lock` 选项。

## 目录

- `pyisland_bbs/`：Django 配置、路由与无数据库依赖的健康检查。
- `accounts/`：自定义用户、用户后台、注册与 JWT 认证接口和首次迁移。
- `templates/unfold/helpers/`：登录页的少量中文展示适配。
- `forum/`：板块、帖子、评论模型、后台、读写序列化器、对象权限、视图、分页、演示命令和迁移。
- `tests/`：模型、后台、只读与写接口、认证和演示数据命令测试。
- `Pyisland_F/src/`：Vue 页面（首页搜索、详情 Markdown、个人主页、账号编辑与发帖页）、Router、Pinia、令牌状态与 axios 拦截器，组件统一使用 Arco。
- `Pyisland_F/tests/`：无需浏览器即可运行的认证请求行为测试。
- `.env.example`：本地配置模板。
- `ROADMAP.md`：开发路线图，仅在本地维护，已加入 `.gitignore`，不随仓库提交。
- `AGENTS.md`：持续遵守的项目协作规则，包括自有代码的中文注释要求。

提交 `uv.lock`、`Pyisland_F/package-lock.json` 和未来的数据库迁移文件。不要提交 `.env`、SQLite 数据库、上传文件、依赖目录或构建产物。
