"""头像图片处理：缩放、去除元数据、转 WebP，并生成唯一文件名。

上传入口和历史头像压缩命令共用同一套逻辑；数据库仍只保存相对路径。
"""

from io import BytesIO
from uuid import uuid4

from django.core.files.base import ContentFile
from PIL import Image, ImageOps

AVATAR_MAX_EDGE = 256
# 落盘目标体积；画质从高到低尝试，必要时再缩小尺寸，保证列表页不会下载大图。
AVATAR_TARGET_BYTES = 30_000
AVATAR_MAX_SOURCE_EDGE = 8_000
AVATAR_MAX_SOURCE_PIXELS = 40_000_000


class AvatarImageError(ValueError):
    """图片无法解码或尺寸超出允许范围，由调用方转换为字段错误。"""


def _encode(image, quality):
    """编码为 WebP 到内存，不写临时文件。"""
    buffer = BytesIO()
    image.save(buffer, 'WEBP', quality=quality, method=4)
    return buffer.getvalue()


def _shrink_and_encode(image):
    """在目标体积内编码；先降画质，仍超标再缩小尺寸。"""
    data = b''
    for edge in (AVATAR_MAX_EDGE, 160, 128):
        candidate = image.copy()
        candidate.thumbnail((edge, edge), Image.LANCZOS)
        for quality in (80, 70, 60, 50, 40):
            data = _encode(candidate, quality)
            if len(data) <= AVATAR_TARGET_BYTES:
                return data
    # 极端噪点图片仍未达标时返回最低画质结果，体积也已远小于原图。
    return data


def prepare_avatar(uploaded_file):
    """校验像素上限、按最长边缩放、去除 EXIF，并返回唯一命名的 WebP 文件。"""
    uploaded_file.seek(0)
    try:
        image = Image.open(uploaded_file)
        with image:
            width, height = image.size
            if width < 1 or height < 1:
                raise AvatarImageError('图片尺寸无效。')
            if width > AVATAR_MAX_SOURCE_EDGE or height > AVATAR_MAX_SOURCE_EDGE:
                raise AvatarImageError('图片单边不能超过 8000 像素。')
            if width * height > AVATAR_MAX_SOURCE_PIXELS:
                raise AvatarImageError('图片总像素不能超过 4000 万。')
            image.load()
            # 按 EXIF 方向摆正手机照片；重新保存时不携带原始元数据。
            image = ImageOps.exif_transpose(image)
            if image.mode != 'RGBA':
                image = image.convert('RGBA')
            return ContentFile(_shrink_and_encode(image), name=f'{uuid4().hex}.webp')
    except AvatarImageError:
        raise
    except (Image.UnidentifiedImageError, Image.DecompressionBombError, OSError) as error:
        raise AvatarImageError('图片无法识别或已损坏。') from error
