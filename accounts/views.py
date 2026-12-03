"""论坛认证入口：JWT 与 Django Admin 的会话登录互不替代。"""

from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework_simplejwt.views import TokenBlacklistView, TokenObtainPairView, TokenRefreshView

from .serializers import LoginSerializer, MeSerializer, RefreshSerializer, RegisterSerializer


class RegisterView(generics.CreateAPIView):
    """公开注册普通用户；额外提交权限字段不会参与创建。"""

    authentication_classes = []
    permission_classes = [permissions.AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'register'
    serializer_class = RegisterSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(MeSerializer(user, context=self.get_serializer_context()).data,
                        status=status.HTTP_201_CREATED)


class LoginView(TokenObtainPairView):
    """凭用户名密码签发令牌；按来源 IP 限制基础尝试频率。"""

    serializer_class = LoginSerializer
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'login'


class RefreshView(TokenRefreshView):
    """轮换 refresh，旧令牌由 SimpleJWT 黑名单拒绝再次使用。"""

    serializer_class = RefreshSerializer
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'refresh'


class LogoutView(TokenBlacklistView):
    """凭当前 refresh 撤销自身，无须仍有效的 access，避免退出时被迫刷新。"""

    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'logout'

    def post(self, request, *args, **kwargs):
        super().post(request, *args, **kwargs)
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeView(generics.RetrieveUpdateAPIView):
    """读取或修改本人资料；只接受 PATCH，避免整表覆盖。

    可写字段限定为邮箱、简介和头像，用户名与加入时间在序列化器中只读。
    """

    serializer_class = MeSerializer
    http_method_names = ['get', 'patch', 'head', 'options']

    def get_object(self):
        return self.request.user
