"""公开只读 API 的行为测试：分页、隐私、筛选、写方法限制与查询数量。"""

import pytest
from django.urls import reverse
from django.utils import timezone
from rest_framework_simplejwt.tokens import RefreshToken

from forum.models import Board, Comment, Post


def test_board_list_and_detail(client, post):
    """板块按 slug 查详情，并返回真实帖子数量与统一分页结构。"""
    response = client.get('/api/boards/')
    assert response.status_code == 200
    page = response.json()
    assert set(page) == {'count', 'next', 'previous', 'results'}
    assert page['count'] == 1
    board = page['results'][0]
    assert board['slug'] == post.board.slug and board['post_count'] == 1
    assert client.get(reverse('board-detail', kwargs={'slug': post.board.slug})).json() == board


def test_post_list_hides_body_and_private_user_fields(client, post, author):
    """列表不返回全文，公开作者对象绝不包含邮箱、密码及管理员标记。"""
    author.email = 'private@example.com'
    author.is_staff = True
    author.save()
    response = client.get('/api/posts/')
    assert response.status_code == 200
    item = response.json()['results'][0]
    assert 'content' not in item and 'comments' not in item
    assert set(item['author']) == {'id', 'username', 'avatar'}
    assert item['author']['id'] == author.pk
    assert item['board'] == {'id': post.board_id, 'name': post.board.name, 'slug': post.board.slug}
    assert author.email not in response.content.decode()


def test_post_detail_returns_body_without_embedding_comments(client, post, author):
    """详情返回原文和评论总数，但不会一次性附带所有评论；浏览量在写操作阶段开始计数。"""
    Comment.objects.create(post=post, author=author, content='真实评论')
    response = client.get(f'/api/posts/{post.pk}/')
    assert response.status_code == 200
    data = response.json()
    assert data['content'] == post.content
    assert data['comment_count'] == 1 and 'comments' not in data
    post.refresh_from_db()
    assert post.view_count == 1 and data['view_count'] == 1


def test_filter_posts_by_board_slug(client, post, author):
    """其他板块的帖子不会混入筛选结果，未知板块筛选返回空集。"""
    other = Board.objects.create(name='其他板块', slug='other')
    Post.objects.create(board=other, author=author, title='其他板块的内容', content='正文')
    result = client.get('/api/posts/', {'board': post.board.slug}).json()
    assert result['count'] == 1
    assert result['results'][0]['id'] == post.pk
    assert client.get('/api/posts/', {'board': 'missing'}).json()['count'] == 0
    assert client.get('/api/posts/', {'board': 'not a slug'}).status_code == 400


def test_stable_post_pagination_with_pinned_items(client, author, board):
    """置顶优先，同一时间的帖子按 id 倒序，两页不会重复或漏项。"""
    posts = [Post.objects.create(board=board, author=author, title=f'讨论 {i}', content='正文') for i in range(12)]
    Post.objects.filter(board=board).update(created_at=timezone.now())
    Post.objects.filter(pk=posts[0].pk).update(is_pinned=True)
    first = client.get('/api/posts/').json()
    second = client.get('/api/posts/', {'page': 2}).json()
    ids = [item['id'] for item in first['results'] + second['results']]
    assert first['count'] == second['count'] == 12
    assert len(first['results']) == 10 and len(second['results']) == 2
    assert first['previous'] is None and first['next']
    assert second['next'] is None and second['previous']
    assert ids == [posts[0].pk, *[post.pk for post in reversed(posts[1:])]]


def test_board_pagination_with_tied_sort_values(client, db):
    """相同排序值的板块按主键排序，支持独立翻页。"""
    boards = [Board.objects.create(name=f'板块 {i}', slug=f'board-{i}') for i in range(12)]
    first = client.get('/api/boards/').json()
    second = client.get('/api/boards/', {'page': 2}).json()
    assert [item['id'] for item in first['results'] + second['results']] == [board.pk for board in boards]


def test_page_size_is_capped(client, author, board):
    """客户端不能通过超大页长一次性读取整张表。"""
    Post.objects.bulk_create([Post(board=board, author=author, title=f'帖子 {i}', content='正文') for i in range(55)])
    result = client.get('/api/posts/', {'page_size': 10000}).json()
    assert result['count'] == 55 and len(result['results']) == 50


