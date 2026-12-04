"""论坛 API 路由；写操作仍只在 Django Admin 内提供。"""

from rest_framework.routers import DefaultRouter

from .views import BoardViewSet, NotificationViewSet, PostViewSet, TagViewSet, UserViewSet

router = DefaultRouter()
router.register('boards', BoardViewSet, basename='board')
# get_queryset 动态构建查询，因此显式提供 basename 以生成稳定的路由名称。
router.register('posts', PostViewSet, basename='post')
# 公开标签与使用次数，供筛选入口和发帖提示使用。
router.register('tags', TagViewSet, basename='tag')
# 登录用户的站内通知；列表自动按接收人隔离。
router.register('notifications', NotificationViewSet, basename='notification')
# 公开用户主页与评论列表；按自增编号读取，不暴露账号私有字段。
router.register('users', UserViewSet, basename='user')

urlpatterns = router.urls
