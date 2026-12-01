# Pyisland BBS

Django 6.1 + Vue 3 论坛项目，使用 uv 管理后端、npm 管理前端。目前完成阶段 0：工程基础与前后端联调，业务模型从阶段 1 开始。

## 环境

- Python 3.13、uv
- Node.js 22.12+ 或 24 LTS、npm
- Windows PowerShell；以下命令从项目根目录执行

## 首次准备

```powershell
uv sync --locked
Copy-Item .env.example .env
uv run python -c "import secrets; print(secrets.token_urlsafe(50))"
```

将生成的随机值写入 `.env` 的 `SECRET_KEY`。`.env` 只用于本机，不提交 Git；真实进程环境变量优先于 `.env`。`.env.example` 中其余默认值用于本地开发。

```powershell
Set-Location Pyisland_F
npm.cmd ci
```

当前开发机器已经安装依赖并生成本地 `.env`，可以直接启动。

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

**阶段 0 不运行 `migrate`。** 首次迁移前必须先完成阶段 1 的自定义 User 与 `AUTH_USER_MODEL` 配置。启动 Django 暂时出现未执行迁移的提示属预期；健康检查不访问数据库，Admin 要到阶段 1 才可使用。

## 检查与构建

项目根目录：

```powershell
uv run python manage.py check
curl.exe -i http://127.0.0.1:8000/api/health/
curl.exe -i http://127.0.0.1:5173/api/health/
```

前端目录：

```powershell
npm.cmd run build
```

构建输出在 `Pyisland_F/dist`。`vite preview` 仅预览构建产物，当前没有 API 反向代理；完整联调使用 `npm.cmd run dev`。生产环境的 Nginx、HTTPS、数据库和媒体存储在阶段 7 配置。

## 目录

- `pyisland_bbs/`：Django 配置、路由与无数据库依赖的健康检查。
- `Pyisland_F/src/`：Vue 页面、Router 和 axios 客户端；Pinia 和 Element Plus 已注册。
- `.env.example`：本地配置模板。
- `ROADMAP.md`：经审查修订的分阶段开发计划。

提交 `uv.lock`、`Pyisland_F/package-lock.json` 和未来的数据库迁移文件。不要提交 `.env`、SQLite 数据库、上传文件、依赖目录或构建产物。
