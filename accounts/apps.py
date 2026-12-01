"""账户应用的 Django 注册信息。"""

from django.apps import AppConfig


class AccountsConfig(AppConfig):
    """在应用注册表及管理后台中标识账户模块。"""

    default_auto_field = 'django.db.models.BigAutoField'
    name = 'accounts'
    verbose_name = '账户管理'
