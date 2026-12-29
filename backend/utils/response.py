"""统一 JSON 响应格式：{code, message, data}。"""
from flask import jsonify


def ok(data=None, message: str = "success", status: int = 200):
    """成功响应，业务码固定为 0。"""
    return jsonify({"code": 0, "message": message, "data": data}), status
