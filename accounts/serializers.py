"""论坛注册、本人资料和 JWT 校验；不暴露后台权限或密码字段。"""

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction
from rest_framework import serializers
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer, TokenRefreshSerializer

from .images import AvatarImageError, prepare_avatar

User = get_user_model()

# 头像上传上限；前端只做提示，最终以服务端校验为准。
AVATAR_MAX_BYTES = 2 * 1024 * 1024
AVATAR_CONTENT_TYPES = {'image/jpeg', 'image/png', 'image/webp'}


class MeSerializer(serializers.ModelSerializer):
    """本人资料；可修改邮箱、简介和头像，用户名与加入时间只读。

    公开作者仍使用 forum 的精简序列化器，这里可写字段不会影响他人可见范围。
    """

    class Meta:
        model = User
        fields = ('id', 'username', 'email', 'bio', 'avatar', 'date_joined')
        read_only_fields = ('id', 'username', 'date_joined')

    def validate_avatar(self, value):
        """限制大小与声明的图片类型，并缩放为 256px 内的 WebP。

        ImageField 会先用 Pillow 验证真实图片；这里再处理像素上限、方向和体积，
        返回值已替换为处理后的文件，原图不会写入媒体目录。
        """
        if not value:
            return value
        if value.size > AVATAR_MAX_BYTES:
            raise serializers.ValidationError('头像不能超过 2 MB。')
        if getattr(value, 'content_type', '') not in AVATAR_CONTENT_TYPES:
            raise serializers.ValidationError('头像仅支持 JPEG、PNG 或 WebP 图片。')
        try:
            return prepare_avatar(value)
        except AvatarImageError as error:
            raise serializers.ValidationError(str(error)) from error


class RegisterSerializer(serializers.Serializer):
    """白名单接收注册字段，复用 Django 密码策略与用户名规则。"""

    username = serializers.CharField(max_length=150)
    email = serializers.EmailField(required=False, allow_blank=True, max_length=254)
    password = serializers.CharField(write_only=True, trim_whitespace=False, max_length=4096)
    password_confirm = serializers.CharField(write_only=True, trim_whitespace=False, max_length=4096)

    def validate_username(self, value):
        """先做与 Django 一致的 Unicode 规范化，再校验格式和唯一性。"""
        value = User.normalize_username(value)
        try:
            User._meta.get_field('username').clean(value, None)
        except DjangoValidationError as error:
            raise serializers.ValidationError(error.messages) from error
        if User.objects.filter(username=value).exists():
            raise serializers.ValidationError('该用户名已被使用。')
        return value

    def validate(self, attrs):
        """用候选用户校验密码，防止用户名或邮箱相似的弱密码通过注册。"""
        errors = {}
        if attrs['password'] != attrs['password_confirm']:
            errors['password_confirm'] = ['两次输入的密码不一致。']
        candidate = User(username=attrs['username'], email=attrs.get('email', ''))
        try:
            validate_password(attrs['password'], user=candidate)
        except DjangoValidationError as error:
            errors['password'] = error.messages
        if errors:
            raise serializers.ValidationError(errors)
        return attrs

    def create(self, validated_data):
        """通过 create_user 哈希密码；并发注册冲突也返回字段错误。"""
        validated_data.pop('password_confirm')
        try:
            with transaction.atomic():
                return User.objects.create_user(**validated_data)
        except IntegrityError as error:
            if User.objects.filter(username=validated_data['username']).exists():
                raise serializers.ValidationError({'username': ['该用户名已被使用。']}) from error
            raise


class LoginSerializer(TokenObtainPairSerializer):
    """登录与注册采用相同的用户名规范化，失败不透露账号是否存在。"""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'] = serializers.CharField(write_only=True, max_length=150)
        # SimpleJWT 的默认 CharField 会裁剪空白，需与注册的密码原文规则保持一致。
        self.fields['password'] = serializers.CharField(
            write_only=True, trim_whitespace=False, max_length=4096,
            style={'input_type': 'password'},
        )

    def validate(self, attrs):
        attrs['username'] = User.normalize_username(attrs['username'])
        return super().validate(attrs)


class RefreshSerializer(TokenRefreshSerializer):
    """刷新时重新检查用户状态和密码，不能用旧 refresh 绕过停用或改密。"""

    def validate(self, attrs):
        refresh = self.token_class(attrs['refresh'])
        # 复用 JWT 的数据库用户查询，处理删除、停用及密码哈希变更。
        JWTAuthentication().get_user(refresh)
        return super().validate(attrs)
