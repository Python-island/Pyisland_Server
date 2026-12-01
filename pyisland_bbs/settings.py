"""Django 项目配置：读取环境变量，并装配应用、数据库和中间件。

本地开发值放在不提交 Git 的 .env 中，进程环境变量具有更高优先级。
配置参考：https://docs.djangoproject.com/en/6.1/ref/settings/
"""

from pathlib import Path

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


# 应用注册：先保留 Django 自带后台，再注册接口与本项目的业务模块。

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'rest_framework',
    'corsheaders',
    'accounts.apps.AccountsConfig',
    'forum.apps.ForumConfig',
]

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

# 默认允许公开读取，写操作必须登录；健康接口会显式声明公开访问。
REST_FRAMEWORK = {
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticatedOrReadOnly',
    ],
    # 板块、帖子、评论均返回 count/next/previous/results，不无限返回整表。
    'DEFAULT_PAGINATION_CLASS': 'forum.pagination.ForumPagination',
    'PAGE_SIZE': 10,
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
