# Pyisland BBS

Django 6.1 + Vue 3 论坛项目，使用 uv 管理后端、npm 管理前端。目前完成阶段 1：工程基础、自定义用户、论坛核心模型与 Django Admin；前台数据展示在阶段 2 接入。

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

打开 <http://127.0.0.1:5173>。首页自动通过 axios 请求 `/api/health/`，Vite 将 `/api` 代理至 Django。正常时显示“连接正常”及 `{"status":"ok"}`。

- “重新检查连接”：再次发送真实请求。
- “验证错误提示”：访问不存在的接口，确认显示中文 404 提示。
- 停止后端后重新检查：显示连接失败；重启后端即可恢复。
- Vite 固定在 5173，端口占用会明确报错，不会自动换端口。

## 管理后台

在项目根目录交互式创建自己的管理员，用户名和密码由你设置：

```powershell
uv run python manage.py createsuperuser
```

启动 Django 后打开 <http://127.0.0.1:8000/admin/>，可以管理用户、板块、帖子和评论。用户新增与密码修改继续使用 Django 原有的加密流程。没有内置管理员账号或固定密码。

`seed_demo` 已创建 2 个板块、2 篇帖子和 2 条评论。演示作者 `pyisland_demo` 已停用且没有可用密码，不能登录；该命令仅在 `DEBUG=True` 时可用，重复执行不会覆盖已编辑的正文。后台创建的内容到阶段 2 才会展示在前端。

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
```

前端目录：

```powershell
npm.cmd run build
```

构建输出在 `Pyisland_F/dist`。`vite preview` 仅预览构建产物，当前没有 API 反向代理；完整联调使用 `npm.cmd run dev`。生产环境的 Nginx、HTTPS、数据库和媒体存储在阶段 7 配置。

测试使用独立数据库，覆盖模型约束、删除策略、评论关系、后台权限及四类模型的表单增删改查，不会修改本机演示数据。pytest 在测试期间默认关闭 DEBUG，演示命令的测试会单独开启调试设置。

## 目录

- `pyisland_bbs/`：Django 配置、路由与无数据库依赖的健康检查。
- `accounts/`：自定义用户、用户后台和首次迁移。
- `forum/`：板块、帖子、评论、管理后台、演示数据命令和迁移。
- `tests/`：模型、后台及演示数据命令测试。
- `Pyisland_F/src/`：Vue 页面、Router 和 axios 客户端；Pinia 和 Arco Design Vue 已注册，Django Admin 保持独立。
- `.env.example`：本地配置模板。
- `ROADMAP.md`：经审查修订的分阶段开发计划。
- `AGENTS.md`：持续遵守的项目协作规则，包括自有代码的中文注释要求。

提交 `uv.lock`、`Pyisland_F/package-lock.json` 和未来的数据库迁移文件。不要提交 `.env`、SQLite 数据库、上传文件、依赖目录或构建产物。
