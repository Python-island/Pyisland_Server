"""使用 Unfold 展示论坛后台，保留原有搜索、筛选和模型表单校验。"""

from django.contrib import admin
from unfold.admin import ModelAdmin

from .models import Board, Comment, Notification, Post, PostInteraction, Tag


@admin.register(Board)
class BoardAdmin(ModelAdmin):
    """按名称或网址标识查找板块，创建时间只读。"""

    list_display = ('name', 'slug', 'sort_order', 'created_at')
    search_fields = ('name', 'slug', 'description')
    readonly_fields = ('created_at',)


@admin.register(Tag)
class TagAdmin(ModelAdmin):
    """标签随发帖自动创建；后台可改名或清理，帖子关联随之更新。"""

    list_display = ('name', 'created_at')
    search_fields = ('name',)
    readonly_fields = ('created_at',)


@admin.register(Post)
class PostAdmin(ModelAdmin):
    """管理员可管理内容和推荐标记，浏览量由后续接口维护。"""

    list_display = ('title', 'board', 'author', 'is_pinned', 'is_featured', 'view_count', 'created_at')
    list_filter = ('board', 'is_pinned', 'is_featured')
    search_fields = ('title', 'content', 'author__username')
    autocomplete_fields = ('board', 'author', 'tags')
    list_select_related = ('board', 'author')
    readonly_fields = ('view_count', 'created_at', 'updated_at')


@admin.register(PostInteraction)
class PostInteractionAdmin(ModelAdmin):
    """只读查看点赞与收藏记录，人工排查异常数据；写入仍走论坛接口。"""

    list_display = ('user', 'post', 'kind', 'created_at')
    list_filter = ('kind',)
    search_fields = ('user__username', 'post__title')
    autocomplete_fields = ('user', 'post')
    list_select_related = ('user', 'post')
    readonly_fields = ('user', 'post', 'kind', 'created_at')

    def has_add_permission(self, request):
        """互动记录只能由用户操作产生，后台不手工新增。"""
        return False


@admin.register(Notification)
class NotificationAdmin(ModelAdmin):
    """通知由业务动作产生，后台只读查看，不手工新增或修改。"""

    list_display = ('recipient', 'actor', 'kind', 'post', 'is_read', 'created_at')
    list_filter = ('kind', 'is_read')
    search_fields = ('recipient__username', 'actor__username', 'post__title')
    autocomplete_fields = ('recipient', 'actor', 'post', 'comment')
    list_select_related = ('recipient', 'actor', 'post')
    readonly_fields = ('recipient', 'actor', 'post', 'comment', 'kind', 'is_read', 'created_at')

    def has_add_permission(self, request):
        """通知只能由评论或点赞触发。"""
        return False


@admin.register(Comment)
class CommentAdmin(ModelAdmin):
    """展示评论关系；已有评论的所属帖子固定，避免破坏回复结构。"""

    list_display = ('content', 'post', 'author', 'parent', 'created_at')
    list_filter = ('post__board',)
    search_fields = ('content', 'author__username', 'post__title')
    autocomplete_fields = ('post', 'author', 'parent')
    list_select_related = ('post', 'author', 'parent')
    readonly_fields = ('created_at',)

    def get_readonly_fields(self, request, obj=None):
        """创建时可以选帖子，保存后只允许修改评论内容或回复对象。"""
        if obj is not None:
            return (*self.readonly_fields, 'post')
        return self.readonly_fields
