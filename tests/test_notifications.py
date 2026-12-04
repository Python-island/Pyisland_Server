"""通知测试：评论/点赞触发、取消点赞收回、接收人隔离、未读数与已读操作。"""

import pytest
from rest_framework_simplejwt.tokens import RefreshToken

from forum.models import Comment, Notification, PostInteraction

pytestmark = pytest.mark.django_db


def login_as(client, user):
    """签发访问令牌，模拟真实登录用户。"""
    token = RefreshToken.for_user(user)
    client.defaults['HTTP_AUTHORIZATION'] = f'Bearer {token.access_token}'


@pytest.fixture
def other_user(django_user_model):
    """评论或点赞的普通用户，默认不是帖子作者。"""
    return django_user_model.objects.create_user(username='bob', password='测试口令-Test2026!')


def test_comment_notifies_post_author_but_not_self(client, post, author, other_user):
    """他人评论生成一条评论通知；作者评论自己的帖子不通知。"""
    login_as(client, other_user)
    response = client.post(f'/api/posts/{post.pk}/comments/', {'content': '很有帮助的讨论'}, content_type='application/json')
    assert response.status_code == 201
    notification = Notification.objects.get()
    assert notification.recipient_id == author.pk and notification.actor_id == other_user.pk
    assert notification.kind == Notification.COMMENT
    assert notification.comment_id == response.json()['id'] and notification.is_read is False

    login_as(client, author)
    client.post(f'/api/posts/{post.pk}/comments/', {'content': '作者自己的补充'}, content_type='application/json')
    assert Notification.objects.count() == 1


def test_like_notification_is_unique_and_removed_on_unlike(client, post, author, other_user):
    """点赞生成一条通知；取消点赞收回；多次切换不会留下重复记录；收藏不通知。"""
    login_as(client, other_user)
    assert client.post(f'/api/posts/{post.pk}/like/').status_code == 200
    assert Notification.objects.filter(kind=Notification.LIKE).count() == 1

    # 取消再点赞仍只有一条，唯一约束与 get_or_create 共同保证。
    client.post(f'/api/posts/{post.pk}/like/')
    assert Notification.objects.filter(kind=Notification.LIKE).count() == 0
    client.post(f'/api/posts/{post.pk}/like/')
    assert Notification.objects.filter(kind=Notification.LIKE).count() == 1

    client.post(f'/api/posts/{post.pk}/favorite/')
    assert Notification.objects.count() == 1

    login_as(client, author)
    client.post(f'/api/posts/{post.pk}/like/')
    assert Notification.objects.filter(recipient=author).count() == 1


def test_notification_list_is_private_and_has_public_fields(client, post, author, other_user):
    """通知列表只返回发给自己的记录；触发人只暴露公开身份，匿名访问 401。"""
    Notification.objects.create(recipient=author, actor=other_user, post=post, kind=Notification.LIKE)
    Comment.objects.create(post=post, author=other_user, content='评论内容')
    comment = Comment.objects.filter(post=post).first()
    Notification.objects.create(
        recipient=author, actor=other_user, post=post, comment=comment, kind=Notification.COMMENT,
    )

    login_as(client, other_user)
    assert client.get('/api/notifications/').json()['count'] == 0

    login_as(client, author)
    page = client.get('/api/notifications/').json()
    assert page['count'] == 2
    item = page['results'][0]
    assert set(item) == {'id', 'kind', 'actor', 'post_id', 'post_title', 'comment_excerpt', 'is_read', 'created_at'}
    assert set(item['actor']) == {'id', 'username', 'avatar'}
    assert item['post_title'] == post.title and item['comment_excerpt'] == '评论内容'

    client.defaults.pop('HTTP_AUTHORIZATION')
    assert client.get('/api/notifications/').status_code == 401


def test_unread_count_read_one_and_read_all(client, post, author, other_user):
    """未读数只统计本人未读；单条已读幂等，全部已读清零。"""
    for kind in (Notification.LIKE, Notification.COMMENT):
        Notification.objects.create(recipient=author, actor=other_user, post=post, kind=kind)
    login_as(client, author)
    assert client.get('/api/notifications/unread_count/').json() == {'count': 2}

    target = Notification.objects.filter(recipient=author).first()
    response = client.post(f'/api/notifications/{target.pk}/read/')
    assert response.status_code == 200 and response.json()['unread_count'] == 1
    assert client.post(f'/api/notifications/{target.pk}/read/').json()['unread_count'] == 1

    all_read = client.post('/api/notifications/read-all/')
    assert all_read.status_code == 200 and all_read.json() == {'marked': 1, 'unread_count': 0}
    assert client.get('/api/notifications/unread_count/').json() == {'count': 0}


def test_cannot_read_another_users_notification(client, post, author, other_user):
    """通知按接收人隔离，别人的通知编号对当前用户表现为 404。"""
    notification = Notification.objects.create(recipient=author, actor=other_user, post=post, kind=Notification.LIKE)
    login_as(client, other_user)
    assert client.post(f'/api/notifications/{notification.pk}/read/').status_code == 404
    notification.refresh_from_db()
    assert notification.is_read is False


def test_deleting_post_and_like_interaction_cleans_notifications(post, author, other_user):
    """删帖级联删除通知；点赞记录本身也随帖子删除。"""
    Notification.objects.create(recipient=author, actor=other_user, post=post, kind=Notification.LIKE)
    PostInteraction.objects.create(user=other_user, post=post, kind=PostInteraction.LIKE)
    post.delete()
    assert not Notification.objects.exists()
    assert not PostInteraction.objects.exists()
