"""公开只读接口的数据契约，明确字段白名单，避免泄露账号隐私。"""

from django.contrib.auth import get_user_model
from rest_framework import serializers

from .models import Board, Comment, Notification, Post, Tag


class AuthorSerializer(serializers.ModelSerializer):
    """仅返回公开身份；邮箱、密码哈希、登录时间与权限标记均不暴露。

    头像是用户主动公开的资料，列表与评论据此展示统一头像；没有头像时为空。
    """

    class Meta:
        model = get_user_model()
        fields = ('id', 'username', 'avatar')
        read_only_fields = fields


class PublicUserSerializer(serializers.ModelSerializer):
    """用户主页公开资料；帖子与评论数量由视图聚合，不暴露邮箱和权限字段。"""

    post_count = serializers.IntegerField(read_only=True)
    comment_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = get_user_model()
        fields = ('id', 'username', 'bio', 'avatar', 'date_joined', 'post_count', 'comment_count')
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


class TagBasicSerializer(serializers.ModelSerializer):
    """帖子内只带标签编号和名称，前端据此生成筛选链接。"""

    class Meta:
        model = Tag
        fields = ('id', 'name')
        read_only_fields = fields


class TagSerializer(TagBasicSerializer):
    """标签列表额外给出帖子数量，用于侧边热门标签和筛选入口。"""

    post_count = serializers.IntegerField(read_only=True)

    class Meta(TagBasicSerializer.Meta):
        fields = (*TagBasicSerializer.Meta.fields, 'post_count')
        read_only_fields = fields


class PostListSerializer(serializers.ModelSerializer):
    """列表不返回正文；作者与板块由视图预先关联查询，避免 N+1。"""

    author = AuthorSerializer(read_only=True)
    board = BoardReferenceSerializer(read_only=True)
    tags = TagBasicSerializer(many=True, read_only=True)
    comment_count = serializers.IntegerField(read_only=True)
    # 点赞/收藏总数由视图聚合；is_liked/is_favorited 按当前登录用户计算。
    like_count = serializers.IntegerField(read_only=True)
    favorite_count = serializers.IntegerField(read_only=True)
    is_liked = serializers.BooleanField(read_only=True)
    is_favorited = serializers.BooleanField(read_only=True)

    class Meta:
        model = Post
        fields = (
            'id', 'title', 'author', 'board', 'tags', 'view_count', 'comment_count',
            'like_count', 'favorite_count', 'is_liked', 'is_favorited',
            'is_pinned', 'is_featured', 'created_at', 'updated_at',
        )
        read_only_fields = fields


class PostDetailSerializer(PostListSerializer):
    """详情才包含正文；评论使用独立分页接口，不在此处无限嵌套。"""

    class Meta(PostListSerializer.Meta):
        fields = (*PostListSerializer.Meta.fields, 'content')
        read_only_fields = fields


class ReplySerializer(serializers.ModelSerializer):
    """二级回复只读展示；不再嵌套 replies，避免绕过两级限制。"""

    author = AuthorSerializer(read_only=True)
    parent_id = serializers.IntegerField(read_only=True, allow_null=True)

    class Meta:
        model = Comment
        fields = ('id', 'content', 'author', 'parent_id', 'created_at')
        read_only_fields = fields


class CommentSerializer(serializers.ModelSerializer):
    """顶级评论附带其二级回复；回复由视图预取，避免逐条查询。"""

    author = AuthorSerializer(read_only=True)
    parent_id = serializers.IntegerField(read_only=True, allow_null=True)
    replies = ReplySerializer(many=True, read_only=True)

    class Meta:
        model = Comment
        fields = ('id', 'content', 'author', 'parent_id', 'replies', 'created_at')
        read_only_fields = fields


