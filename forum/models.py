"""论坛核心模型；关系校验由 Admin 表单或显式 full_clean() 执行。"""

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxLengthValidator
from django.db import models
from django.db.models.functions import Lower


class Board(models.Model):
    """板块用于组织帖子，排序值越小越靠前。"""

    name = models.CharField('名称', max_length=50, unique=True)
    slug = models.SlugField('网址标识', max_length=80, unique=True, help_text='使用英文字母、数字、短横线或下划线。')
    description = models.TextField('简介', blank=True, max_length=500, validators=[MaxLengthValidator(500)])
    sort_order = models.PositiveIntegerField('排序', default=0)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)

    class Meta:
        verbose_name = '板块'
        verbose_name_plural = '板块'
        # 主键作为次级排序键，避免相同排序值导致分页顺序不稳定。
        ordering = ('sort_order', 'id')

    def __str__(self):
        """在后台外键选择框中显示板块名称。"""
        return self.name


class Tag(models.Model):
    """标签用于跨板块组织主题；名称不区分大小写唯一，展示时保留用户输入的大小写。"""

    name = models.CharField('名称', max_length=30, unique=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)

    class Meta:
        verbose_name = '标签'
        verbose_name_plural = '标签'
        ordering = ('name', 'id')
        constraints = [
            # 数据库层再保证 Django、django 不能同时存在，避免仅靠前端去重。
            models.UniqueConstraint(Lower('name'), name='tag_name_ci_unique'),
        ]

    def __str__(self):
        """后台和下拉框直接显示标签名。"""
        return self.name


class Post(models.Model):
    """帖子只存储 Markdown 原文，渲染与消毒在后续展示阶段完成。"""

    title = models.CharField('标题', max_length=200)
    content = models.TextField('正文', max_length=100_000, validators=[MaxLengthValidator(100_000)])
    # PROTECT 防止删除板块或用户时连带清空讨论；停用用户使用 is_active。
    board = models.ForeignKey(Board, on_delete=models.PROTECT, related_name='posts', verbose_name='所属板块')
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='posts', verbose_name='作者')
    # 标签是跨板块的主题索引；删帖只解除关联，标签本身保留给其他帖子使用。
    tags = models.ManyToManyField(Tag, blank=True, related_name='posts', verbose_name='标签')
    view_count = models.PositiveBigIntegerField('浏览量', default=0, editable=False)
    is_pinned = models.BooleanField('置顶', default=False)
    is_featured = models.BooleanField('加精', default=False)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        verbose_name = '帖子'
        verbose_name_plural = '帖子'
        ordering = ('-is_pinned', '-created_at', '-id')
        indexes = [models.Index(fields=('board', '-created_at', '-id'), name='post_board_created_idx')]

    def __str__(self):
        """显示帖子标题，便于后台识别关联记录。"""
        return self.title

    def clean(self):
        """拒绝只包含空白的标题和正文。"""
        super().clean()
        errors = {}
        if not (self.title or '').strip():
            errors['title'] = '标题不能为空或只包含空白。'
        if not (self.content or '').strip():
            errors['content'] = '正文不能为空或只包含空白。'
        if errors:
            raise ValidationError(errors)


class PostInteraction(models.Model):
    """点赞与收藏共用一张表，用 kind 区分；唯一约束保证一人一帖同一行为只有一条记录。"""

    LIKE = 'like'
    FAVORITE = 'favorite'
    KIND_CHOICES = [(LIKE, '点赞'), (FAVORITE, '收藏')]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='post_interactions', verbose_name='用户')
    post = models.ForeignKey('Post', on_delete=models.CASCADE, related_name='interactions', verbose_name='帖子')
    kind = models.CharField('类型', max_length=10, choices=KIND_CHOICES)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)

    class Meta:
        verbose_name = '帖子互动'
        verbose_name_plural = '帖子互动'
        ordering = ('-created_at', '-id')
        constraints = [
            models.UniqueConstraint(fields=('user', 'post', 'kind'), name='post_interaction_unique'),
        ]
        indexes = [models.Index(fields=('user', 'kind', '-created_at'), name='interaction_user_kind_idx')]

    def __str__(self):
        """后台显示互动类型与目标，便于排查重复记录。"""
        return f'{self.user} {self.get_kind_display()} {self.post_id}'


