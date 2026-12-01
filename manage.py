#!/usr/bin/env python
"""Django 管理命令入口，用于启动服务、迁移数据库和创建管理员。"""
import os
import sys


def main():
    """先指定项目配置，再把命令行参数交给 Django。"""
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'pyisland_bbs.settings')
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "无法导入 Django，请先执行 uv sync 安装依赖，并通过 uv run 运行管理命令。"
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == '__main__':
    main()
