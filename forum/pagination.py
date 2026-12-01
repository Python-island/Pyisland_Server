"""论坛列表统一使用页码分页，限制客户端一次可以读取的数据量。"""

from rest_framework.pagination import PageNumberPagination


class ForumPagination(PageNumberPagination):
    """默认每页数量来自 settings，允许较小页长，但最多一次返回 50 条。"""

    page_size_query_param = 'page_size'
    max_page_size = 50
