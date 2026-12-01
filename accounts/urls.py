"""论坛认证路由；公开阅读接口和管理后台保持独立。"""

from django.urls import path

from .views import LoginView, LogoutView, MeView, RefreshView, RegisterView

app_name = 'accounts'
urlpatterns = [
    path('register/', RegisterView.as_view(), name='register'),
    path('login/', LoginView.as_view(), name='login'),
    path('refresh/', RefreshView.as_view(), name='refresh'),
    path('logout/', LogoutView.as_view(), name='logout'),
    path('me/', MeView.as_view(), name='me'),
]
