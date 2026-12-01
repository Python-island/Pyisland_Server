"""认证行为在隔离数据库验证，绝不读取或更改真实用户的密码。"""

from datetime import timedelta

import pytest
from django.core.cache import cache
from django.core.management import call_command
from django.utils import timezone
from rest_framework_simplejwt.tokens import AccessToken, RefreshToken
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken

pytestmark = pytest.mark.django_db
PASSWORD = 'Forest-Bridge!2026'


@pytest.fixture(autouse=True)
def isolated_throttle_cache():
    """认证限流不在不同测试间共享尝试次数。"""
    cache.clear()
    yield
    cache.clear()


def register(client, **changes):
    """只供本模块构造注册请求，不在日志中输出密码或令牌。"""
    fields = {'username': 'new_reader', 'email': 'reader@example.com',
              'password': PASSWORD, 'password_confirm': PASSWORD}
    fields.update(changes)
    return client.post('/api/auth/register/', fields, content_type='application/json')


def test_register_hashes_password_and_ignores_privilege_fields(client, django_user_model):
    """注册只能得到普通用户；响应白名单和密码哈希都由服务端保证。"""
    response = register(client, is_staff=True, is_superuser=True, is_active=False, bio='注入资料')
    assert response.status_code == 201
    user = django_user_model.objects.get(username='new_reader')
    assert user.password != PASSWORD and user.check_password(PASSWORD)
    assert user.is_active and not user.is_staff and not user.is_superuser and user.bio == ''
    assert set(response.json()) == {'id', 'username', 'email', 'bio', 'avatar', 'date_joined'}


@pytest.mark.parametrize('password', ['12345678', 'password', 'short', 'new_reader!2026'])
def test_registration_rejects_weak_password(client, django_user_model, password):
    """四类常见弱密码均不创建数据库用户。"""
    response = register(client, password=password, password_confirm=password)
    assert response.status_code == 400 and 'password' in response.json()
    assert not django_user_model.objects.exists()


def test_register_confirmation_duplicate_and_invalid_fields(client, django_user_model):
    """字段格式、两次密码及用户名冲突分别回显，避免脏数据入库。"""
    assert register(client, password_confirm='different').json()['password_confirm']
    assert register(client, username='invalid name').json()['username']
    assert register(client, email='bad-address').json()['email']
    cache.clear()
    assert register(client).status_code == 201
    cache.clear()
    assert register(client).status_code == 400
    assert django_user_model.objects.count() == 1


def test_unicode_username_is_normalized_before_uniqueness_check(client, django_user_model):
    """全角等规范等价用户名不能绕过唯一性检查。"""
    django_user_model.objects.create_user(username='ABC', password=PASSWORD)
    assert register(client, username='ＡＢＣ').json()['username']


def test_password_whitespace_is_preserved_in_registration_and_login(client):
    """密码是原文，不能像用户名一样自动去掉前后空格。"""
    password = f' {PASSWORD} '
    assert register(client, password=password, password_confirm=password).status_code == 201
    assert client.post('/api/auth/login/', {'username': 'new_reader', 'password': password}).status_code == 200
    assert client.post('/api/auth/login/', {'username': 'new_reader', 'password': PASSWORD}).status_code == 401


