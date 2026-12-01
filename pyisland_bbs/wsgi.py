"""WSGI 部署入口：供 Gunicorn 等同步服务器加载 application。"""

import os

from django.core.wsgi import get_wsgi_application

# 与 manage.py 保持同一配置入口，避免本地与部署加载不同的项目设置。
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'pyisland_bbs.settings')

application = get_wsgi_application()
