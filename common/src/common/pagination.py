from common.schemas import Schema

MAX_PAGE_SIZE = 200


class Page[ItemT](Schema):
    items: list[ItemT]
    total: int
    page: int
    size: int
