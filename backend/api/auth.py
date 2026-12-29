"""认证蓝图：注册、登录（签发 token）、当前用户资料。"""
import re

from flask import Blueprint, g, request
from sqlalchemy import func, select
from werkzeug.security import check_password_hash, generate_password_hash

from extensions import db
from models import Order, User
from utils.auth import create_token, login_required
from utils.errors import ApiError
from utils.response import ok

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")

USERNAME_RE = re.compile(r"^[A-Za-z0-9_]{3,20}$")


def _json_body() -> dict:
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ApiError("请求体必须是合法的 JSON 对象", code=40001, http_status=400)
    return data


@auth_bp.post("/register")
def register():
    data = _json_body()
    username = str(data.get("username", "")).strip()
    password = str(data.get("password", ""))
    nickname = str(data.get("nickname", "")).strip() or username

    if not USERNAME_RE.match(username):
        raise ApiError("username 需为 3~20 位字母、数字或下划线", code=40001, http_status=400)
    if not 6 <= len(password) <= 32:
        raise ApiError("password 长度需为 6~32 位", code=40001, http_status=400)
    if not 1 <= len(nickname) <= 20:
        raise ApiError("nickname 长度需为 1~20 个字符", code=40001, http_status=400)

    exists = db.session.execute(select(User).where(User.username == username)).scalar_one_or_none()
    if exists:
        raise ApiError(f"用户名「{username}」已被注册", code=40901, http_status=409)

    user = User(
        username=username,
        password_hash=generate_password_hash(password, method="pbkdf2:sha256"),
        nickname=nickname,
    )
    db.session.add(user)
    db.session.commit()
    return ok({"user": user.to_dict()}, "注册成功", 201)


@auth_bp.post("/login")
def login():
    data = _json_body()
    username = str(data.get("username", "")).strip()
    password = str(data.get("password", ""))
    if not username or not password:
        raise ApiError("username 与 password 不能为空", code=40001, http_status=400)

    user = db.session.execute(select(User).where(User.username == username)).scalar_one_or_none()
    if user is None or not check_password_hash(user.password_hash, password):
        raise ApiError("用户名或密码错误", code=40103, http_status=401)

    token, expires_in = create_token(user)
    return ok(
        {"token": token, "token_type": "Bearer", "expires_in": expires_in, "user": user.to_dict()},
        "登录成功",
    )


@auth_bp.get("/profile")
@login_required
def profile():
    user: User = g.current_user
    rows = db.session.execute(
        select(Order.status, func.count()).where(Order.user_id == user.id).group_by(Order.status)
    ).all()
    stats = {"待取餐": 0, "已完成": 0, "已取消": 0}
    for status, count in rows:
        stats[status] = count
    return ok({"user": user.to_dict(), "order_stats": stats})
