"""在 Django 用户与用户组管理逻辑上应用 Unfold 主题。"""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin
from django.contrib.auth.admin import GroupAdmin as DjangoGroupAdmin
from django.contrib.auth.models import Group
from unfold.admin import ModelAdmin
from unfold.forms import AdminPasswordChangeForm

from .forms import UserChangeForm, UserCreationForm
from .models import User


@admin.register(User)
class UserAdmin(DjangoUserAdmin, ModelAdmin):
    """保留原有用户权限、资料字段及密码流程，替换为主题适配表单。"""

    form = UserChangeForm
    add_form = UserCreationForm
    change_password_form = AdminPasswordChangeForm

    fieldsets = DjangoUserAdmin.fieldsets + (('论坛资料', {'fields': ('avatar', 'bio')}),)
    add_fieldsets = DjangoUserAdmin.add_fieldsets + (('论坛资料', {'fields': ('avatar', 'bio')}),)
    list_display = ('username', 'email', 'is_staff', 'is_active', 'date_joined')
    list_filter = ('is_staff', 'is_superuser', 'is_active')
    readonly_fields = ('last_login', 'date_joined')


# 用户组原先由 django.contrib.auth 注册，需要重新注册才能获得完整主题样式。
admin.site.unregister(Group)


@admin.register(Group)
class GroupAdmin(DjangoGroupAdmin, ModelAdmin):
    """沿用 Django 的用户组与权限选择功能，不改变权限含义。"""
