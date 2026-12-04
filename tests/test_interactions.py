"""点赞与收藏接口测试：切换、计数、个人状态、收藏列表与级联清理。"""

import pytest
from django.db import IntegrityError, transaction
from rest_framework_simplejwt.tokens import RefreshToken

from forum.models import Post, PostInteraction


def login_as(client, user):
    """签发访问令牌，模拟真实登录用户。"""
    token = RefreshToken.for_user(user)
    client.defaults['HTTP_AUTHORIZATION'] = f'Bearer {token.access_token}'


@pytest.fixture
def other_user(django_user_model):
    """点赞/收藏的普通用户，默认不是帖子作者。"""
    return django_user_model.objects.create_user(username='bob', password='测试口令-Test2026!')


def test_like_toggle_returns_count_and_persists_once(client, post, other_user):
    """第一次点赞创建记录，第二次取消并删除；重复操作不会留下多条。"""
    login_as(client, other_user)
    first = client.post(f'/api/posts/{post.pk}/like/')
    assert first.status_code == 200
    assert first.json() == {
        'is_liked': True, 'like_count': 1, 'is_favorited': False, 'favorite_count': 0,
    }
    assert PostInteraction.objects.filter(post=post, kind=PostInteraction.LIKE).count() == 1

    second = client.post(f'/api/posts/{post.pk}/like/')
    assert second.status_code == 200
    assert second.json()['is_liked'] is False and second.json()['like_count'] == 0
    assert not PostInteraction.objects.filter(post=post, kind=PostInteraction.LIKE).exists()


def test_favorite_toggle_and_favorites_list_only_returns_own(client, post, author, other_user, board):
    """收藏切换正常；收藏列表只包含当前用户收藏的帖子，匿名访问返回 401。"""
    login_as(client, other_user)
    response = client.post(f'/api/posts/{post.pk}/favorite/')
    assert response.status_code == 200 and response.json()['is_favorited'] is True

    other_post = Post.objects.create(board=board, author=author, title='没收藏的帖子', content='正文')
    favorites = client.get('/api/posts/', {'favorited': 1}).json()
    assert favorites['count'] == 1 and favorites['results'][0]['id'] == post.pk
    assert favorites['results'][0]['is_favorited'] is True
    assert other_post.pk not in [item['id'] for item in favorites['results']]

    client.defaults.pop('HTTP_AUTHORIZATION')
    assert client.get('/api/posts/', {'favorited': 1}).status_code == 401
    assert client.get('/api/posts/', {'favorited': 'maybe'}).status_code == 400


def test_anonymous_cannot_like_or_favorite(client, post):
    """匿名写互动一律 401，数据库不产生记录。"""
    assert client.post(f'/api/posts/{post.pk}/like/').status_code == 401
    assert client.post(f'/api/posts/{post.pk}/favorite/').status_code == 401
    assert PostInteraction.objects.count() == 0


def test_counts_and_personal_flags_in_list_and_detail(client, post, author, other_user):
    """计数对所有人公开；is_liked/is_favorited 只反映当前用户，匿名统一为 false。"""
    login_as(client, author)
    client.post(f'/api/posts/{post.pk}/like/')
    login_as(client, other_user)
    client.post(f'/api/posts/{post.pk}/like/')
    client.post(f'/api/posts/{post.pk}/favorite/')

    client.defaults.pop('HTTP_AUTHORIZATION')
    anonymous = client.get(f'/api/posts/{post.pk}/').json()
    assert anonymous['like_count'] == 2 and anonymous['favorite_count'] == 1
    assert anonymous['is_liked'] is False and anonymous['is_favorited'] is False

    login_as(client, author)
    mine = client.get('/api/posts/').json()['results'][0]
    assert mine['like_count'] == 2 and mine['favorite_count'] == 1
    assert mine['is_liked'] is True and mine['is_favorited'] is False

    login_as(client, other_user)
    theirs = client.get(f'/api/posts/{post.pk}/').json()
    assert theirs['is_liked'] is True and theirs['is_favorited'] is True


def test_interaction_unique_constraint_and_post_delete_cleanup(post, author, other_user):
    """同一用户同一帖子同一种行为不能重复；删帖时互动记录随帖子删除。"""
    PostInteraction.objects.create(user=other_user, post=post, kind=PostInteraction.LIKE)
    with pytest.raises(IntegrityError), transaction.atomic():
        PostInteraction.objects.create(user=other_user, post=post, kind=PostInteraction.LIKE)

    post.delete()
    assert not PostInteraction.objects.exists()