def test_comments_are_paginated_and_do_not_cross_posts(client, post, author):
    """评论有独立分页，只返回当前帖子数据，作者对象同样遵守隐私白名单。"""
    comments = [Comment.objects.create(post=post, author=author, content=f'评论 {i}') for i in range(12)]
    other = Post.objects.create(board=post.board, author=author, title='另一帖', content='正文')
    Comment.objects.create(post=other, author=author, content='另一帖的私有上下文')
    first = client.get(f'/api/posts/{post.pk}/comments/').json()
    second = client.get(f'/api/posts/{post.pk}/comments/', {'page': 2}).json()
    rows = first['results'] + second['results']
    assert first['count'] == second['count'] == 12
    assert [item['id'] for item in rows] == [comment.pk for comment in comments]
    assert all(set(item['author']) == {'id', 'username', 'avatar'} for item in rows)
    assert all(item['parent_id'] is None for item in rows)


@pytest.mark.parametrize('path', ['/api/boards/missing/', '/api/posts/999999/', '/api/posts/999999/comments/'])
def test_missing_resources_return_404(client, db, path):
    """不存在的帖子不能伪装成空评论列表。"""
    assert client.get(path).status_code == 404


@pytest.mark.parametrize('page', ['0', '-1', 'no', '99999'])
def test_invalid_pages_return_404(client, post, page):
    """无效或超出范围的页码明确返回 404，交由页面提供返回第一页的入口。"""
    assert client.get('/api/posts/', {'page': page}).status_code == 404


def test_empty_board_and_post_comments(client, board, post):
    """空列表与不存在资源不同：仍返回合法的分页对象。"""
    empty = Board.objects.create(name='空板块', slug='empty')
    assert client.get('/api/posts/', {'board': empty.slug}).json() == {'count': 0, 'next': None, 'previous': None, 'results': []}
    assert client.get(f'/api/posts/{post.pk}/comments/').json()['results'] == []


@pytest.mark.parametrize('role', ['anonymous', 'author', 'admin'])
@pytest.mark.parametrize('method,target', [('post', 'boards'), ('patch', 'board'), ('delete', 'board')])
def test_board_writes_remain_admin_only_for_every_role(client, post, author, admin_user, role, method, target):
    """板块写操作不随阶段 4 开放；任何论坛角色走 API 都只能得到 405，管理仍在 Admin。"""
    if role != 'anonymous':
        token = RefreshToken.for_user(author if role == 'author' else admin_user)
        client.defaults['HTTP_AUTHORIZATION'] = f'Bearer {token.access_token}'
    paths = {
        'boards': '/api/boards/',
        'board': f'/api/boards/{post.board.slug}/',
    }
    response = client.generic(method.upper(), paths[target], data='{}', content_type='application/json')
    assert response.status_code == 405
    assert Board.objects.filter(slug=post.board.slug).exists()


def test_post_list_does_not_query_related_data_per_row(client, post, author, django_assert_num_queries):
    """多条帖子仍只需要计数、列表和一次标签预取，不随帖子条数增加查询。"""
    Post.objects.bulk_create([Post(board=post.board, author=author, title=f'更多讨论 {i}', content='正文') for i in range(8)])
    with django_assert_num_queries(3):
        response = client.get('/api/posts/')
    assert len(response.json()['results']) == 9


def test_comment_list_does_not_query_authors_per_row(client, post, author, django_assert_num_queries):
    """帖子校验、顶级评论计数、评论列表和回复预取共四次查询，不随条数增加。"""
    for i in range(8):
        parent = Comment.objects.create(post=post, author=author, content=f'评论 {i}')
        Comment.objects.create(post=post, author=author, content=f'回复 {i}', parent=parent)
    with django_assert_num_queries(4):
        response = client.get(f'/api/posts/{post.pk}/comments/')
    assert len(response.json()['results']) == 8


def test_comments_return_top_level_with_nested_replies(client, post, author):
    """分页只统计顶级评论，二级回复嵌在父评论中并按时间排列。"""
    first = Comment.objects.create(post=post, author=author, content='顶级一')
    second = Comment.objects.create(post=post, author=author, content='顶级二')
    Comment.objects.create(post=post, author=author, content='回复较早', parent=first)
    Comment.objects.create(post=post, author=author, content='回复较晚', parent=first)
    Comment.objects.create(post=post, author=author, content='另一条回复', parent=second)

    data = client.get(f'/api/posts/{post.pk}/comments/').json()
    assert data['count'] == 2
    assert [item['id'] for item in data['results']] == [first.pk, second.pk]
    assert [reply['content'] for reply in data['results'][0]['replies']] == ['回复较早', '回复较晚']
    assert all(reply['parent_id'] == first.pk for reply in data['results'][0]['replies'])
    assert data['results'][1]['replies'][0]['parent_id'] == second.pk


