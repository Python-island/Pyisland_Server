"""标签测试：发帖关联、去重与长度校验、修改替换、筛选和标签列表计数。"""

import pytest
from django.db import IntegrityError, transaction
from rest_framework_simplejwt.tokens import RefreshToken

from forum.models import Post, Tag

pytestmark = pytest.mark.django_db


def login_as(client, user):
    """签发访问令牌，模拟登录作者。"""
    token = RefreshToken.for_user(user)
    client.defaults['HTTP_AUTHORIZATION'] = f'Bearer {token.access_token}'


def test_create_post_with_tags_normalizes_hash_and_spaces(client, author, board):
    """标签去掉开头 # 与空白后保存；重复调用复用同一标签记录。"""
    login_as(client, author)
    payload = {'board': board.slug, 'title': '标签讨论', 'content': '正文', 'tags': [' Django ', '#学习']}
    response = client.post('/api/posts/', payload, content_type='application/json')
    assert response.status_code == 201
    created = Post.objects.get(pk=response.json()['id'])
    assert {tag.name for tag in created.tags.all()} == {'Django', '学习'}
    assert {item['name'] for item in response.json()['tags']} == {'Django', '学习'}

    again = client.post('/api/posts/', {**payload, 'title': '复用标签'}, content_type='application/json')
    assert again.status_code == 201
    assert Tag.objects.count() == 2


@pytest.mark.parametrize('tags', [
    ['', '  '],
    ['Django', 'django'],
    ['x' * 31],
    [f'标签{i}' for i in range(6)],
])
def test_invalid_tags_are_rejected_before_post_is_created(client, author, board, tags):
    """空标签、大小写重复、超长和超过 5 个都在写入前拒绝。"""
    login_as(client, author)
    response = client.post('/api/posts/', {
        'board': board.slug, 'title': '无效标签', 'content': '正文', 'tags': tags,
    }, content_type='application/json')
    assert response.status_code == 400 and 'tags' in response.json()
    assert Post.objects.count() == 0


def test_patch_tags_replaces_or_keeps_existing(client, post, author):
    """PATCH 带 tags 时整体替换，空数组清空；不带 tags 时保持原有关联。"""
    django_tag = Tag.objects.create(name='Django')
    post.tags.add(django_tag)
    login_as(client, author)

    kept = client.patch(f'/api/posts/{post.pk}/', {'title': '只改标题'}, content_type='application/json')
    assert kept.status_code == 200 and {item['name'] for item in kept.json()['tags']} == {'Django'}

    replaced = client.patch(f'/api/posts/{post.pk}/', {'tags': ['Python']}, content_type='application/json')
    assert replaced.status_code == 200 and {item['name'] for item in replaced.json()['tags']} == {'Python'}

    cleared = client.patch(f'/api/posts/{post.pk}/', {'tags': []}, content_type='application/json')
    assert cleared.status_code == 200 and cleared.json()['tags'] == []
    post.refresh_from_db()
    assert post.tags.count() == 0


def test_filter_posts_by_tag_is_case_insensitive_and_tag_list_counts(client, post, author, board):
    """标签筛选不区分大小写；标签接口返回使用次数，未使用标签也能列出。"""
    django_tag = Tag.objects.create(name='Django')
    post.tags.add(django_tag)
    other = Post.objects.create(board=board, author=author, title='别的帖子', content='正文')
    other.tags.add(Tag.objects.create(name='学习'))
    Tag.objects.create(name='无人使用')

    filtered = client.get('/api/posts/', {'tag': 'django'}).json()
    assert filtered['count'] == 1 and filtered['results'][0]['id'] == post.pk
    assert filtered['results'][0]['tags'] == [{'id': django_tag.pk, 'name': 'Django'}]
    assert client.get('/api/posts/', {'tag': 'x' * 31}).status_code == 400

    tags = client.get('/api/tags/').json()['results']
    counts = {item['name']: item['post_count'] for item in tags}
    assert counts == {'Django': 1, '学习': 1, '无人使用': 0}


def test_tag_name_is_case_insensitively_unique():
    """数据库约束阻止 Django 与 django 同时存在，避免筛选出现同义标签。"""
    Tag.objects.create(name='Django')
    with pytest.raises(IntegrityError), transaction.atomic():
        Tag.objects.create(name='django')
