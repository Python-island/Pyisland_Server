"""项目级基础接口，不依赖用户、帖子等业务数据。"""

from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response


@api_view(['GET'])
# 跳过认证流程，避免健康检查因登录状态或数据库故障而无法响应。
@authentication_classes([])
@permission_classes([AllowAny])
def health(request):
    """检查 HTTP 服务是否可用；不代表数据库等依赖都已就绪。"""
    return Response({'status': 'ok'})
