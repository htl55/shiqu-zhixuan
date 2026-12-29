"""应用配置：所有敏感项都从环境变量读取，不在源码写死密码。"""
import os
from urllib.parse import quote_plus


def build_config() -> dict:
    """构建 Flask 配置字典。"""
    host = os.getenv("MYSQL_HOST", "127.0.0.1")
    port = int(os.getenv("MYSQL_PORT", "3306"))
    user = os.getenv("MYSQL_USER", "root")
    password = os.getenv("MYSQL_PASSWORD", "")
    database = os.getenv("MYSQL_DB", "shiqu_zhixuan")

    uri = (
        f"mysql+pymysql://{quote_plus(user)}:{quote_plus(password)}"
        f"@{host}:{port}/{database}?charset=utf8mb4"
    )
    return {
        "APP_NAME": "食趣智选",
        "SQLALCHEMY_DATABASE_URI": uri,
        "SQLALCHEMY_TRACK_MODIFICATIONS": False,
        "SQLALCHEMY_ENGINE_OPTIONS": {"pool_pre_ping": True, "pool_recycle": 280},
        # 本地开发默认密钥（32 字节以上），生产环境请通过环境变量覆盖
        "JWT_SECRET": os.getenv("JWT_SECRET", "shiqu-zhixuan-local-dev-secret-please-override"),
        "JWT_EXPIRE_HOURS": int(os.getenv("JWT_EXPIRE_HOURS", "24")),
        "MAX_CONTENT_LENGTH": 1 * 1024 * 1024,
    }
