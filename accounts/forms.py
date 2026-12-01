"""将 Unfold 的用户表单显式绑定到自定义 User，保留 Django 的密码处理。"""

from unfold.forms import UserChangeForm as UnfoldUserChangeForm
from unfold.forms import UserCreationForm as UnfoldUserCreationForm

from .models import User


class UserCreationForm(UnfoldUserCreationForm):
    """新增账号时使用主题控件，密码校验和哈希保存继续由 Django 完成。"""

    class Meta(UnfoldUserCreationForm.Meta):
        model = User
        fields = ('username', 'avatar', 'bio')


class UserChangeForm(UnfoldUserChangeForm):
    """编辑自定义用户及论坛资料；后台字段白名单仍由 UserAdmin 控制。"""

    class Meta(UnfoldUserChangeForm.Meta):
        model = User
        fields = '__all__'
