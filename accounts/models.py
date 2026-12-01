"""自定义用户模型；必须在首次数据库迁移前配置 AUTH_USER_MODEL。"""

from django.contrib.auth.models import AbstractUser
from django.core.validators import MaxLengthValidator
from django.db import models


class User(AbstractUser):
    """保留 Django 的账号和权限字段，仅扩展头像与个人简介。"""

    # 数据库只保存相对路径，实际图片存放在 MEDIA_ROOT 下。
    avatar = models.ImageField('头像', upload_to='avatars/%Y/%m/', blank=True)
    bio = models.TextField(
        '个人简介', blank=True, max_length=500, validators=[MaxLengthValidator(500)],
    )

    class Meta(AbstractUser.Meta):
        verbose_name = '用户'
        verbose_name_plural = '用户'
