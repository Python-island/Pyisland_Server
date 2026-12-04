"""写接口行为测试：登录限制、字段白名单、对象权限、模型校验与删除策略。"""

import pytest
from rest_framework_simplejwt.tokens import RefreshToken

from forum.models import Comment, Post


def login_as(client, user):
    """为隔离测试中的用户签发访问令牌并写入请求头。"""
    token = RefreshToken.for_user(user)
    client.defaults['HTTP_AUTHORIZATION'] = f'Bearer {token.access_token}'


@pytest.fixture
def other_user(django_user_model):
    """提供与帖子作者不同的普通登录用户。"""
    return django_user_model.objects.create_user(username='bob', password='测试口令-Test2026!')


def test_anonymous_cannot_create_post_or_comment(client, post):
    """匿名写请求一律 401，数据库不新增任何内容。"""
    assert client.post('/api/posts/', {'title': '新帖', 'content': '正文', 'board': post.board.slug},
                       content_type='application/json').status_code == 401
    assert client.post(f'/api/posts/{post.pk}/comments/', {'content': '留言'},
                       content_type='application/json').status_code == 401
    assert Post.objects.count() == 1 and Comment.objects.count() == 0


def test_author_creates_post_with_server_side_identity_and_flags(client, author, board):
    """创建成功返回详情结构；作者由服务端填入，管理字段和伪造作者全部失效。"""
    login_as(client, author)
    payload = {
        'board': board.slug, 'title': '我的新讨论', 'content': '这是正文内容。',
        # 以下字段均不在写入白名单，必须被服务端忽略。
        'author': 999999, 'is_pinned': True, 'is_featured': True, 'view_count': 999,
    }
    response = client.post('/api/posts/', payload, content_type='application/json')
    assert response.status_code == 201
    data = response.json()
    created = Post.objects.get(pk=data['id'])
    assert created.author_id == author.pk
    assert created.is_pinned is False and created.is_featured is False and created.view_count == 0
    # 响应复用阅读详情契约：作者和板块为嵌套对象，且包含评论总数。
    assert data['author'] == {'id': author.pk, 'username': author.username, 'avatar': None}
    assert data['board'] == {'id': board.pk, 'name': board.name, 'slug': board.slug}
    assert data['comment_count'] == 0 and data['content'] == payload['content']


def test_post_create_rejects_missing_fields_and_unknown_board(client, author, board):
    """缺字段由 DRF 拦截，未知板块在 slug 关联查询时拦截，均不写库。"""
    login_as(client, author)
    missing = client.post('/api/posts/', {}, content_type='application/json')
    assert missing.status_code == 400
    assert set(missing.json()) == {'board', 'title', 'content'}
    unknown = client.post('/api/posts/', {'board': 'missing-slug', 'title': '标题', 'content': '正文'},
                          content_type='application/json')
    assert unknown.status_code == 400 and 'board' in unknown.json()
    assert Post.objects.count() == 0


def test_post_create_reuses_model_clean_for_whitespace_content(client, author, board):
    """纯空白正文通过 DRF 后仍被模型 clean 拒绝，证明写接口显式复用了模型校验。"""
    login_as(client, author)
    blank_title = client.post('/api/posts/', {'board': board.slug, 'title': '   ', 'content': '正文'},
                              content_type='application/json')
    assert blank_title.status_code == 400 and 'title' in blank_title.json()
    blank_content = client.post('/api/posts/', {'board': board.slug, 'title': '有效标题', 'content': '   '},
                                content_type='application/json')
    assert blank_content.status_code == 400 and 'content' in blank_content.json()
    assert Post.objects.count() == 0


