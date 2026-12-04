"""楼中楼接口测试：两级限制、同帖归属和回复通知对象。"""

import pytest

from forum.models import Comment, Notification, Post

pytestmark = pytest.mark.django_db


@pytest.fixture
def other_user(django_user_model):
    """第二个普通用户，用于验证回复人和通知接收人隔离。"""
    return django_user_model.objects.create_user(username='bob', password='测试口令-Test2026!')


def login_as(client, user):
    """直接写入 JWT，避免每个用例重复走登录接口。"""
    from rest_framework_simplejwt.tokens import RefreshToken

    client.defaults['HTTP_AUTHORIZATION'] = f'Bearer {RefreshToken.for_user(user).access_token}'


def test_create_reply_and_return_it_under_parent(client, post, author, other_user):
    """顶级评论下创建回复，返回值带 parent_id，列表嵌在父评论内。"""
    parent = Comment.objects.create(post=post, author=author, content='父评论')
    login_as(client, other_user)
    response = client.post(
        f'/api/posts/{post.pk}/comments/',
        {'content': '一条回复', 'parent_id': parent.pk},
        content_type='application/json',
    )
    assert response.status_code == 201
    data = response.json()
    assert data['parent_id'] == parent.pk and data['replies'] == []

    listing = client.get(f'/api/posts/{post.pk}/comments/').json()
    assert listing['count'] == 1
    assert listing['results'][0]['id'] == parent.pk
    assert [reply['content'] for reply in listing['results'][0]['replies']] == ['一条回复']


def test_reply_rejects_parent_from_another_post(client, post, author, other_user):
    """父评论必须属于当前帖子，跨帖回复直接 400 且不写库。"""
    other = Post.objects.create(board=post.board, author=author, title='另一帖', content='正文')
    foreign_parent = Comment.objects.create(post=other, author=author, content='别帖评论')
    login_as(client, other_user)
    response = client.post(
        f'/api/posts/{post.pk}/comments/',
        {'content': '跨帖回复', 'parent_id': foreign_parent.pk},
        content_type='application/json',
    )
    assert response.status_code == 400 and 'parent' in response.json()
    assert not Comment.objects.filter(content='跨帖回复').exists()


def test_third_level_reply_is_rejected(client, post, author, other_user):
    """回复一条回复会超过两级，模型校验应在写库前拦截。"""
    parent = Comment.objects.create(post=post, author=author, content='顶级')
    reply = Comment.objects.create(post=post, author=author, content='二级', parent=parent)
    login_as(client, other_user)
    response = client.post(
        f'/api/posts/{post.pk}/comments/',
        {'content': '三级', 'parent_id': reply.pk},
        content_type='application/json',
    )
    assert response.status_code == 400 and 'parent' in response.json()
    assert not Comment.objects.filter(content='三级').exists()


def test_reply_notifies_parent_author_not_post_author(client, post, author, other_user):
    """回复只通知被回复人；帖子作者自己回复他人评论时不给自己发通知。"""
    parent = Comment.objects.create(post=post, author=other_user, content='他人的评论')
    login_as(client, author)
    response = client.post(
        f'/api/posts/{post.pk}/comments/',
        {'content': '楼主回复', 'parent_id': parent.pk},
        content_type='application/json',
    )
    assert response.status_code == 201
    notification = Notification.objects.get()
    assert notification.recipient_id == other_user.pk
    assert notification.actor_id == author.pk
    assert notification.comment_id == response.json()['id']


def test_reply_to_own_comment_does_not_notify(client, post, author, other_user):
    """自己回复自己的评论不产生通知，避免自触发噪音。"""
    parent = Comment.objects.create(post=post, author=other_user, content='自己的评论')
    login_as(client, other_user)
    response = client.post(
        f'/api/posts/{post.pk}/comments/',
        {'content': '补充一句', 'parent_id': parent.pk},
        content_type='application/json',
    )
    assert response.status_code == 201
    assert Notification.objects.count() == 0