def test_register_then_login_and_me(client):
    """新用户可登录，拿到约定有效期的令牌并仅获取本人安全字段。"""
    assert register(client, username='ＡＢＣ', email='').status_code == 201
    login = client.post('/api/auth/login/', {'username': 'ＡＢＣ', 'password': PASSWORD})
    assert login.status_code == 200
    tokens = login.json()
    access, refresh = AccessToken(tokens['access']), RefreshToken(tokens['refresh'])
    assert access['exp'] - access['iat'] == 300
    assert refresh['exp'] - refresh['iat'] == 86400
    me = client.get('/api/auth/me/', HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
    assert me.status_code == 200 and me.json()['username'] == 'ABC'
    assert 'password' not in me.json() and 'is_staff' not in me.json()


def test_me_requires_jwt_and_admin_session_is_separate(client, author):
    """后台会话不能冒充论坛 JWT，匿名仍能浏览公开帖子。"""
    assert client.get('/api/auth/me/').status_code == 401
    client.force_login(author)
    assert client.get('/api/auth/me/').status_code == 401
    assert client.get('/api/auth/me/', HTTP_AUTHORIZATION='Bearer invalid').status_code == 401
    assert client.get('/api/posts/').status_code == 200


@pytest.mark.parametrize('username,password', [('alice', 'wrong'), ('unknown', PASSWORD)])
def test_login_failure_does_not_reveal_account(client, author, username, password):
    """错误密码与不存在的账号采用相同失败状态。"""
    response = client.post('/api/auth/login/', {'username': username, 'password': password})
    assert response.status_code == 401 and 'access' not in response.json()


def test_rotation_blacklists_old_refresh_and_logout_revokes_new_one(client, author):
    """刷新与退出真正撤销对应 refresh，并保留约定的 access 残余有效期。"""
    old = RefreshToken.for_user(author)
    result = client.post('/api/auth/refresh/', {'refresh': str(old)})
    assert result.status_code == 200
    tokens = result.json()
    assert tokens['refresh'] != str(old) and BlacklistedToken.objects.filter(token__jti=old['jti']).exists()
    assert client.post('/api/auth/refresh/', {'refresh': str(old)}).status_code == 401
    # 退出不需要有效 access，否则过期时可能无法撤销当前 refresh。
    assert client.post('/api/auth/logout/', {'refresh': tokens['refresh']}, HTTP_AUTHORIZATION='Bearer expired').status_code == 204
    assert client.post('/api/auth/refresh/', {'refresh': tokens['refresh']}).status_code == 401
    # access 的残余有效期是有意保留的契约，不能把本地清理当作立即撤销。
    assert client.get('/api/auth/me/', HTTP_AUTHORIZATION=f"Bearer {tokens['access']}").status_code == 200


@pytest.mark.parametrize('state', ['inactive', 'deleted', 'password_changed'])
def test_invalid_user_cannot_use_access_or_refresh(client, author, state):
    """数据库中的用户状态变化同时阻止旧 access、旧 refresh 和旧密码登录。"""
    token = RefreshToken.for_user(author)
    access = str(token.access_token)
    if state == 'inactive':
        author.is_active = False
        author.save()
    elif state == 'deleted':
        author.delete()
    else:
        author.set_password('Changed-Forest!2027')
        author.save()
    assert client.get('/api/auth/me/', HTTP_AUTHORIZATION=f'Bearer {access}').status_code == 401
    assert client.post('/api/auth/refresh/', {'refresh': str(token)}).status_code == 401
    assert client.post('/api/auth/login/', {'username': 'alice', 'password': '测试口令-Test2026!'}).status_code == 401


@pytest.mark.parametrize('kind', ['expired_access', 'expired_refresh', 'wrong_type', 'malformed'])
def test_invalid_token_is_rejected(client, author, kind):
    """过期、损坏与令牌类型错用都返回认证失败，不能作为普通错误放行。"""
    token = RefreshToken.for_user(author)
    if kind == 'expired_access':
        access = token.access_token
        access.set_exp(lifetime=timedelta(seconds=-1))
        response = client.get('/api/auth/me/', HTTP_AUTHORIZATION=f'Bearer {access}')
    else:
        if kind == 'expired_refresh':
            token.set_exp(lifetime=timedelta(seconds=-1))
        value = str(token.access_token) if kind == 'wrong_type' else 'invalid' if kind == 'malformed' else str(token)
        response = client.post('/api/auth/refresh/', {'refresh': value})
    assert response.status_code == 401


def test_login_and_registration_have_separate_ip_limits(client, author):
    """不同入口分别限流，伪造转发 IP 不能增加尝试额度。"""
    for _ in range(5):
        assert client.post('/api/auth/login/', {'username': 'alice', 'password': 'wrong'}).status_code == 401
    limited = client.post('/api/auth/login/', {'username': 'alice', 'password': 'wrong'}, HTTP_X_FORWARDED_FOR='203.0.113.9')
    assert limited.status_code == 429 and int(limited['Retry-After']) > 0
    for _ in range(3):
        assert register(client, password_confirm='wrong').status_code == 400
    assert register(client).status_code == 429


def test_flush_expired_tokens_removes_only_expired_records(author):
    """上线后的每日清理命令同时清理过期黑名单，不影响仍有效的会话。"""
    expired, live = RefreshToken.for_user(author), RefreshToken.for_user(author)
    expired.blacklist()
    OutstandingToken.objects.filter(jti=expired['jti']).update(expires_at=timezone.now() - timedelta(days=1))
    call_command('flushexpiredtokens')
    assert not OutstandingToken.objects.filter(jti=expired['jti']).exists()
    assert OutstandingToken.objects.filter(jti=live['jti']).exists()