@pytest.mark.parametrize('method', ['patch', 'put', 'delete'])
def test_anonymous_and_non_author_cannot_touch_other_post(client, post, other_user, admin_user, method):
    """匿名 401、其他普通用户和管理员均 403；管理员只能通过 Admin 管理内容。"""
    anonymous = client.generic(method.upper(), f'/api/posts/{post.pk}/', data='{}', content_type='application/json')
    assert anonymous.status_code == 401
    for user in (other_user, admin_user):
        login_as(client, user)
        response = client.generic(method.upper(), f'/api/posts/{post.pk}/', data='{}', content_type='application/json')
        assert response.status_code == 403
    assert Post.objects.filter(pk=post.pk).exists()


def test_author_can_patch_and_put_own_post_without_changing_identity(client, post, author, board):
    """作者可改自己的帖子；PATCH 部分更新，PUT 全量替换，作者始终无法被篡改。"""
    login_as(client, author)
    patch = client.patch(f'/api/posts/{post.pk}/', {'title': '修改后的标题', 'author': 999999},
                         content_type='application/json')
    assert patch.status_code == 200 and patch.json()['title'] == '修改后的标题'
    post.refresh_from_db()
    assert post.author_id == author.pk and post.content == '用于测试的正文。'
    put = client.put(f'/api/posts/{post.pk}/', {'board': board.slug, 'title': '全量标题', 'content': '全量正文'},
                     content_type='application/json')
    assert put.status_code == 200
    post.refresh_from_db()
    assert post.title == '全量标题' and post.content == '全量正文' and post.author_id == author.pk


def test_author_delete_post_cascades_comments(client, post, author):
    """删帖按预设策略级联清理评论，接口返回 204。"""
    Comment.objects.create(post=post, author=author, content='随帖删除的评论')
    login_as(client, author)
    response = client.delete(f'/api/posts/{post.pk}/')
    assert response.status_code == 204
    assert not Post.objects.filter(pk=post.pk).exists()
    assert not Comment.objects.filter(post_id=post.pk).exists()


def test_detail_view_increments_view_count_per_request(client, post):
    """每次详情访问浏览量加一，响应值与数据库一致，列表读取不计数。"""
    client.get('/api/posts/')
    post.refresh_from_db()
    assert post.view_count == 0
    for expected in (1, 2):
        response = client.get(f'/api/posts/{post.pk}/')
        assert response.json()['view_count'] == expected
        post.refresh_from_db()
        assert post.view_count == expected


def test_authenticated_user_creates_comment_on_target_post(client, post, other_user):
    """评论挂到网址指定的帖子和登录用户名下，返回公开评论结构。"""
    login_as(client, other_user)
    response = client.post(f'/api/posts/{post.pk}/comments/', {'content': '我的留言', 'author': 999999},
                           content_type='application/json')
    assert response.status_code == 201
    data = response.json()
    comment = Comment.objects.get(pk=data['id'])
    assert comment.post_id == post.pk and comment.author_id == other_user.pk and comment.parent_id is None
    assert data['author'] == {'id': other_user.pk, 'username': other_user.username, 'avatar': None}
    assert set(data) == {'id', 'content', 'author', 'parent_id', 'replies', 'created_at'}


def test_comment_rejects_blank_content_and_unknown_parent(client, post, author):
    """空白正文走模型校验；不存在的父评论明确报字段错误且不写库。"""
    login_as(client, author)
    blank = client.post(f'/api/posts/{post.pk}/comments/', {'content': '   '}, content_type='application/json')
    assert blank.status_code == 400 and 'content' in blank.json()
    nested = client.post(f'/api/posts/{post.pk}/comments/', {'content': '无效回复', 'parent_id': 999999},
                         content_type='application/json')
    assert nested.status_code == 400 and 'parent' in nested.json()
    assert Comment.objects.count() == 0


def test_comment_create_on_missing_post_returns_404(client, author):
    """不存在的帖子不能成为评论入口，与读取行为保持同一 404 约定。"""
    login_as(client, author)
    response = client.post('/api/posts/999999/comments/', {'content': '留言'}, content_type='application/json')
    assert response.status_code == 404
    assert Comment.objects.count() == 0
