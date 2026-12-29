"""token 登录态：PyJWT 签发与校验，以及 @login_required 装饰器。"""
from datetime import datetime, timedelta, timezone
from functools import wraps

import jwt
from flask import current_app, g, request

from extensions import db
from models import User
from utils.errors import ApiError


def create_token(user: User) -> tuple[str, int]:
    """签发 HS256 token，返回 (token, 有效期秒数)。"""
    expire_hours = current_app.config["JWT_EXPIRE_HOURS"]
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user.id),
        "username": user.username,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(hours=expire_hours)).timestamp()),
    }
    token = jwt.encode(payload, current_app.config["JWT_SECRET"], algorithm="HS256")
    return token, expire_hours * 3600


def decode_token(token: str) -> dict:
    """解析并校验 token，失败统一抛出 40102。"""
    try:
        return jwt.decode(token, current_app.config["JWT_SECRET"], algorithms=["HS256"])
    except jwt.ExpiredSignatureError:
        raise ApiError("登录已过期，请重新登录", code=40102, http_status=401)
    except jwt.InvalidTokenError:
        raise ApiError("token 无效，请重新登录", code=40102, http_status=401)


def login_required(view):
    """要求请求头携带 Authorization: Bearer <token>，并把当前用户放入 g.current_user。"""

    @wraps(view)
    def wrapper(*args, **kwargs):
        header = request.headers.get("Authorization", "").strip()
        if not header:
            raise ApiError("未登录，请在请求头携带 Authorization: Bearer <token>", code=40101, http_status=401)
        parts = header.split()
        if len(parts) != 2 or parts[0].lower() != "bearer":
            raise ApiError("Authorization 格式应为 Bearer <token>", code=40101, http_status=401)
        payload = decode_token(parts[1])
        try:
            user_id = int(payload.get("sub", ""))
        except (TypeError, ValueError):
            raise ApiError("token 载荷不合法，请重新登录", code=40102, http_status=401)
        user = db.session.get(User, user_id)
        if user is None:
            raise ApiError("用户不存在或已注销，请重新登录", code=40102, http_status=401)
        g.current_user = user
        return view(*args, **kwargs)

    return wrapper