class Notification(models.Model):
    """站内通知：评论或点赞触发，接收人只会看到发给自己的记录。"""

    COMMENT = 'comment'
    LIKE = 'like'
    KIND_CHOICES = [(COMMENT, '评论'), (LIKE, '点赞')]

    recipient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='notifications', verbose_name='接收人')
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='sent_notifications', verbose_name='触发人')
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='notifications', verbose_name='帖子')
    # 评论被删除后通知仍保留帖子语境，只把评论摘要置空。
    comment = models.ForeignKey('Comment', on_delete=models.SET_NULL, null=True, blank=True, related_name='notifications', verbose_name='评论')
    kind = models.CharField('类型', max_length=10, choices=KIND_CHOICES)
    is_read = models.BooleanField('已读', default=False)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)

    class Meta:
        verbose_name = '通知'
        verbose_name_plural = '通知'
        ordering = ('-created_at', '-id')
        indexes = [models.Index(fields=('recipient', 'is_read', '-created_at'), name='notification_recipient_idx')]
        constraints = [
            # 同一个人对同一帖子的点赞只保留一条通知；评论按条记录，不加此约束。
            models.UniqueConstraint(
                fields=('recipient', 'actor', 'post', 'kind'),
                condition=models.Q(kind='like'), name='notification_like_unique',
            ),
        ]

    def __str__(self):
        """后台显示接收人与通知类型。"""
        return f'{self.recipient} <- {self.actor} {self.get_kind_display()}'


class Comment(models.Model):
    """评论支持两级结构：顶级评论可直接回复，二级回复不能再被回复。"""

    content = models.TextField('正文', max_length=10_000, validators=[MaxLengthValidator(10_000)])
    # 帖子删除后评论失去语境，因此随帖子级联删除；作者则受到保护。
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='comments', verbose_name='所属帖子')
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='comments', verbose_name='作者')
    # 删除父评论只解除回复关系，保留其他用户已经发表的回复。
    parent = models.ForeignKey('self', on_delete=models.SET_NULL, null=True, blank=True, related_name='replies', verbose_name='回复的评论')
    created_at = models.DateTimeField('创建时间', auto_now_add=True)

    class Meta:
        verbose_name = '评论'
        verbose_name_plural = '评论'
        ordering = ('created_at', 'id')
        indexes = [models.Index(fields=('post', 'created_at', 'id'), name='comment_post_created_idx')]
        constraints = [
            # 自引用也在数据库层拦截；跨帖子和层级限制需要业务校验。
            models.CheckConstraint(condition=~models.Q(id=models.F('parent_id')), name='comment_parent_not_self'),
        ]

    def __str__(self):
        """只取正文摘要，避免后台下拉列表过长。"""
        return self.content[:40]

    def clean(self):
        """保证回复不跨帖子、不形成循环，也不超过两级。"""
        super().clean()
        errors = {}
        if not (self.content or '').strip():
            errors['content'] = '评论不能为空或只包含空白。'

        if self.pk:
            original_post_id = type(self).objects.filter(pk=self.pk).values_list('post_id', flat=True).first()
            if original_post_id is not None and original_post_id != self.post_id:
                errors['post'] = '已发布的评论不能移动到其他帖子。'

        if self.parent_id:
            if self.pk == self.parent_id:
                errors['parent'] = '评论不能回复自己。'
            else:
                # 无效外键由字段校验报告，这里不直接访问 self.parent，避免抛出 DoesNotExist。
                parent = type(self).objects.filter(pk=self.parent_id).only('post_id', 'parent_id').first()
                if parent is not None:
                    if parent.post_id != self.post_id:
                        errors['parent'] = '只能回复同一帖子下的评论。'
                    elif parent.parent_id is not None:
                        errors['parent'] = '回复最多支持两级，请回复顶级评论。'
                if self.pk and self.replies.exists():
                    errors['parent'] = '已有回复的顶级评论不能改为其他评论的回复。'

        if errors:
            raise ValidationError(errors)
