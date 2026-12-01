# 项目协作约定

- 自有代码使用中文注释和中文文档字符串。说明模块职责、关键流程、字段含义、外键删除策略及重要限制，避免只把代码逐行翻译。
- 修改代码时同步维护注释；新代码也遵守此规则。JSON、锁文件和第三方资源保持各自格式，不加入不受支持的注释。
- Vue 论坛前端统一使用 Arco Design Vue，不混用 Element Plus。Django Admin 使用 Unfold 主题，保留原有认证、权限和管理逻辑；不要额外开发独立 Vue 管理端。
- 按 ROADMAP.md 分阶段实施，每个阶段验证完成后建立独立的 Git 提交，不提前跨阶段实现业务接口。
- 涉及模型、权限、写操作时添加相应行为测试。Comment.clean 的业务校验不会由 ORM 的 save 自动执行，后续写接口必须显式复用这些校验；不要通过 bulk_create/update 绕过评论关系校验。
- 数据库和迁移文件不要随意删除。自定义 User 已在 accounts 的首次迁移中定义，后续用户关系始终使用 settings.AUTH_USER_MODEL 或 get_user_model()。
- 论坛 API 使用 JWT，公开阅读视图显式声明 AllowAny；Admin 保留 Django 会话。前端新接口复用 api/client 和 auth store，避免另写互不协调的令牌刷新逻辑。
