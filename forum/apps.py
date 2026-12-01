"""论坛应用的 Django 注册信息。"""

from django.apps import AppConfig


class ForumConfig(AppConfig):
    """为论坛模型提供清晰的后台分组名称。"""

    default_auto_field = 'django.db.models.BigAutoField'
    name = 'forum'
    verbose_name = '论坛管理'
