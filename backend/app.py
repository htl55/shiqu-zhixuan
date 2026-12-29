"""Flask 应用工厂：注册扩展、蓝图、全局异常处理，并托管 H5 联调端静态文件。"""
import logging
import traceback
from pathlib import Path

from flask import Flask, jsonify, redirect, request, send_from_directory
from sqlalchemy import text
from werkzeug.exceptions import HTTPException

from api import ALL_BLUEPRINTS
from config import build_config
from extensions import db
from utils.errors import ApiError
from utils.response import ok

BASE_DIR = Path(__file__).resolve().parent
WEB_DIR = BASE_DIR.parent / "web"

logger = logging.getLogger("shiqu")


def create_app(config: dict | None = None) -> Flask:
    app = Flask(__name__, static_folder=None)
    app.json.ensure_ascii = False
    app.config.update(build_config())
    if config:
        app.config.update(config)

    db.init_app(app)

    for blueprint in ALL_BLUEPRINTS:
        app.register_blueprint(blueprint)

    # ---------- 全局异常处理：统一输出 {code, message, data} ----------
    @app.errorhandler(ApiError)
    def handle_api_error(err: ApiError):
        return jsonify({"code": err.code, "message": err.message, "data": err.data}), err.http_status

    @app.errorhandler(HTTPException)
    def handle_http_error(err: HTTPException):
        mapping = {400: 40001, 404: 40401, 405: 40501, 413: 41301}
        messages = {
            400: "请求参数不合法",
            404: "接口或资源不存在",
            405: "请求方法不被允许",
            413: "请求体过大",
        }
        code = mapping.get(err.code, 40001)
        message = messages.get(err.code, err.description or "请求失败")
        return jsonify({"code": code, "message": message, "data": None}), err.code or 500

    @app.errorhandler(Exception)
    def handle_unexpected(err: Exception):
        if isinstance(err, HTTPException):
            return handle_http_error(err)
        logger.error("未捕获异常 %s %s: %s\n%s", request.method, request.path, err, traceback.format_exc())
        return jsonify({"code": 50000, "message": "服务器内部错误，请稍后重试", "data": None}), 500

    # ---------- 健康检查 ----------
    @app.get("/api/health")
    def health():
        try:
            version = db.session.execute(text("SELECT VERSION()")).scalar_one()
            return ok({"status": "ok", "database": "connected", "mysql_version": str(version)})
        except Exception as exc:  # pragma: no cover - 数据库不可用时的降级返回
            db.session.rollback()
            return ok({"status": "degraded", "database": "disconnected", "error": type(exc).__name__}, "数据库不可用", 503)

    # ---------- H5 联调端（与小程序端调用同一套 /api 接口） ----------
    @app.get("/")
    def index():
        return redirect("/h5/")

    @app.get("/h5/")
    def h5_index():
        return send_from_directory(WEB_DIR, "index.html")

    @app.get("/h5/<path:filename>")
    def h5_static(filename: str):
        return send_from_directory(WEB_DIR, filename)

    return app


if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=5000, debug=False)
