"""使用 Unfold 展示论坛后台，保留原有搜索、筛选和模型表单校验。"""

from django.contrib import admin
from unfold.admin import ModelAdmin

from .models import Board, Comment, Post


@admin.register(Board)
class BoardAdmin(ModelAdmin):
    """按名称或网址标识查找板块，创建时间只读。"""

    list_display = ('name', 'slug', 'sort_order', 'created_at')
    search_fields = ('name', 'slug', 'description')
    readonly_fields = ('created_at',)


@admin.register(Post)
class PostAdmin(ModelAdmin):
    """管理员可管理内容和推荐标记，浏览量由后续接口维护。"""

    list_display = ('title', 'board', 'author', 'is_pinned', 'is_featured', 'view_count', 'created_at')
    list_filter = ('board', 'is_pinned', 'is_featured')
    search_fields = ('title', 'content', 'author__username')
    autocomplete_fields = ('board', 'author')
    list_select_related = ('board', 'author')
    readonly_fields = ('view_count', 'created_at', 'updated_at')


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
