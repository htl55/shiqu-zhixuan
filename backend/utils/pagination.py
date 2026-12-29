"""分页参数解析与统一分页返回结构。"""
from flask import request
from flask_sqlalchemy.pagination import Pagination
from sqlalchemy import Select, func, select

from extensions import db
from utils.errors import ApiError

MAX_PAGE_SIZE = 50


def get_page_args() -> tuple[int, int]:
    """读取并校验 page / page_size 查询参数。"""
    page = request.args.get("page", default=1, type=int)
    page_size = request.args.get("page_size", default=10, type=int)
    if page is None or page < 1:
        raise ApiError("page 必须是不小于 1 的整数", code=40001, http_status=400)
    if page_size is None or page_size < 1 or page_size > MAX_PAGE_SIZE:
        raise ApiError(f"page_size 必须是 1~{MAX_PAGE_SIZE} 之间的整数", code=40001, http_status=400)
    return page, page_size


def paginate(stmt: Select, page: int, page_size: int, serializer) -> dict:
    """对 select 语句分页并序列化，返回 {list,total,page,page_size,pages}。"""
    pagination: Pagination = db.paginate(stmt, page=page, per_page=page_size, error_out=False)
    return {
        "list": [serializer(item) for item in pagination.items],
        "total": pagination.total,
        "page": pagination.page,
        "page_size": pagination.per_page,
        "pages": pagination.pages,
    }


def count_of(stmt: Select) -> int:
    """统计子查询行数（用于分类下的菜品数等）。"""
    return db.session.execute(select(func.count()).select_from(stmt.subquery())).scalar_one()
