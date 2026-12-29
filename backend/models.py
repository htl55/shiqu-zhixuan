"""ORM 模型：与 sql/init.sql 中的五张表一一对应。"""
from datetime import datetime

from extensions import db

ORDER_STATUS = ("待取餐", "已完成", "已取消")
PICKUP_TYPES = ("自提", "堂食")


def _fmt(dt: datetime | None) -> str | None:
    return dt.strftime("%Y-%m-%d %H:%M:%S") if dt else None


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(30), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    nickname = db.Column(db.String(30), nullable=False)
    phone = db.Column(db.String(20))
    created_at = db.Column(db.DateTime, default=datetime.now, nullable=False)

    orders = db.relationship("Order", back_populates="user", lazy="select")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "username": self.username,
            "nickname": self.nickname,
            "phone": self.phone or "",
            "created_at": _fmt(self.created_at),
        }


class Category(db.Model):
    __tablename__ = "categories"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(30), unique=True, nullable=False)
    icon = db.Column(db.String(8), default="", nullable=False)
    sort_order = db.Column(db.Integer, default=0, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.now, nullable=False)

    dishes = db.relationship("Dish", back_populates="category", lazy="select")

    def to_dict(self, dish_count: int | None = None) -> dict:
        data = {
            "id": self.id,
            "name": self.name,
            "icon": self.icon,
            "sort_order": self.sort_order,
        }
        if dish_count is not None:
            data["dish_count"] = dish_count
        return data


class Dish(db.Model):
    __tablename__ = "dishes"

    id = db.Column(db.Integer, primary_key=True)
    category_id = db.Column(db.Integer, db.ForeignKey("categories.id"), nullable=False)
    name = db.Column(db.String(60), nullable=False)
    description = db.Column(db.String(200), default="", nullable=False)
    price = db.Column(db.Numeric(8, 2), nullable=False)
    kcal = db.Column(db.Integer, default=0, nullable=False)
    tags = db.Column(db.String(60), default="", nullable=False)
    emoji = db.Column(db.String(8), default="🥗", nullable=False)
    stock = db.Column(db.Integer, default=0, nullable=False)
    sales = db.Column(db.Integer, default=0, nullable=False)
    is_recommend = db.Column(db.Boolean, default=False, nullable=False)
    status = db.Column(db.SmallInteger, default=1, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.now, nullable=False)

    category = db.relationship("Category", back_populates="dishes", lazy="joined")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "category_id": self.category_id,
            "category_name": self.category.name if self.category else "",
            "name": self.name,
            "description": self.description,
            "price": float(self.price),
            "kcal": self.kcal,
            "tags": [t for t in self.tags.split(",") if t],
            "emoji": self.emoji,
            "stock": self.stock,
            "sales": self.sales,
            "is_recommend": bool(self.is_recommend),
            "status": self.status,
        }


class Order(db.Model):
    __tablename__ = "orders"

    id = db.Column(db.BigInteger, primary_key=True)
    order_no = db.Column(db.String(24), unique=True, nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    total_amount = db.Column(db.Numeric(10, 2), default=0, nullable=False)
    total_count = db.Column(db.Integer, default=0, nullable=False)
    pickup_type = db.Column(db.String(10), default="自提", nullable=False)
    remark = db.Column(db.String(200), default="", nullable=False)
    status = db.Column(db.String(10), default="待取餐", nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.now, nullable=False)
    finished_at = db.Column(db.DateTime)
    cancelled_at = db.Column(db.DateTime)

    user = db.relationship("User", back_populates="orders", lazy="joined")
    items = db.relationship(
        "OrderItem",
        back_populates="order",
        lazy="selectin",
        cascade="all, delete-orphan",
        order_by="OrderItem.id",
    )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "order_no": self.order_no,
            "user_id": self.user_id,
            "total_amount": float(self.total_amount),
            "total_count": self.total_count,
            "pickup_type": self.pickup_type,
            "remark": self.remark,
            "status": self.status,
            "created_at": _fmt(self.created_at),
            "finished_at": _fmt(self.finished_at),
            "cancelled_at": _fmt(self.cancelled_at),
            "items": [item.to_dict() for item in self.items],
        }


class OrderItem(db.Model):
    __tablename__ = "order_items"

    id = db.Column(db.BigInteger, primary_key=True)
    order_id = db.Column(db.BigInteger, db.ForeignKey("orders.id"), nullable=False)
    dish_id = db.Column(db.Integer, db.ForeignKey("dishes.id"), nullable=False)
    dish_name = db.Column(db.String(60), nullable=False)
    emoji = db.Column(db.String(8), default="", nullable=False)
    unit_price = db.Column(db.Numeric(8, 2), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    subtotal = db.Column(db.Numeric(10, 2), nullable=False)

    order = db.relationship("Order", back_populates="items")

    def to_dict(self) -> dict:
        return {
            "dish_id": self.dish_id,
            "dish_name": self.dish_name,
            "emoji": self.emoji,
            "unit_price": float(self.unit_price),
            "quantity": self.quantity,
            "subtotal": float(self.subtotal),
        }
