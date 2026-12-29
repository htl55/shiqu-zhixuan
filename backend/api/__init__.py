"""API 蓝图包：auth / menu / orders 三个蓝图，统一挂载在 /api 前缀下。"""
from api.auth import auth_bp
from api.menu import menu_bp
from api.orders import orders_bp

ALL_BLUEPRINTS = (auth_bp, menu_bp, orders_bp)
