"""ASGI 部署入口：供支持异步协议的服务器加载 application。"""

import os

from django.core.asgi import get_asgi_application

# 外部环境没有指定配置时，使用本项目的 settings。
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'pyisland_bbs.settings')

application = get_asgi_application()
