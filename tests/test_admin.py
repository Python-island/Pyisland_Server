"""通过真实 Admin 视图验证管理权限、模型表单和增删改查流程。"""

import pytest
from django.contrib.auth.models import Group, Permission
from django.contrib.staticfiles import finders
from django.urls import reverse

from forum.models import Board, Comment, Post


@pytest.mark.parametrize('model', ['accounts_user', 'forum_board', 'forum_post', 'forum_comment'])
def test_anonymous_user_is_sent_to_login(client, model):
    """匿名访问后台列表必须跳转到登录页。"""
    response = client.get(reverse(f'admin:{model}_changelist'))
    assert response.status_code == 302
    assert '/admin/login/' in response.url


def test_regular_user_cannot_open_admin(client, author):
    """普通论坛用户即使已经登录也没有管理后台访问权限。"""
    client.force_login(author)
    response = client.get(reverse('admin:forum_post_changelist'))
    assert response.status_code == 302


@pytest.mark.parametrize('model', ['accounts_user', 'forum_board', 'forum_post', 'forum_comment'])
def test_admin_can_open_lists_and_add_forms(admin_client, model):
    """四类模型均已注册，列表与新增表单能够正常渲染。"""
    assert admin_client.get(reverse(f'admin:{model}_changelist')).status_code == 200
    assert admin_client.get(reverse(f'admin:{model}_add')).status_code == 200


@pytest.mark.parametrize('kind', ['board', 'post', 'comment'])
def test_admin_content_crud(admin_client, board, author, post, kind):
    """直接提交后台表单，验证创建、查看、更新和删除确实写入数据库。"""
    if kind == 'board':
        model = Board
        data = {'name': '后台新板块', 'slug': 'admin-board', 'description': '后台创建', 'sort_order': 20}
        lookup = {'slug': data['slug']}
        field, updated = 'name', '后台修改的板块'
    elif kind == 'post':
        model = Post
        data = {'title': '后台新帖子', 'content': '后台正文', 'board': board.pk, 'author': author.pk}
        lookup = {'title': data['title']}
        field, updated = 'title', '后台修改的帖子'
    else:
        model = Comment
        data = {'content': '后台新评论', 'post': post.pk, 'author': author.pk, 'parent': ''}
        lookup = {'content': data['content']}
        field, updated = 'content', '后台修改的评论'

    prefix = f'admin:forum_{kind}'
    response = admin_client.post(reverse(f'{prefix}_add'), data)
    assert response.status_code == 302
    obj = model.objects.get(**lookup)
    change_url = reverse(f'{prefix}_change', args=[obj.pk])
    assert admin_client.get(change_url).status_code == 200
    response = admin_client.post(change_url, {**data, field: updated})
    assert response.status_code == 302
    obj.refresh_from_db()
    assert getattr(obj, field) == updated
    response = admin_client.post(reverse(f'{prefix}_delete', args=[obj.pk]), {'post': 'yes'})
    assert response.status_code == 302
    assert not model.objects.filter(pk=obj.pk).exists()


def test_admin_user_crud_keeps_password_hashed(admin_client, django_user_model):
    """扩展用户表单后仍可新增、修改、删除用户，且不会明文保存密码。"""
    data = {
        'username': 'admin-created', 'password1': 'AdminForm-Test2026!',
        'password2': 'AdminForm-Test2026!', 'usable_password': 'true', 'bio': '初始简介',
    }
    response = admin_client.post(reverse('admin:accounts_user_add'), data)
    assert response.status_code == 302
    user = django_user_model.objects.get(username=data['username'])
    assert user.check_password(data['password1'])
    assert user.bio == '初始简介'
    response = admin_client.post(reverse('admin:accounts_user_change', args=[user.pk]), {
        'username': user.username, 'bio': '修改后的简介', 'is_active': 'on',
        'email': '', 'first_name': '', 'last_name': '',
    })
    assert response.status_code == 302
    user.refresh_from_db()
    assert user.bio == '修改后的简介'
    assert user.check_password(data['password1'])
    response = admin_client.post(reverse('admin:accounts_user_delete', args=[user.pk]), {'post': 'yes'})
    assert response.status_code == 302
    assert not django_user_model.objects.filter(pk=user.pk).exists()


