"""为本地 Admin 验收创建少量演示数据，重复执行不会覆盖已有内容。"""

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from forum.models import Board, Comment, Post


class Command(BaseCommand):
    """只在调试环境提供演示板块、帖子与评论。"""

    help = '创建本地演示数据；演示作者不可登录，重复执行不覆盖内容。'

    @transaction.atomic
    def handle(self, *args, **options):
        """用一个事务保证演示数据要么全部建立，要么全部回滚。"""
        if not settings.DEBUG:
            raise CommandError('演示数据命令仅限 DEBUG=True 的本地开发环境。')

        author, created = get_user_model().objects.get_or_create(
            username='pyisland_demo', defaults={'is_active': False, 'bio': '用于本地演示的论坛作者。'},
        )
        if created:
            # 不内置可登录的演示密码，更不为演示用户授予管理员权限。
            author.set_unusable_password()
            author.full_clean()
            author.save()
        elif author.has_usable_password() or author.is_active or author.is_staff or author.is_superuser:
            raise CommandError('pyisland_demo 用户名已被其他账号使用，请先核实，不覆盖该账号。')

        for name, slug, description, title, content, order in (
            ('站务公告', 'announcements', '论坛公告、使用说明与建设进度。', '欢迎来到 Pyisland', '这里是 Pyisland 论坛。欢迎分享知识，也请尊重每一位参与讨论的人。', 0),
            ('交流讨论', 'general', '交流编程经验，分享学习过程中的发现。', '你正在学习什么？', '可以聊聊你最近在学习的技术，以及遇到的问题。', 10),
        ):
            board, _ = Board.objects.get_or_create(
                slug=slug, defaults={'name': name, 'description': description, 'sort_order': order},
            )
            post, _ = Post.objects.get_or_create(
                board=board, author=author, title=title, defaults={'content': content},
            )
            Comment.objects.get_or_create(post=post, author=author, content='这是用于检查帖子与评论关联的演示评论。')

        self.stdout.write(self.style.SUCCESS('演示数据已就绪：2 个板块及各自的演示帖子、评论；未覆盖已有内容。'))
