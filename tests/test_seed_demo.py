"""验证演示数据命令可重复执行，并且不会覆盖内容或创建可登录账号。"""

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError

from forum.models import Board, Comment, Post


def test_seed_is_repeatable_and_preserves_edits(db, settings, django_user_model):
    """重复执行保留管理员修改过的正文，板块和评论不会重复。"""
    settings.DEBUG = True
    call_command('seed_demo')
    post = Post.objects.first()
    post.content = '管理员已经编辑过的正文。'
    post.save()
    call_command('seed_demo')
    post.refresh_from_db()
    assert post.content == '管理员已经编辑过的正文。'
    assert (Board.objects.count(), Post.objects.count(), Comment.objects.count()) == (2, 2, 2)
    author = django_user_model.objects.get(username='pyisland_demo')
    assert not author.has_usable_password()
    assert not author.is_active
    assert not author.is_staff


def test_seed_is_disabled_outside_debug(db, settings):
    """正式环境不能误执行本地演示数据初始化。"""
    settings.DEBUG = False
    with pytest.raises(CommandError):
        call_command('seed_demo')
    assert not Board.objects.exists()


def test_seed_does_not_repurpose_existing_account(db, settings, django_user_model):
    """保留同名现有账号，不把别人的账号拿来充当演示作者。"""
    settings.DEBUG = True
    existing = django_user_model.objects.create_user(username='pyisland_demo', password='Existing-Test2026!')
    with pytest.raises(CommandError):
        call_command('seed_demo')
    existing.refresh_from_db()
    assert existing.is_active
    assert existing.check_password('Existing-Test2026!')
    assert not Board.objects.exists()
