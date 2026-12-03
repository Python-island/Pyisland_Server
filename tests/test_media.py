"""媒体处理测试：上传即压缩、历史头像命令与孤立文件清理，均使用临时媒体目录。"""

from io import BytesIO, StringIO

import pytest
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from PIL import Image
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

pytestmark = pytest.mark.django_db


@pytest.fixture
def temp_media(settings, tmp_path):
    """所有落盘文件写入临时目录，测试结束不残留。"""
    settings.MEDIA_ROOT = tmp_path
    return tmp_path


def image_bytes(size=(1600, 1200), fmt='JPEG', noise=True):
    """生成接近真实照片的噪点图，避免纯色图小到测不出压缩效果。"""
    if noise:
        image = Image.effect_noise(size, 100).convert('RGB')
    else:
        image = Image.new('RGBA', size, (22, 93, 255, 128))
    buffer = BytesIO()
    image.save(buffer, fmt, quality=85)
    return buffer.getvalue()


def upload_client(user):
    api_client = APIClient()
    api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {RefreshToken.for_user(user).access_token}')
    return api_client


def upload_avatar(user, name='avatar.jpg', content=None, content_type='image/jpeg'):
    upload = SimpleUploadedFile(name, content or image_bytes(), content_type=content_type)
    return upload_client(user).patch('/api/auth/me/', {'avatar': upload}, format='multipart')


def test_uploaded_avatar_is_shrunk_and_converted_to_webp(temp_media, django_user_model):
    """2 MB 内的原图落盘后不超过 30 KB，最长边不超过 256px。"""
    user = django_user_model.objects.create_user(username='alice', password='测试口令-Test2026!')
    response = upload_avatar(user)
    assert response.status_code == 200
    user.refresh_from_db()

    assert user.avatar.name.endswith('.webp')
    path = temp_media / user.avatar.name
    assert path.exists() and path.stat().st_size <= 30_000
    with Image.open(path) as image:
        assert image.format == 'WEBP' and max(image.size) <= 256
    assert response.json()['avatar'].startswith('http://testserver/media/')


def test_avatar_names_are_unique_for_repeated_uploads(temp_media, django_user_model):
    """同一用户连续上传也不能覆盖前一张，URL 变化后可安全长缓存。"""
    user = django_user_model.objects.create_user(username='alice', password='测试口令-Test2026!')
    assert upload_avatar(user).status_code == 200
    first = user.avatar.name
    user.refresh_from_db()
    assert upload_avatar(user).status_code == 200
    user.refresh_from_db()
    assert user.avatar.name != first
    assert (temp_media / first).exists() and (temp_media / user.avatar.name).exists()


def test_transparent_png_keeps_alpha(temp_media, django_user_model):
    """透明 PNG 转 WebP 后仍保留透明通道，不铺成黑底或白底。"""
    user = django_user_model.objects.create_user(username='alice', password='测试口令-Test2026!')
    response = upload_avatar(user, 'avatar.png', image_bytes((400, 300), 'PNG', noise=False), 'image/png')
    assert response.status_code == 200
    user.refresh_from_db()
    with Image.open(temp_media / user.avatar.name) as image:
        assert image.format == 'WEBP' and image.mode == 'RGBA'
        assert image.getchannel('A').getextrema()[0] < 255


def test_oversized_source_dimensions_are_rejected(temp_media, django_user_model):
    """单边超过 8000px 的图片在解码前拒绝，避免占用大量内存。"""
    user = django_user_model.objects.create_user(username='alice', password='测试口令-Test2026!')
    response = upload_avatar(user, 'wide.png', image_bytes((8001, 8), 'PNG'), 'image/png')
    assert response.status_code == 400 and 'avatar' in response.json()
    user.refresh_from_db()
    assert not user.avatar


def test_compress_avatars_command_is_dry_run_first_and_idempotent(temp_media, django_user_model):
    """命令默认只预览；--apply 后转 WebP 并删除旧文件，再次执行跳过。"""
    user = django_user_model.objects.create_user(username='alice', password='测试口令-Test2026!')
    user.avatar.save('legacy.png', SimpleUploadedFile('legacy.png', image_bytes((1200, 900), 'PNG')), save=True)
    old_name = user.avatar.name

    call_command('compress_avatars', stdout=StringIO())
    user.refresh_from_db()
    assert user.avatar.name == old_name and (temp_media / old_name).exists()

    call_command('compress_avatars', '--apply', stdout=StringIO())
    user.refresh_from_db()
    new_name = user.avatar.name
    assert new_name.endswith('.webp') and new_name != old_name
    assert (temp_media / new_name).stat().st_size <= 30_000
    assert not (temp_media / old_name).exists()

    call_command('compress_avatars', '--apply', stdout=StringIO())
    user.refresh_from_db()
    assert user.avatar.name == new_name


def test_cleanup_media_only_deletes_unreferenced_files(temp_media, django_user_model):
    """孤立文件默认只列出；--delete 才删除，数据库仍在引用的头像不受影响。"""
    user = django_user_model.objects.create_user(username='alice', password='测试口令-Test2026!')
    user.avatar.save('used.png', SimpleUploadedFile('used.png', image_bytes((80, 80), 'PNG')), save=True)
    default_storage.save('avatars/2026/12/orphan.webp', ContentFile(b'orphan'))

    call_command('cleanup_media', stdout=StringIO())
    assert default_storage.exists('avatars/2026/12/orphan.webp')

    call_command('cleanup_media', '--delete', stdout=StringIO())
    assert not default_storage.exists('avatars/2026/12/orphan.webp')
    assert default_storage.exists(user.avatar.name)