class PostListQuerySerializer(serializers.Serializer):
    """校验筛选参数；板块通过稳定的 slug 筛选，不接受任意 ORM 条件。

    q 只用于标题和正文的包含匹配，长度受限避免超长查询串拖慢数据库；
    author 按用户公开编号筛选，用于个人主页的帖子列表；favorited 只返回当前登录用户收藏的帖子。
    """

    board = serializers.SlugField(required=False, max_length=80)
    q = serializers.CharField(required=False, allow_blank=True, max_length=100)
    author = serializers.IntegerField(required=False, min_value=1)
    tag = serializers.CharField(required=False, allow_blank=True, max_length=30)
    favorited = serializers.BooleanField(required=False)


class PostWriteSerializer(serializers.ModelSerializer):
    """帖子写入白名单：只接收板块、标题、正文和标签。

    作者、浏览量、置顶与加精标记均不在字段内，客户端无法伪造或篡改；
    作者由视图从 request.user 填入，模型层 full_clean 在视图中显式执行。
    """

    # 写入也使用稳定的 slug 定位板块，避免把自增主键作为对外写入契约。
    board = serializers.SlugRelatedField(slug_field='slug', queryset=Board.objects.all())
    # 标签按名称提交，服务端复用已有标签；最多 5 个，不允许空标签或重复。
    tags = serializers.ListField(
        child=serializers.CharField(max_length=30, trim_whitespace=True),
        required=False, allow_empty=True, max_length=5,
    )

    class Meta:
        model = Post
        fields = ('board', 'title', 'content', 'tags')
        # 各字段长度与模型保持一致，DRF 先拦截，模型校验作为最后一道防线。
        extra_kwargs = {
            'title': {'max_length': 200},
            'content': {'max_length': 100_000, 'trim_whitespace': False},
        }

    def validate_tags(self, value):
        """去掉空白和开头的 #，统一按不区分大小写去重，避免同义标签互相覆盖。"""
        cleaned = []
        seen = set()
        for raw in value:
            name = (raw or '').strip().lstrip('#').strip()
            if not name:
                raise serializers.ValidationError('标签不能为空。')
            if len(name) > 30:
                raise serializers.ValidationError('单个标签不能超过 30 个字符。')
            key = name.casefold()
            if key in seen:
                raise serializers.ValidationError(f'标签“{name}”重复。')
            seen.add(key)
            cleaned.append(name)
        return cleaned


class CommentWriteSerializer(serializers.ModelSerializer):
    """评论写入只接收正文和可选父评论；作者与所属帖子由视图填入。

    parent_id 只接收编号，是否存在、是否同帖以及层级限制由视图和
    Comment.clean 共同校验，客户端无法指定其他外键。
    """

    parent_id = serializers.IntegerField(required=False, allow_null=True, min_value=1, write_only=True)

    class Meta:
        model = Comment
        fields = ('content', 'parent_id')
        extra_kwargs = {'content': {'max_length': 10_000, 'trim_whitespace': False}}


class UserCommentSerializer(serializers.ModelSerializer):
    """个人主页的评论列表；附带帖子标题，方便直接跳回讨论。"""

    post_title = serializers.CharField(source='post.title', read_only=True)

    class Meta:
        model = Comment
        fields = ('id', 'content', 'post_id', 'post_title', 'created_at')
        read_only_fields = fields


class NotificationSerializer(serializers.ModelSerializer):
    """通知只暴露触发人公开身份、帖子标题和评论摘要，不泄露接收人账号资料。"""

    actor = AuthorSerializer(read_only=True)
    post_id = serializers.IntegerField(read_only=True)
    post_title = serializers.CharField(source='post.title', read_only=True)
    comment_excerpt = serializers.SerializerMethodField()

    class Meta:
        model = Notification
        fields = ('id', 'kind', 'actor', 'post_id', 'post_title', 'comment_excerpt', 'is_read', 'created_at')
        read_only_fields = fields

    def get_comment_excerpt(self, obj):
        """评论通知显示前 60 个字符；评论已删除或点赞通知返回空字符串。"""
        return (obj.comment.content[:60] if obj.comment else '')
