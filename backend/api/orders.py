"""订单蓝图：下单、订单列表（分页/状态筛选）、订单详情、取消、确认取餐、状态统计。"""
import secrets
from datetime import datetime

from flask import Blueprint, g, request
from sqlalchemy import select

from extensions import db
from models import Dish, Order, OrderItem, PICKUP_TYPES
from utils.auth import login_required
from utils.errors import ApiError
from utils.pagination import get_page_args, paginate
from utils.response import ok

orders_bp = Blueprint("orders", __name__, url_prefix="/api/orders")

MAX_KINDS_PER_ORDER = 20
MAX_COUNT_PER_ORDER = 50
MAX_QUANTITY_PER_ITEM = 20


def _json_body() -> dict:
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ApiError("请求体必须是合法的 JSON 对象", code=40001, http_status=400)
    return data


def _get_own_order(order_id: int, lock: bool = False) -> Order:
    stmt = select(Order).where(Order.id == order_id)
    if lock:
        stmt = stmt.with_for_update()
    order = db.session.execute(stmt).scalar_one_or_none()
    if order is None:
        raise ApiError(f"订单 {order_id} 不存在", code=40401, http_status=404)
    if order.user_id != g.current_user.id:
        raise ApiError("无权访问他人的订单", code=40301, http_status=403)
    return order


@orders_bp.post("")
@login_required
def create_order():
    data = _json_body()
    raw_items = data.get("items")
    if not isinstance(raw_items, list) or not raw_items:
        raise ApiError("items 不能为空，且必须是 [{dish_id, quantity}] 数组", code=40001, http_status=400)

    # 合并重复菜品
    merged: dict[int, int] = {}
    for raw in raw_items:
        if not isinstance(raw, dict):
            raise ApiError("items 的每一项都必须是对象", code=40001, http_status=400)
        dish_id = raw.get("dish_id")
        quantity = raw.get("quantity", 1)
        if not isinstance(dish_id, int) or isinstance(dish_id, bool):
            raise ApiError("dish_id 必须是整数", code=40001, http_status=400)
        if not isinstance(quantity, int) or isinstance(quantity, bool) or not 1 <= quantity <= MAX_QUANTITY_PER_ITEM:
            raise ApiError(f"quantity 必须是 1~{MAX_QUANTITY_PER_ITEM} 的整数", code=40001, http_status=400)
        merged[dish_id] = merged.get(dish_id, 0) + quantity

    if len(merged) > MAX_KINDS_PER_ORDER:
        raise ApiError(f"单次最多点 {MAX_KINDS_PER_ORDER} 种菜品", code=40001, http_status=400)
    total_count = sum(merged.values())
    if total_count > MAX_COUNT_PER_ORDER:
        raise ApiError(f"单次最多点 {MAX_COUNT_PER_ORDER} 份", code=40001, http_status=400)

    pickup_type = str(data.get("pickup_type") or "自提").strip()
    if pickup_type not in PICKUP_TYPES:
        raise ApiError(f"pickup_type 只能是 {' 或 '.join(PICKUP_TYPES)}", code=40001, http_status=400)

    remark = str(data.get("remark") or "").strip()
    if len(remark) > 100:
        raise ApiError("remark 长度不能超过 100 个字符", code=40001, http_status=400)

    # 锁定菜品行，校验状态与库存
    dishes = db.session.execute(
        select(Dish).where(Dish.id.in_(merged.keys())).with_for_update()
    ).scalars().all()
    by_id = {d.id: d for d in dishes}
    missing = [str(did) for did in merged if did not in by_id]
    if missing:
        raise ApiError(f"菜品不存在：{', '.join(missing)}", code=40401, http_status=404)

    for dish_id, quantity in merged.items():
        dish = by_id[dish_id]
        if dish.status != 1:
            raise ApiError(f"「{dish.name}」已下架，无法下单", code=40904, http_status=409, data={"dish_id": dish.id})
        if dish.stock < quantity:
            raise ApiError(
                f"「{dish.name}」库存不足，仅剩 {dish.stock} 份",
                code=40902,
                http_status=409,
                data={"dish_id": dish.id, "stock": dish.stock, "need": quantity},
            )

    now = datetime.now()
    total_amount = sum(by_id[did].price * qty for did, qty in merged.items())
    order_no = "SQ" + now.strftime("%Y%m%d%H%M%S") + f"{secrets.randbelow(900) + 100}"

    try:
        order = Order(
            order_no=order_no,
            user_id=g.current_user.id,
            total_amount=total_amount,
            total_count=total_count,
            pickup_type=pickup_type,
            remark=remark,
            status="待取餐",
            created_at=now,
        )
        db.session.add(order)
        db.session.flush()
        for dish_id, quantity in merged.items():
            dish = by_id[dish_id]
            db.session.add(
                OrderItem(
                    order_id=order.id,
                    dish_id=dish.id,
                    dish_name=dish.name,
                    emoji=dish.emoji,
                    unit_price=dish.price,
                    quantity=quantity,
                    subtotal=dish.price * quantity,
                )
            )
            dish.stock -= quantity
            dish.sales += quantity
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise

    return ok(order.to_dict(), "下单成功", 201)


@orders_bp.get("")
@login_required
def list_orders():
    page, page_size = get_page_args()
    status = (request.args.get("status") or "").strip()
    stmt = select(Order).where(Order.user_id == g.current_user.id)
    if status:
        if status not in ("待取餐", "已完成", "已取消"):
            raise ApiError("status 仅支持 待取餐 / 已完成 / 已取消", code=40001, http_status=400)
        stmt = stmt.where(Order.status == status)
    stmt = stmt.order_by(Order.created_at.desc(), Order.id.desc())
    result = paginate(stmt, page, page_size, Order.to_dict)
    result["filters"] = {"status": status}
    return ok(result)


@orders_bp.get("/stats")
@login_required
def order_stats():
    from sqlalchemy import func

    rows = db.session.execute(
        select(Order.status, func.count()).where(Order.user_id == g.current_user.id).group_by(Order.status)
    ).all()
    stats = {"待取餐": 0, "已完成": 0, "已取消": 0}
    for status, count in rows:
        stats[status] = count
    stats["全部"] = sum(stats.values())
    return ok(stats)


@orders_bp.get("/<int:order_id>")
@login_required
def get_order(order_id: int):
    return ok(_get_own_order(order_id).to_dict())


@orders_bp.post("/<int:order_id>/cancel")
@login_required
def cancel_order(order_id: int):
    order = _get_own_order(order_id, lock=True)
    if order.status != "待取餐":
        raise ApiError(
            f"当前订单状态为「{order.status}」，仅「待取餐」订单可以取消",
            code=40903,
            http_status=409,
            data={"order_id": order.id, "status": order.status},
        )
    try:
        for item in order.items:
            dish = db.session.get(Dish, item.dish_id)
            if dish is not None:
                dish.stock += item.quantity
                dish.sales = max(0, dish.sales - item.quantity)
        order.status = "已取消"
        order.cancelled_at = datetime.now()
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise
    return ok(order.to_dict(), "订单已取消，库存已返还")


@orders_bp.post("/<int:order_id>/finish")
@login_required
def finish_order(order_id: int):
    order = _get_own_order(order_id, lock=True)
    if order.status != "待取餐":
        raise ApiError(
            f"当前订单状态为「{order.status}」，仅「待取餐」订单可以确认取餐",
            code=40903,
            http_status=409,
            data={"order_id": order.id, "status": order.status},
        )
    try:
        order.status = "已完成"
        order.finished_at = datetime.now()
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise
    return ok(order.to_dict(), "已确认取餐")
