"""论坛对象权限：公开阅读、登录写入、作者才能改删自己的内容。"""

from rest_framework.permissions import SAFE_METHODS, BasePermission


class IsAuthorOrReadOnly(BasePermission):
    """区分阅读、创建与对象改删三类操作，管理职能仍保留在 Django Admin。

    - GET/HEAD/OPTIONS 对所有人开放，包括匿名用户。
    - 创建内容只要求登录，具体作者由视图从 request.user 填入。
    - 更新、删除具体对象时只有作者本人放行；管理员走 Admin 管理，不在此特权内。
    """

    def has_permission(self, request, view):
        """安全方法直接放行；写方法必须携带有效登录态，否则返回 401。"""
        if request.method in SAFE_METHODS:
            return True
        return bool(request.user and request.user.is_authenticated)

    def has_object_permission(self, request, view, obj):
        """评论、点赞和收藏作用于帖子资源，不要求访问者是帖子作者；其余写操作校验归属。"""
        if request.method in SAFE_METHODS or view.action in ('comments', 'like', 'favorite'):
            return True
        return obj.author_id == getattr(request.user, 'id', None)
