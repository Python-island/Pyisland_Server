"""公开只读接口的数据契约，明确字段白名单，避免泄露账号隐私。"""

from django.contrib.auth import get_user_model
from rest_framework import serializers

from .models import Board, Comment, Post


class AuthorSerializer(serializers.ModelSerializer):
    """仅返回公开身份；邮箱、密码哈希、登录时间与权限标记均不暴露。"""

    class Meta:
        model = get_user_model()
        fields = ('id', 'username')
        read_only_fields = fields


class BoardReferenceSerializer(serializers.ModelSerializer):
    """帖子中附带最小板块信息，让前端可以直接生成板块链接。"""

    class Meta:
        model = Board
        fields = ('id', 'name', 'slug')
        read_only_fields = fields


class BoardSerializer(BoardReferenceSerializer):
    """板块列表和详情共享结构；帖子数量由数据库聚合，不逐行查询。"""

    post_count = serializers.IntegerField(read_only=True)

    class Meta(BoardReferenceSerializer.Meta):
        fields = (*BoardReferenceSerializer.Meta.fields, 'description', 'sort_order', 'created_at', 'post_count')
        read_only_fields = fields


class PostListSerializer(serializers.ModelSerializer):
    """列表不返回正文；作者与板块由视图预先关联查询，避免 N+1。"""

    author = AuthorSerializer(read_only=True)
    board = BoardReferenceSerializer(read_only=True)
    comment_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Post
        fields = (
            'id', 'title', 'author', 'board', 'view_count', 'comment_count',
            'is_pinned', 'is_featured', 'created_at', 'updated_at',
        )
        read_only_fields = fields


class PostDetailSerializer(PostListSerializer):
    """详情才包含正文；评论使用独立分页接口，不在此处无限嵌套。"""

    class Meta(PostListSerializer.Meta):
        fields = (*PostListSerializer.Meta.fields, 'content')
        read_only_fields = fields


class CommentSerializer(serializers.ModelSerializer):
    """评论先平铺展示，保留父评论编号供后续楼中楼功能使用。"""

    author = AuthorSerializer(read_only=True)
    parent_id = serializers.IntegerField(read_only=True, allow_null=True)

    class Meta:
        model = Comment
        fields = ('id', 'content', 'author', 'parent_id', 'created_at')
        read_only_fields = fields


class PostListQuerySerializer(serializers.Serializer):
    """校验筛选参数；板块通过稳定的 slug 筛选，不接受任意 ORM 条件。"""

    board = serializers.SlugField(required=False, max_length=80)
