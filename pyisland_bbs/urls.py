"""项目入口路由：管理后台、健康检查及开发期媒体文件。"""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from .views import health

# 管理后台使用中文名称，公开论坛接口独立放在 /api/ 下。
admin.site.site_header = 'Pyisland 论坛管理'
admin.site.site_title = 'Pyisland 管理后台'
admin.site.index_title = '内容与用户管理'

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/health/', health, name='health'),
    path('api/auth/', include('accounts.urls')),
    path('api/', include('forum.urls')),
]

# 只在调试模式由 Django 提供上传图片；生产环境由 Nginx 托管。
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
