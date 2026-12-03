"""批量压缩历史头像；默认只预览，带 --apply 才写入并删除旧文件。"""

from PIL import Image
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from accounts.images import AVATAR_MAX_EDGE, AVATAR_TARGET_BYTES, AvatarImageError, prepare_avatar


class Command(BaseCommand):
    help = '压缩已有头像为 256px 内的 WebP；默认 dry-run，使用 --apply 真正写入。'

    def add_arguments(self, parser):
        parser.add_argument('--apply', action='store_true', help='执行压缩并删除旧文件；不加时只输出计划。')

    def handle(self, *args, **options):
        """逐用户处理；单条失败只报告，不中断其余头像。"""
        apply = options['apply']
        users = get_user_model().objects.exclude(avatar='').order_by('pk')
        changed = skipped = failed = 0

        for user in users.iterator():
            try:
                with user.avatar.open('rb') as source:
                    already = self._is_optimized(source, user.avatar.size)
                if already:
                    skipped += 1
                    continue
                if not apply:
                    changed += 1
                    self.stdout.write(f'[dry-run] {user.pk} {user.username}: {user.avatar.name} 需要压缩')
                    continue

                with user.avatar.open('rb') as source:
                    processed = prepare_avatar(source)
                old_name = user.avatar.name
                user.avatar.save(processed.name, processed, save=False)
                user.save(update_fields=['avatar'])
                if old_name != user.avatar.name:
                    user.avatar.storage.delete(old_name)
                changed += 1
                self.stdout.write(self.style.SUCCESS(f'{user.pk} {user.username}: {old_name} -> {user.avatar.name}'))
            except (AvatarImageError, OSError, ValueError) as error:
                failed += 1
                self.stderr.write(f'{user.pk} {user.username}: 跳过（{error}）')

        mode = '已压缩' if apply else '待压缩'
        self.stdout.write(f'{mode} {changed} 个，跳过 {skipped} 个，失败 {failed} 个。')
        if not apply and changed:
            self.stdout.write('确认无误后执行：python manage.py compress_avatars --apply')

    @staticmethod
    def _is_optimized(source, size):
        """已经是 256px 内、30KB 内且格式为 WebP 的头像无需重复有损压缩。"""
        with Image.open(source) as image:
            return image.format == 'WEBP' and max(image.size) <= AVATAR_MAX_EDGE and size <= AVATAR_TARGET_BYTES
