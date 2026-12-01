"""公开只读视图；即使管理员已登录，也不会通过这些路由开放写操作。"""

from django.db.models import Count
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny
from rest_framework.viewsets import ReadOnlyModelViewSet

from .models import Board, Comment, Post
from .serializers import (
    BoardSerializer, CommentSerializer, PostDetailSerializer,
    PostListQuerySerializer, PostListSerializer,
)


class BoardViewSet(ReadOnlyModelViewSet):
    """按网址标识查板块；显式排序让聚合后的分页顺序保持稳定。"""

    queryset = Board.objects.annotate(post_count=Count('posts')).order_by('sort_order', 'id')
    serializer_class = BoardSerializer
    permission_classes = [AllowAny]
    lookup_field = 'slug'


class PostViewSet(ReadOnlyModelViewSet):
    """返回帖子摘要或详情，并提供按帖子划分的评论分页。"""

    permission_classes = [AllowAny]

    def get_queryset(self):
        """用关联查询和聚合计数避免每条帖子额外查询作者、板块与评论数。"""
        queryset = Post.objects.select_related('author', 'board').annotate(
            comment_count=Count('comments'),
        ).order_by('-is_pinned', '-created_at', '-id')
        if self.action in ('list', 'comments'):
            # 列表和评论入口都不需要读取可能很长的帖子正文。
            queryset = queryset.defer('content')
        if self.action == 'list':
            parameters = PostListQuerySerializer(data=self.request.query_params)
            parameters.is_valid(raise_exception=True)
            board_slug = parameters.validated_data.get('board')
            if board_slug:
                queryset = queryset.filter(board__slug=board_slug)
        return queryset

    def get_serializer_class(self):
        """只有详情返回正文；后续写入应另建写入序列化器，保持字段权限清楚。"""
        return PostDetailSerializer if self.action == 'retrieve' else PostListSerializer

    @action(detail=True, methods=['get'])
    def comments(self, request, *args, **kwargs):
        """先确认帖子存在，再分页读取评论；不存在的帖子必须返回 404。"""
        post = self.get_object()
        comments = Comment.objects.filter(post_id=post.pk).select_related('author').order_by('created_at', 'id')
        page = self.paginate_queryset(comments)
        serializer = CommentSerializer(page, many=True, context=self.get_serializer_context())
        return self.get_paginated_response(serializer.data)
