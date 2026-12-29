"""菜单蓝图：分类列表、菜品分页列表/筛选/排序、菜品详情。"""
from flask import Blueprint, request
from sqlalchemy import func, or_, select

from extensions import db
from models import Category, Dish
from utils.errors import ApiError
from utils.pagination import get_page_args, paginate
from utils.response import ok

menu_bp = Blueprint("menu", __name__, url_prefix="/api")

SORT_OPTIONS = {
    "default": (Dish.is_recommend.desc(), Dish.sales.desc(), Dish.id.asc()),
    "sales": (Dish.sales.desc(), Dish.id.asc()),
    "price_asc": (Dish.price.asc(), Dish.id.asc()),
    "price_desc": (Dish.price.desc(), Dish.id.asc()),
}


@menu_bp.get("/categories")
def list_categories():
    rows = db.session.execute(
        select(Category, func.count(Dish.id))
        .outerjoin(Dish, (Dish.category_id == Category.id) & (Dish.status == 1))
        .group_by(Category.id)
        .order_by(Category.sort_order.asc(), Category.id.asc())
    ).all()
    return ok([category.to_dict(dish_count=count) for category, count in rows])


@menu_bp.get("/dishes")
def list_dishes():
    page, page_size = get_page_args()
    stmt = select(Dish).where(Dish.status == 1)

    category_id = request.args.get("category_id", type=int)
    if category_id is not None:
        exists = db.session.get(Category, category_id)
        if exists is None:
            raise ApiError(f"分类 {category_id} 不存在", code=40401, http_status=404)
        stmt = stmt.where(Dish.category_id == category_id)

    keyword = (request.args.get("keyword") or "").strip()
    if keyword:
        if len(keyword) > 30:
            raise ApiError("keyword 长度不能超过 30 个字符", code=40001, http_status=400)
        like = f"%{keyword}%"
        stmt = stmt.where(or_(Dish.name.like(like), Dish.description.like(like), Dish.tags.like(like)))

    recommend = request.args.get("recommend", type=int)
    if recommend is not None:
        if recommend not in (0, 1):
            raise ApiError("recommend 只能是 0 或 1", code=40001, http_status=400)
        stmt = stmt.where(Dish.is_recommend == bool(recommend))

    sort = (request.args.get("sort") or "default").strip()
    if sort not in SORT_OPTIONS:
        raise ApiError(f"sort 仅支持 {', '.join(SORT_OPTIONS)}", code=40001, http_status=400)
    stmt = stmt.order_by(*SORT_OPTIONS[sort])

    result = paginate(stmt, page, page_size, Dish.to_dict)
    result["filters"] = {"category_id": category_id, "keyword": keyword, "recommend": recommend, "sort": sort}
    return ok(result)


@menu_bp.get("/dishes/<int:dish_id>")
def get_dish(dish_id: int):
    dish = db.session.get(Dish, dish_id)
    if dish is None or dish.status != 1:
        raise ApiError(f"菜品 {dish_id} 不存在或已下架", code=40401, http_status=404)
    return ok(dish.to_dict())
