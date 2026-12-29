"""生成数据库真实查询截图：调用本机 mysql 客户端执行查询，把真实输出渲染成终端风格 PNG。

用法：
  MYSQL_PWD=*** python tools/make_db_shots.py
输出： screenshots/db/01_数据库表与行数.png、02_菜品测试数据.png、03_订单与明细.png
"""
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from terminal_render import render_terminal  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "screenshots" / "db"
OUT.mkdir(parents=True, exist_ok=True)

MYSQL = os.getenv("MYSQL_BIN", r"D:\mysql-8.0.28-winx64\bin\mysql.exe")
HOST = os.getenv("MYSQL_HOST", "127.0.0.1")
USER = os.getenv("MYSQL_USER", "root")
DB = os.getenv("MYSQL_DB", "shiqu_zhixuan")


def query(sql):
    env = os.environ.copy()
    env["MYSQL_PWD"] = os.getenv("MYSQL_PASSWORD", "")
    out = subprocess.run(
        [MYSQL, f"-h{HOST}", f"-u{USER}", "-D", DB, "--default-character-set=utf8mb4", "-t", "-e", sql],
        capture_output=True, text=True, encoding="utf-8", env=env, timeout=30,
    )
    if out.returncode != 0:
        raise RuntimeError(out.stderr[:300])
    return out.stdout.rstrip("\n")


def build(name, title, queries):
    lines = [("cmd", f"PS shiqu-zhixuan> mysql -h{HOST} -uroot -p -D {DB} --default-character-set=utf8mb4 -t"),
             ("dim", f"mysql> USE {DB};")]
    for sql in queries:
        cmd = "mysql> " + sql
        # 终端按行宽换行显示（仅影响展示，不改变实际执行的 SQL）
        while len(cmd) > 112:
            cut = cmd.rfind(" ", 0, 112)
            cut = cut if cut > 20 else 112
            lines.append(("cmd", cmd[:cut]))
            cmd = "    -> " + cmd[cut:].lstrip()
        lines.append(("cmd", cmd))
        for row in query(sql).splitlines():
            lines.append(("out", row))
    size = render_terminal(lines, str(OUT / name), title, scale=2, font_size=12, line_gap=5)
    print("saved", name, size, "lines", len(lines))


def main():
    build("01_数据库表与行数.png", "MySQL 8.0.28 · shiqu_zhixuan 五张业务表", [
        "SHOW TABLES;",
        "SELECT 'users' AS 表名, COUNT(*) AS 行数 FROM users UNION ALL SELECT 'categories', COUNT(*) FROM categories "
        "UNION ALL SELECT 'dishes', COUNT(*) FROM dishes UNION ALL SELECT 'orders', COUNT(*) FROM orders "
        "UNION ALL SELECT 'order_items', COUNT(*) FROM order_items;",
        "SELECT TABLE_NAME AS 子表, COLUMN_NAME AS 外键列, REFERENCED_TABLE_NAME AS 父表 "
        "FROM information_schema.KEY_COLUMN_USAGE WHERE TABLE_SCHEMA='shiqu_zhixuan' AND REFERENCED_TABLE_NAME IS NOT NULL "
        "ORDER BY TABLE_NAME, COLUMN_NAME;",
    ])
    build("02_菜品测试数据.png", "MySQL 8.0.28 · dishes 菜品测试数据（16 道 / 4 个分类）", [
        "SELECT c.name AS 分类, COUNT(*) AS 菜品数, MIN(d.price) AS 最低价, MAX(d.price) AS 最高价 "
        "FROM dishes d JOIN categories c ON d.category_id=c.id GROUP BY c.id ORDER BY c.id;",
        "SELECT id, name AS 菜品, price AS 价格, kcal AS 热量, stock AS 库存, sales AS 销量, is_recommend AS 推荐 "
        "FROM dishes ORDER BY id;",
    ])
    build("03_订单与明细.png", "MySQL 8.0.28 · orders / order_items 订单数据快照", [
        "SELECT o.id, o.order_no AS 订单号, u.nickname AS 用户, o.total_amount AS 金额, o.pickup_type AS 取餐, "
        "o.status AS 状态, o.created_at AS 下单时间 FROM orders o JOIN users u ON o.user_id=u.id ORDER BY o.id;",
        "SELECT dish_name AS 菜品, unit_price AS 单价, quantity AS 份数, subtotal AS 小计 FROM order_items "
        "WHERE order_id=(SELECT MAX(id) FROM orders);",
        "SELECT status AS 状态, COUNT(*) AS 笔数, SUM(total_amount) AS 金额合计 FROM orders GROUP BY status;",
    ])


if __name__ == "__main__":
    main()
