from rest_framework.pagination import PageNumberPagination


class StandardPagination(PageNumberPagination):
    """
    Пагінація з обмеженням максимального розміру сторінки.
    Аналог EventQueryParameters.PageSize з межами 1..100.
    """

    page_size = 10
    page_size_query_param = "page_size"
    max_page_size = 100
