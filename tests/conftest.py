"""测试数据只在 pytest-django 的隔离测试数据库中创建。"""

import pytest

from forum.models import Board, Post


@pytest.fixture
def author(db, django_user_model):
    """普通作者不具备后台管理权限，口令仅用于隔离测试。"""
    return django_user_model.objects.create_user(username='alice', password='测试口令-Test2026!')


@pytest.fixture
def board(db):
    """提供一个可写入帖子的板块。"""
    return Board.objects.create(name='测试讨论', slug='testing')


@pytest.fixture
def post(board, author):
    """默认帖子关联上面独立创建的板块和作者。"""
    return Post.objects.create(board=board, author=author, title='模型测试', content='用于测试的正文。')
