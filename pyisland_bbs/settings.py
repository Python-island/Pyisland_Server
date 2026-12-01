"""Django 项目配置：读取环境变量，并装配应用、数据库和中间件。

本地开发值放在不提交 Git 的 .env 中，进程环境变量具有更高优先级。
配置参考：https://docs.djangoproject.com/en/6.1/ref/settings/
"""

from pathlib import Path
from datetime import timedelta

import environ

# 以项目根目录为基准，避免从不同工作目录启动时找错文件。
BASE_DIR = Path(__file__).resolve().parent.parent

# 未显式开启时默认关闭调试；read_env 不覆盖已存在的进程环境变量。
env = environ.Env(DEBUG=(bool, False))
environ.Env.read_env(BASE_DIR / '.env')


# 必须从环境中提供密钥，缺失时直接报错，避免使用写死的默认密钥。
SECRET_KEY = env('SECRET_KEY')

# 生产环境必须关闭，防止错误页面泄露内部配置。
DEBUG = env('DEBUG')

ALLOWED_HOSTS = env.list('ALLOWED_HOSTS', default=['localhost', '127.0.0.1', '[::1]'])


# Unfold 必须放在原生 Admin 前面，确保模板和静态资源优先使用主题版本。

INSTALLED_APPS = [
    'unfold',
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'rest_framework',
    'rest_framework_simplejwt.token_blacklist',
    'corsheaders',
    'accounts.apps.AccountsConfig',
    'forum.apps.ForumConfig',
]

# 后台仍使用 Django 的认证与权限，只通过 Unfold 调整界面和表单组件。
UNFOLD = {
    'SITE_TITLE': 'Pyisland 管理后台',
    'SITE_HEADER': 'Pyisland',
    'SITE_SUBHEADER': '论坛管理',
    'SITE_SYMBOL': 'forum',
    # 本地前端在 Vite 端口；生产默认同域根路径，也可通过环境变量指定完整网址。
    'SITE_URL': env('FRONTEND_URL', default='http://127.0.0.1:5173/' if DEBUG else '/'),
    # 保留默认的按权限生成菜单逻辑，不用固定导航暴露无权访问的管理项。
    'SIDEBAR': {'show_search': True},
    # 使用与论坛品牌接近的绿色；不指定 THEME，让用户自行切换明暗模式。
    'COLORS': {
        'primary': {
            '50': '#f0f7f4', '100': '#e0efe8', '200': '#bddcd0',
            '300': '#8fc1ad', '400': '#5da28a', '500': '#3b856e',
            '600': '#236b59', '700': '#1c5647', '800': '#184538',
            '900': '#15392f', '950': '#0a211b',
        },
    },
}

# 自定义用户必须在首次迁移前确定；所有用户外键都引用这个配置。
AUTH_USER_MODEL = 'accounts.User'
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# 中间件按请求顺序执行；CORS 放在 CommonMiddleware 前，确保响应有跨域头。
MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'pyisland_bbs.urls'

# 论坛前端由 Vue 展示；模板引擎仍供 Django Admin 使用。
TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'pyisland_bbs.wsgi.application'


# 数据库地址从环境读取，开发期默认使用根目录下的 SQLite 文件。

DATABASES = {
    'default': env.db('DATABASE_URL', default=f'sqlite:///{BASE_DIR / "db.sqlite3"}'),
}

if DATABASES['default']['ENGINE'] == 'django.db.backends.sqlite3':
    # 相对路径始终落到项目根目录；内存数据库是测试使用的特殊值。
    database_name = DATABASES['default']['NAME']
    if database_name != ':memory:' and not Path(database_name).is_absolute():
        DATABASES['default']['NAME'] = BASE_DIR / database_name

# Vite 代理请求本身是同源的；此白名单供直接访问后端的本地前端地址使用。
CORS_ALLOWED_ORIGINS = env.list('CORS_ALLOWED_ORIGINS', default=[])
CORS_URLS_REGEX = r'^/api/.*$'

# API 只使用 JWT；后台继续使用 Django 会话。公开阅读视图显式声明 AllowAny。
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ],
    # 板块、帖子、评论均返回 count/next/previous/results，不无限返回整表。
    'DEFAULT_PAGINATION_CLASS': 'forum.pagination.ForumPagination',
    'PAGE_SIZE': 10,
    'DEFAULT_THROTTLE_RATES': {
        'login': '5/minute', 'register': '3/hour',
        'refresh': '30/minute', 'logout': '30/minute',
    },
    # 当前直连部署不信任来访者提供的 X-Forwarded-For；部署代理时再明确可信链路。
    'NUM_PROXIES': 0,
}

# refresh 轮换后旧值立即进入黑名单；退出撤销 refresh，access 最长存活五分钟。
SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(minutes=5),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=1),
    'ROTATE_REFRESH_TOKENS': True,
    'BLACKLIST_AFTER_ROTATION': True,
    # 密码变更同时使旧令牌失效；自定义刷新序列化器也执行这项检查。
    'CHECK_REVOKE_TOKEN': True,
}


# 密码校验器供后台创建用户及后续注册接口使用。

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]


# 中文管理界面；数据库按时区感知时间存储，本地按上海时区展示。

LANGUAGE_CODE = 'zh-hans'

TIME_ZONE = 'Asia/Shanghai'

USE_I18N = True

USE_TZ = True


# staticfiles 是 collectstatic 的输出；media 独立保存用户上传文件。

STATIC_URL = 'static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'


# 开发期邮件只输出到控制台；正式邮件服务在部署阶段配置。

MAILERS = {
    'default': {
        'BACKEND': 'django.core.mail.backends.console.EmailBackend',
    },
}