def test_search_matches_title_and_content(client, board, author):
    """搜索同时命中标题与正文，空关键词等于不筛选，过长关键词被拒绝。"""
    title_match = Post.objects.create(board=board, author=author, title='Django 路由设计', content='其他内容')
    content_match = Post.objects.create(board=board, author=author, title='另一个问题', content='讨论 QuerySet 性能')
    Post.objects.create(board=board, author=author, title='无关讨论', content='无关正文')

    by_title = client.get('/api/posts/', {'q': '路由'}).json()
    assert by_title['count'] == 1 and by_title['results'][0]['id'] == title_match.pk
    by_content = client.get('/api/posts/', {'q': 'queryset'}).json()
    assert by_content['count'] == 1 and by_content['results'][0]['id'] == content_match.pk
    assert client.get('/api/posts/', {'q': '   '}).json()['count'] == 3
    assert client.get('/api/posts/', {'q': 'x' * 101}).status_code == 400


def test_search_can_be_scoped_to_board(client, post, author):
    """板块筛选与关键词同时生效，不会把其他板块的命中混进结果。"""
    other = Board.objects.create(name='其他板块', slug='other')
    Post.objects.create(board=other, author=author, title='模型测试的延伸', content='正文')
    result = client.get('/api/posts/', {'board': post.board.slug, 'q': '模型测试'}).json()
    assert result['count'] == 1 and result['results'][0]['id'] == post.pk


def test_post_list_filters_by_author(client, post, author, django_user_model):
    """个人主页按作者编号取帖子，其他作者的内容不会混入。"""
    other = django_user_model.objects.create_user(username='bob', password='测试口令-Test2026!')
    Post.objects.create(board=post.board, author=other, title='别人的帖子', content='正文')
    result = client.get('/api/posts/', {'author': author.pk}).json()
    assert result['count'] == 1 and result['results'][0]['id'] == post.pk
    assert client.get('/api/posts/', {'author': 999999}).json()['count'] == 0


def test_public_user_profile_exposes_only_public_fields(client, post, author):
    """用户主页返回昵称、简介、头像和内容数量，不泄露邮箱或权限字段。"""
    author.email = 'private@example.com'
    author.bio = '喜欢 Django'
    author.save()
    Comment.objects.create(post=post, author=author, content='评论')
    response = client.get(f'/api/users/{author.pk}/')
    assert response.status_code == 200
    data = response.json()
    assert set(data) == {'id', 'username', 'bio', 'avatar', 'date_joined', 'post_count', 'comment_count'}
    assert data['post_count'] == 1 and data['comment_count'] == 1
    assert author.email not in response.content.decode()


def test_inactive_user_profile_is_not_public(client, author):
    """停用账号不出现在公开接口，与不存在用户同样返回 404。"""
    author.is_active = False
    author.save()
    assert client.get(f'/api/users/{author.pk}/').status_code == 404


def test_user_comments_are_paged_with_post_titles(client, post, author):
    """用户评论按最新优先分页，并附带帖子编号和标题。"""
    comments = [Comment.objects.create(post=post, author=author, content=f'历史评论 {i}') for i in range(12)]
    first = client.get(f'/api/users/{author.pk}/comments/').json()
    second = client.get(f'/api/users/{author.pk}/comments/', {'page': 2}).json()
    rows = first['results'] + second['results']
    assert first['count'] == second['count'] == 12
    assert [item['id'] for item in rows] == [comment.pk for comment in reversed(comments)]
    assert all(item['post_id'] == post.pk and item['post_title'] == post.title for item in rows)


def test_user_comment_list_does_not_query_posts_per_row(client, post, author, django_assert_num_queries):
    """用户评论的帖子标题通过关联查询取得，不随评论条数增加查询。"""
    for i in range(8):
        Comment.objects.create(post=post, author=author, content=f'评论 {i}')
    with django_assert_num_queries(3):
        response = client.get(f'/api/users/{author.pk}/comments/')
    assert len(response.json()['results']) == 8
