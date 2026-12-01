"""复用 Django 用户后台，保留密码加密及权限管理流程。"""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin

from .models import User


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    """在原有用户新增、编辑表单中补充论坛资料。"""

    fieldsets = DjangoUserAdmin.fieldsets + (('论坛资料', {'fields': ('avatar', 'bio')}),)
    add_fieldsets = DjangoUserAdmin.add_fieldsets + (('论坛资料', {'fields': ('avatar', 'bio')}),)
    list_display = ('username', 'email', 'is_staff', 'is_active', 'date_joined')
    list_filter = ('is_staff', 'is_superuser', 'is_active')
    readonly_fields = ('last_login', 'date_joined')
