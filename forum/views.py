"""论坛视图：公开只读之外，按需开放帖子与评论写入，权限和模型校验都在服务端执行。"""

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.models import BooleanField, Count, Exists, F, OuterRef, Prefetch, Q, Value
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.exceptions import NotAuthenticated, ValidationError as DRFValidationError
from rest_framework.mixins import CreateModelMixin, DestroyModelMixin, UpdateModelMixin
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.viewsets import ReadOnlyModelViewSet

from .models import Board, Comment, Notification, Post, PostInteraction, Tag
from .permissions import IsAuthorOrReadOnly
from .serializers import (
    BoardSerializer, CommentSerializer, CommentWriteSerializer,
    PostDetailSerializer, PostListQuerySerializer, PostListSerializer, PostWriteSerializer,
    NotificationSerializer, PublicUserSerializer, TagSerializer, UserCommentSerializer,
)


class BoardViewSet(ReadOnlyModelViewSet):
    """按网址标识查板块；板块写入继续只在 Django Admin 开放，路由不提供写方法。"""

    queryset = Board.objects.annotate(post_count=Count('posts')).order_by('sort_order', 'id')
    serializer_class = BoardSerializer
    permission_classes = [AllowAny]
    lookup_field = 'slug'


class PostViewSet(CreateModelMixin, UpdateModelMixin, DestroyModelMixin, ReadOnlyModelViewSet):
    """帖子阅读公开，创建需登录，改删仅作者；评论在详情动作上独立分页和写入。"""

    permission_classes = [IsAuthorOrReadOnly]

    def get_queryset(self):
        """用关联查询和聚合计数避免每条帖子额外查询作者、板块、评论与互动数量。"""
        queryset = Post.objects.select_related('author', 'board')
        if self.action != 'comments':
            # 评论入口只借用帖子做归属校验，不序列化帖子，因此不做标签预取。
            queryset = queryset.prefetch_related(
                Prefetch('tags', queryset=Tag.objects.only('id', 'name')),
            )
        queryset = queryset.annotate(
            comment_count=Count('comments', distinct=True),
            like_count=Count('interactions', filter=Q(interactions__kind=PostInteraction.LIKE), distinct=True),
            favorite_count=Count('interactions', filter=Q(interactions__kind=PostInteraction.FAVORITE), distinct=True),
        ).order_by('-is_pinned', '-created_at', '-id')
        queryset = self._annotate_personal_state(queryset)
        if self.action in ('list', 'comments'):
            # 列表和评论入口都不需要读取可能很长的帖子正文。
            queryset = queryset.defer('content')
        if self.action == 'list':
            parameters = PostListQuerySerializer(data=self.request.query_params)
            parameters.is_valid(raise_exception=True)
            board_slug = parameters.validated_data.get('board')
            if board_slug:
                queryset = queryset.filter(board__slug=board_slug)
            author_id = parameters.validated_data.get('author')
            if author_id:
                queryset = queryset.filter(author_id=author_id)
            keyword = (parameters.validated_data.get('q') or '').strip()
            if keyword:
                # 标题和正文任一命中即可；icontains 参数化查询，不会拼接原始 SQL。
                queryset = queryset.filter(Q(title__icontains=keyword) | Q(content__icontains=keyword))
            tag_name = (parameters.validated_data.get('tag') or '').strip()
            if tag_name:
                # 标签筛选不区分大小写，与标签唯一约束保持一致。
                queryset = queryset.filter(tags__name__iexact=tag_name)
            if parameters.validated_data.get('favorited'):
                # 用 EXISTS 过滤而不是 JOIN，避免影响上面的点赞/收藏聚合计数。
                if not self.request.user.is_authenticated:
                    raise NotAuthenticated('登录后才能查看收藏。')
                queryset = queryset.filter(Exists(PostInteraction.objects.filter(
                    post_id=OuterRef('pk'), user=self.request.user, kind=PostInteraction.FAVORITE,
                )))
        return queryset

    def _annotate_personal_state(self, queryset):
        """当前用户是否已点赞/收藏；匿名请求统一为 False，不暴露任何个人状态。"""
        user = self.request.user
        if user.is_authenticated:
            return queryset.annotate(
                is_liked=Exists(PostInteraction.objects.filter(
                    post_id=OuterRef('pk'), user=user, kind=PostInteraction.LIKE,
                )),
                is_favorited=Exists(PostInteraction.objects.filter(
                    post_id=OuterRef('pk'), user=user, kind=PostInteraction.FAVORITE,
                )),
            )
        return queryset.annotate(
            is_liked=Value(False, output_field=BooleanField()),
            is_favorited=Value(False, output_field=BooleanField()),
        )

    def get_serializer_class(self):
        """读契约与写契约分离：写入用白名单序列化器，输出仍回到公开字段结构。"""
        if self.action in ('create', 'update', 'partial_update'):
            return PostWriteSerializer
        return PostDetailSerializer if self.action == 'retrieve' else PostListSerializer

    def retrieve(self, request, *args, **kwargs):
        """每次详情访问都累加浏览量，并让响应中的计数与数据库保持一致。"""
        instance = self.get_object()
        # F() 表达式把自增放到数据库执行，避免并发请求读到旧值后互相覆盖。
        Post.objects.filter(pk=instance.pk).update(view_count=F('view_count') + 1)
        instance.refresh_from_db(fields=['view_count'])
        serializer = self.get_serializer(instance)
        return Response(serializer.data)

    def perform_create(self, serializer):
        """作者强制取登录用户；标签在帖子保存后建立关联，失败不会留下半成品。"""
        tag_names = serializer.validated_data.pop('tags', [])
        post = Post(author=self.request.user, **serializer.validated_data)
        self._run_model_validation(post)
        post.save()
        self._sync_tags(post, tag_names)
        serializer.instance = post

    def perform_update(self, serializer):
        """白名单不含作者和管理字段；标签可选，未提交时保持原有标签。"""
        has_tags = 'tags' in serializer.validated_data
        tag_names = serializer.validated_data.pop('tags', [])
        post = serializer.instance
        for field, value in serializer.validated_data.items():
            setattr(post, field, value)
        self._run_model_validation(post)
        post.save()
        if has_tags:
            self._sync_tags(post, tag_names)
        serializer.instance = post

    @staticmethod
    def _sync_tags(post, names):
        """复用大小写不敏感的已有标签，新名称才创建；整体替换当前帖子的标签。"""
        tags = []
        for name in names:
            tag = Tag.objects.filter(name__iexact=name).first()
            if tag is None:
                tag = Tag.objects.create(name=name)
            tags.append(tag)
        post.tags.set(tags)

    @staticmethod
    def _run_model_validation(instance):
        """把 Django 模型校验错误转换为 DRF 的 400 字段错误，供前端逐项回显。"""
        try:
            instance.full_clean()
        except DjangoValidationError as error:
            raise DRFValidationError(error.message_dict) from error

    def _detail_response(self, instance, response_status):
        """写入成功后重新走带聚合的查询集，保证作者、板块与评论数结构和阅读接口一致。"""
        refreshed = self.get_queryset().get(pk=instance.pk)
        serializer = PostDetailSerializer(refreshed, context=self.get_serializer_context())
        return Response(serializer.data, status=response_status)

    def create(self, request, *args, **kwargs):
        """覆盖默认创建，避免写入序列化器的 slug 字符串直接作为板块响应结构。"""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        return self._detail_response(serializer.instance, status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        """更新同样回详情结构，PATCH 与全量 PUT 共用同一套校验。"""
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        self.perform_update(serializer)
        return self._detail_response(serializer.instance, status.HTTP_200_OK)

    @action(detail=True, methods=['post'])
    def like(self, request, *args, **kwargs):
        """点赞切换：已有记录则取消；返回当前用户状态与最新计数，供前端直接替换。"""
        return self._toggle_interaction(request, PostInteraction.LIKE)

    @action(detail=True, methods=['post'])
    def favorite(self, request, *args, **kwargs):
        """收藏切换；收藏列表通过 `GET /api/posts/?favorited=1` 读取当前用户数据。"""
        return self._toggle_interaction(request, PostInteraction.FAVORITE)

    def _toggle_interaction(self, request, kind):
        """统一处理点赞与收藏；唯一约束保证重复记录不会累积。"""
        post = self.get_object()
        interaction = PostInteraction.objects.filter(
            user=request.user, post=post, kind=kind,
        ).first()
        if interaction:
            interaction.delete()
            if kind == PostInteraction.LIKE:
                # 取消点赞时同步收回通知，避免接收人看到已经失效的互动。
                Notification.objects.filter(
                    recipient=post.author, actor=request.user, post=post, kind=Notification.LIKE,
                ).delete()
        else:
            PostInteraction.objects.create(user=request.user, post=post, kind=kind)
            if kind == PostInteraction.LIKE and post.author_id != request.user.id:
                # 重复点赞切换后重新点赞只保留一条未读通知。
                Notification.objects.get_or_create(
                    recipient=post.author, actor=request.user, post=post, kind=Notification.LIKE,
                )
        return Response(self._interaction_state(post, request.user))

    @staticmethod
    def _interaction_state(post, user):
        """只回四种状态字段，前端无需再单独请求详情。"""
        return {
            'is_liked': PostInteraction.objects.filter(user=user, post=post, kind=PostInteraction.LIKE).exists(),
            'like_count': PostInteraction.objects.filter(post=post, kind=PostInteraction.LIKE).count(),
            'is_favorited': PostInteraction.objects.filter(user=user, post=post, kind=PostInteraction.FAVORITE).exists(),
            'favorite_count': PostInteraction.objects.filter(post=post, kind=PostInteraction.FAVORITE).count(),
        }

    @action(detail=True, methods=['get', 'post'])
    def comments(self, request, *args, **kwargs):
        """GET 分页读取评论；POST 在当前帖子下创建评论，帖子不存在时统一 404。"""
        post = self.get_object()
        if request.method.lower() == 'post':
            serializer = CommentWriteSerializer(data=request.data, context=self.get_serializer_context())
            serializer.is_valid(raise_exception=True)
            # 父评论编号只用于定位同帖顶级评论；不存在或跨帖时给出字段错误。
            parent_id = serializer.validated_data.pop('parent_id', None)
            parent = None
            if parent_id:
                parent = Comment.objects.filter(pk=parent_id, post=post).first()
                if parent is None:
                    raise DRFValidationError({'parent': ['只能回复当前帖子下存在的评论。']})
            # 帖子来自网址、作者来自登录态，客户端无法指定这两个外键。
            comment = Comment(post=post, author=request.user, parent=parent, **serializer.validated_data)
            try:
                # 显式复用 Comment.clean 的空白内容与回复关系校验，禁止 bulk 绕过。
                comment.full_clean()
            except DjangoValidationError as error:
                raise DRFValidationError(error.message_dict) from error
            comment.save()
            # 回复只通知被回复的评论作者；顶级评论通知帖子作者。自己回复自己不通知。
            recipient = parent.author if parent else post.author
            if recipient.id != request.user.id:
                Notification.objects.create(
                    recipient=recipient, actor=request.user, post=post,
                    comment=comment, kind=Notification.COMMENT,
                )
            output = CommentSerializer(comment, context=self.get_serializer_context())
            return Response(output.data, status=status.HTTP_201_CREATED)

        # 分页只统计顶级评论，二级回复随父评论一次预取，避免出现回复被拆到下一页。
        comments = Comment.objects.filter(post_id=post.pk, parent__isnull=True).select_related('author').prefetch_related(
            Prefetch('replies', queryset=Comment.objects.select_related('author').order_by('created_at', 'id')),
        ).order_by('created_at', 'id')
        page = self.paginate_queryset(comments)
        serializer = CommentSerializer(page, many=True, context=self.get_serializer_context())
        return self.get_paginated_response(serializer.data)


class TagViewSet(ReadOnlyModelViewSet):
    """公开标签列表，按使用次数从多到少；标签新增只随发帖产生，不开放独立写接口。"""

    queryset = Tag.objects.annotate(post_count=Count('posts')).order_by('-post_count', 'name', 'id')
    serializer_class = TagSerializer
    permission_classes = [AllowAny]


class NotificationViewSet(ReadOnlyModelViewSet):
    """当前登录用户的通知；列表、未读数、单条已读和全部已读都在这里。"""

    serializer_class = NotificationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """只允许读取发给自己的通知，并预取触发人和帖子，避免逐条查询。"""
        return Notification.objects.filter(recipient=self.request.user).select_related('actor', 'post', 'comment')

    @action(detail=False)
    def unread_count(self, request, *args, **kwargs):
        """导航栏轮询使用，只返回一个整数，避免拉取整页通知。"""
        return Response({'count': self.get_queryset().filter(is_read=False).count()})

    @action(detail=True, methods=['post'])
    def read(self, request, *args, **kwargs):
        """单条标记已读；重复点击幂等，同时回传剩余未读数。"""
        notification = self.get_object()
        if not notification.is_read:
            notification.is_read = True
            notification.save(update_fields=['is_read'])
        count = self.get_queryset().filter(is_read=False).count()
        return Response({'id': notification.pk, 'is_read': True, 'unread_count': count})

    @action(detail=False, methods=['post'], url_path='read-all')
    def read_all(self, request, *args, **kwargs):
        """把当前用户所有未读通知一次性标为已读，返回本次影响条数。"""
        marked = self.get_queryset().filter(is_read=False).update(is_read=True)
        return Response({'marked': marked, 'unread_count': 0})


class UserViewSet(ReadOnlyModelViewSet):
    """公开用户主页；只展示昵称、简介、头像和内容数量，停用账号不出现在接口中。"""

    serializer_class = PublicUserSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        """聚合发帖与评论数量，用户主页和评论动作共用；避免逐行统计。"""
        return get_user_model().objects.filter(is_active=True).annotate(
            post_count=Count('posts', distinct=True),
            comment_count=Count('comments', distinct=True),
        )

    @action(detail=True)
    def comments(self, request, *args, **kwargs):
        """该用户发表的评论，按最新优先分页；附带帖子标题便于返回原讨论。"""
        user = self.get_object()
        comments = Comment.objects.filter(author=user).select_related('post').order_by('-created_at', '-id')
        page = self.paginate_queryset(comments)
        serializer = UserCommentSerializer(page, many=True)
        return self.get_paginated_response(serializer.data)
