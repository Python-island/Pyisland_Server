"""清理 media 中未被任何用户头像引用的文件；默认只列出，带 --delete 才删除。"""

from django.contrib.auth import get_user_model
from django.core.files.storage import default_storage
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = '列出 media/avatars 下未被用户引用的孤立文件；默认 dry-run，使用 --delete 删除。'

    def add_arguments(self, parser):
        parser.add_argument('--delete', action='store_true', help='真正删除孤立文件；不加时只输出清单。')

    def handle(self, *args, **options):
        """先收集引用集合，再遍历存储；只处理 avatars，避免误删其他媒体。"""
        referenced = {
            name.replace('\\', '/')
            for name in get_user_model().objects.exclude(avatar='').values_list('avatar', flat=True)
        }
        files = set(self._walk('avatars'))
        orphans = sorted(files - referenced)
        missing = sorted(referenced - files)

        for name in orphans:
            self.stdout.write(f'孤立文件：{name}')
        for name in missing:
            self.stderr.write(f'数据库引用的文件不存在：{name}')

        if not orphans:
            self.stdout.write('没有发现孤立头像文件。')
            return
        if not options['delete']:
            self.stdout.write(f'共 {len(orphans)} 个孤立文件；确认后执行：python manage.py cleanup_media --delete')
            return

        for name in orphans:
            default_storage.delete(name)
        self.stdout.write(self.style.SUCCESS(f'已删除 {len(orphans)} 个孤立文件。'))

    def _walk(self, prefix):
        """递归列出存储中的文件；目录不存在时返回空列表。"""
        try:
            directories, files = default_storage.listdir(prefix)
        except (FileNotFoundError, NotImplementedError, OSError):
            return []
        for name in files:
            yield f'{prefix}/{name}'
        for directory in directories:
            yield from self._walk(f'{prefix}/{directory}')