def test_admin_rejects_cross_post_reply(admin_client, post, author):
    """后台表单必须调用模型校验，不能保存跨帖回复。"""
    parent = Comment.objects.create(post=post, author=author, content='父评论')
    other = Post.objects.create(board=post.board, author=author, title='另一帖子', content='正文')
    response = admin_client.post(reverse('admin:forum_comment_add'), {
        'content': '非法回复', 'post': other.pk, 'author': author.pk, 'parent': parent.pk,
    })
    assert response.status_code == 200
    assert 'parent' in response.context['adminform'].form.errors
    assert not Comment.objects.filter(content='非法回复').exists()


@pytest.mark.django_db
def test_unfold_login_template_and_local_assets(client, settings):
    """确认主题实际生效，且登录页引用的核心样式、脚本及字体都能被收集。"""
    # 用受控站点地址验证配置生效，不把本机开发地址写死为部署要求。
    settings.UNFOLD = {**settings.UNFOLD, 'SITE_URL': 'https://forum.example.test/'}
    response = client.get(reverse('admin:login'))
    assert response.status_code == 200
    assert any(template.name == 'unfold/layouts/skeleton.html' for template in response.templates)
    html = response.content.decode()
    assert '欢迎回来' in html and '返回论坛' in html
    assert 'href="https://forum.example.test/"' in html
    assert 'Welcome back to' not in html and 'Return to site' not in html
    for asset in ('unfold/css/styles.css', 'unfold/js/app.js', 'unfold/js/alpine/alpine.js', 'unfold/fonts/inter/styles.css', 'unfold/fonts/material-symbols/styles.css'):
        assert f'/static/{asset}' in response.content.decode()
        assert finders.find(asset) is not None


def test_unfold_password_change_preserves_hashing(admin_client, author):
    """替换密码表单后，修改账号密码仍经过 Django 哈希与校验流程。"""
    # Django UserAdmin 的此路由名称固定为 auth_user_password_change，自定义用户也沿用它。
    url = reverse('admin:auth_user_password_change', args=[author.pk])
    assert admin_client.get(url).status_code == 200
    response = admin_client.post(url, {
        'password1': 'Unfold-Password2026!', 'password2': 'Unfold-Password2026!',
        'usable_password': 'true',
    })
    assert response.status_code == 302
    author.refresh_from_db()
    assert author.check_password('Unfold-Password2026!')
    assert not author.check_password('测试口令-Test2026!')


def test_unfold_group_management_keeps_permissions(admin_client):
    """用户组页面也应用主题，原有权限关联在新增、编辑与删除中保持有效。"""
    permission = Permission.objects.get(content_type__app_label='forum', codename='change_post')
    response = admin_client.post(reverse('admin:auth_group_add'), {
        'name': '内容编辑', 'permissions': [permission.pk],
    })
    assert response.status_code == 302
    group = Group.objects.get(name='内容编辑')
    assert list(group.permissions.all()) == [permission]
    change_url = reverse('admin:auth_group_change', args=[group.pk])
    assert admin_client.get(change_url).status_code == 200
    assert admin_client.post(change_url, {'name': '论坛编辑', 'permissions': [permission.pk]}).status_code == 302
    group.refresh_from_db()
    assert group.name == '论坛编辑'
    assert list(group.permissions.all()) == [permission]
    assert admin_client.post(reverse('admin:auth_group_delete', args=[group.pk]), {'post': 'yes'}).status_code == 302
    assert not Group.objects.filter(pk=group.pk).exists()


def test_unfold_does_not_expand_staff_permissions(client, author, post):
    """仅有查看帖子的职员依旧不能创建帖子或管理用户、板块与用户组。"""
    author.is_staff = True
    author.save()
    author.user_permissions.add(Permission.objects.get(content_type__app_label='forum', codename='view_post'))
    client.force_login(author)
    assert client.get(reverse('admin:forum_post_changelist')).status_code == 200
    for name in ('forum_post_add', 'forum_board_changelist', 'accounts_user_changelist', 'auth_group_changelist'):
        assert client.get(reverse(f'admin:{name}')).status_code == 403
