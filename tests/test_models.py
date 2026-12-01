"""验证数据关系和约束，重点覆盖误删、非法回复及空白内容。"""

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models.deletion import ProtectedError

from forum.models import Board, Comment, Post


def test_custom_user_password_and_profile(author, django_user_model):
    """自定义用户继续使用 Django 的密码哈希，同时可保存论坛资料。"""
    author.bio = '正在学习 Django。'
    author.save()
    saved = django_user_model.objects.get(pk=author.pk)
    assert saved.check_password('测试口令-Test2026!')
    assert saved.password != '测试口令-Test2026!'
    assert saved.bio == '正在学习 Django。'
    assert not saved.avatar


def test_bio_length_is_validated(author):
    """模型校验也应拒绝超长简介，而不只依赖后台表单。"""
    author.bio = '字' * 501
    with pytest.raises(ValidationError) as error:
        author.full_clean()
    assert 'bio' in error.value.message_dict


def test_board_slug_is_unique(board):
    """同一个网址标识不能指向两个板块。"""
    with pytest.raises(IntegrityError), transaction.atomic():
        Board.objects.create(name='另一个板块', slug=board.slug)


@pytest.mark.django_db
def test_post_requires_board_and_author():
    """没有作者或板块的帖子应在保存前校验失败。"""
    with pytest.raises(ValidationError) as error:
        Post(title='未关联的帖子', content='正文').full_clean()
    assert {'board', 'author'} <= error.value.message_dict.keys()


@pytest.mark.parametrize('field,value', [('title', '  '), ('content', '\n\t'), ('title', None), ('content', None)])
def test_post_rejects_blank_content(post, field, value):
    """空值或纯空白不能绕过标题、正文的必填规则。"""
    setattr(post, field, value)
    with pytest.raises(ValidationError) as error:
        post.full_clean()
    assert field in error.value.message_dict


def test_post_body_length_limit(post):
    """正文有明确长度上限，后续接口可复用同样的约束。"""
    post.content = '字' * 100_001
    with pytest.raises(ValidationError) as error:
        post.full_clean()
    assert 'content' in error.value.message_dict


def test_board_with_posts_cannot_be_deleted(post):
    """删除板块不会意外级联清空里面的讨论。"""
    with pytest.raises(ProtectedError):
        post.board.delete()
    assert Post.objects.filter(pk=post.pk).exists()


@pytest.mark.parametrize('content_type', ['post', 'comment'])
def test_author_with_content_is_protected(author, board, django_user_model, content_type):
    """用户只要仍拥有帖子或评论，就不能被直接删除。"""
    if content_type == 'post':
        Post.objects.create(board=board, author=author, title='保留讨论', content='正文')
    else:
        other = django_user_model.objects.create_user(username='other')
        topic = Post.objects.create(board=board, author=other, title='他人的帖子', content='正文')
        Comment.objects.create(post=topic, author=author, content='我的评论')
    with pytest.raises(ProtectedError):
        author.delete()


def test_deleting_post_removes_its_comments(post, author):
    """帖子消失时其评论一并删除，但板块和用户继续保留。"""
    comment = Comment.objects.create(post=post, author=author, content='顶级评论')
    reply = Comment.objects.create(post=post, author=author, content='回复', parent=comment)
    board_id = post.board_id
    post.delete()
    assert not Comment.objects.filter(pk__in=[comment.pk, reply.pk]).exists()
    assert Board.objects.filter(pk=board_id).exists()
    assert type(author).objects.filter(pk=author.pk).exists()


def test_deleting_parent_keeps_reply(post, author):
    """删除父评论不会删除其他用户的回复，回复会成为顶级评论。"""
    parent = Comment.objects.create(post=post, author=author, content='父评论')
    reply = Comment.objects.create(post=post, author=author, content='保留的回复', parent=parent)
    parent.delete()
    reply.refresh_from_db()
    assert reply.parent_id is None
    assert reply.content == '保留的回复'


@pytest.mark.parametrize('content', ['  \n', None, '字' * 10_001])
def test_comment_body_is_validated(post, author, content):
    """评论拒绝空白、空值及超过约定长度的正文。"""
    with pytest.raises(ValidationError) as error:
        Comment(post=post, author=author, content=content).full_clean()
    assert 'content' in error.value.message_dict


def test_reply_cannot_cross_posts(post, author):
    """相同作者也不能把另一个帖子下的评论作为父评论。"""
    parent = Comment.objects.create(post=post, author=author, content='原帖子评论')
    other = Post.objects.create(board=post.board, author=author, title='其他帖子', content='正文')
    with pytest.raises(ValidationError) as error:
        Comment(post=other, author=author, content='跨帖回复', parent=parent).full_clean()
    assert 'parent' in error.value.message_dict


def test_two_levels_allowed_but_third_level_rejected(post, author):
    """第二级回复合法，继续回复第二级则超过当前设计的层数。"""
    parent = Comment.objects.create(post=post, author=author, content='顶级')
    reply = Comment(post=post, author=author, content='第二级', parent=parent)
    reply.full_clean()
    reply.save()
    with pytest.raises(ValidationError) as error:
        Comment(post=post, author=author, content='第三级', parent=reply).full_clean()
    assert 'parent' in error.value.message_dict


def test_comment_cannot_reply_to_itself(post, author):
    """业务校验与数据库约束都拦截直接的自引用。"""
    comment = Comment.objects.create(post=post, author=author, content='不能自我回复')
    comment.parent = comment
    with pytest.raises(ValidationError):
        comment.full_clean()
    # 即使调用者忘记 full_clean，数据库仍应拒绝最直接的自引用。
    with pytest.raises(IntegrityError), transaction.atomic():
        Comment.objects.filter(pk=comment.pk).update(parent_id=comment.pk)


def test_missing_parent_is_validation_error(post, author):
    """无效父评论应成为表单错误，不能让校验过程抛出 DoesNotExist。"""
    with pytest.raises(ValidationError) as error:
        Comment(post=post, author=author, content='无效父评论', parent_id=999999).full_clean()
    assert 'parent' in error.value.message_dict


def test_comment_with_replies_cannot_be_reparented(post, author):
    """有回复的顶级评论不能被下移，否则会间接产生第三级结构。"""
    parent = Comment.objects.create(post=post, author=author, content='已有回复的评论')
    Comment.objects.create(post=post, author=author, content='第二级', parent=parent)
    target = Comment.objects.create(post=post, author=author, content='另一个顶级评论')
    parent.parent = target
    with pytest.raises(ValidationError) as error:
        parent.full_clean()
    assert 'parent' in error.value.message_dict


def test_published_comment_cannot_move_to_another_post(post, author):
    """评论创建之后固定帖子归属，避免移动父评论破坏已有回复关系。"""
    comment = Comment.objects.create(post=post, author=author, content='固定归属')
    comment.post = Post.objects.create(board=post.board, author=author, title='另一帖', content='正文')
    with pytest.raises(ValidationError) as error:
        comment.full_clean()
    assert 'post' in error.value.message_dict
