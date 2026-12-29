"""绘制数据库 E-R 图（shiqu_zhixuan）：5 张实体表 + 4 条一对多关系 + 主外键标注。

用法： python tools/make_er_diagram.py
输出： docs/er_diagram.png
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "er_diagram.png"

S = 2  # 超采样倍数
W, H = 1500, 930

F_TITLE = ImageFont.truetype(r"C:\Windows\Fonts\msyhbd.ttc", 22 * S)
F_ENTITY = ImageFont.truetype(r"C:\Windows\Fonts\msyhbd.ttc", 16 * S)
F_TABLE = ImageFont.truetype(r"C:\Windows\Fonts\consola.ttf", 13 * S)
F_FIELD = ImageFont.truetype(r"C:\Windows\Fonts\consola.ttf", 13 * S)
F_BADGE = ImageFont.truetype(r"C:\Windows\Fonts\consolab.ttf", 10 * S)
F_LABEL = ImageFont.truetype(r"C:\Windows\Fonts\msyh.ttc", 13 * S)
F_NOTE = ImageFont.truetype(r"C:\Windows\Fonts\msyh.ttc", 12 * S)

CARD_BG = (255, 255, 255)
CARD_BORDER = (196, 214, 203)
HEADER_BG = (232, 247, 238)
HEADER_LINE = (190, 224, 204)
TEXT = (23, 33, 27)
MUTED = (110, 125, 116)
ACCENT = (22, 128, 61)
PK_BG = (219, 234, 254)
PK_FG = (29, 78, 216)
FK_BG = (254, 243, 199)
FK_FG = (180, 83, 9)
LINE = (70, 110, 88)

# 实体： (中文名, 表名, x, y, w, 字段[(badge, name, type)])
ENTITIES = [
    ("用户", "users", 40, 76, 360, [
        ("PK", "id", "INT UNSIGNED"),
        ("", "username", "VARCHAR(30) UNIQUE"),
        ("", "password_hash", "VARCHAR(255)"),
        ("", "nickname", "VARCHAR(30)"),
        ("", "phone", "VARCHAR(20)"),
        ("", "created_at", "DATETIME"),
    ]),
    ("订单", "orders", 560, 76, 430, [
        ("PK", "id", "BIGINT UNSIGNED"),
        ("", "order_no", "VARCHAR(24) UNIQUE"),
        ("FK", "user_id", "INT UNSIGNED → users.id"),
        ("", "total_amount", "DECIMAL(10,2)"),
        ("", "total_count", "INT UNSIGNED"),
        ("", "pickup_type", "VARCHAR(10)"),
        ("", "remark", "VARCHAR(200)"),
        ("", "status", "VARCHAR(10)"),
        ("", "created_at", "DATETIME"),
        ("", "finished_at", "DATETIME NULL"),
        ("", "cancelled_at", "DATETIME NULL"),
    ]),
    ("订单明细", "order_items", 1140, 76, 330, [
        ("PK", "id", "BIGINT UNSIGNED"),
        ("FK", "order_id", "BIGINT → orders.id"),
        ("FK", "dish_id", "INT → dishes.id"),
        ("", "dish_name", "VARCHAR(60)"),
        ("", "unit_price", "DECIMAL(8,2)"),
        ("", "quantity", "INT UNSIGNED"),
        ("", "subtotal", "DECIMAL(10,2)"),
    ]),
    ("菜品分类", "categories", 40, 600, 360, [
        ("PK", "id", "INT UNSIGNED"),
        ("", "name", "VARCHAR(30) UNIQUE"),
        ("", "icon", "VARCHAR(8)"),
        ("", "sort_order", "INT"),
        ("", "created_at", "DATETIME"),
    ]),
    ("菜品", "dishes", 560, 470, 430, [
        ("PK", "id", "INT UNSIGNED"),
        ("FK", "category_id", "INT UNSIGNED → categories.id"),
        ("", "name", "VARCHAR(60)"),
        ("", "description", "VARCHAR(200)"),
        ("", "price", "DECIMAL(8,2)"),
        ("", "kcal", "INT UNSIGNED"),
        ("", "tags", "VARCHAR(60)"),
        ("", "emoji", "VARCHAR(8)"),
        ("", "stock", "INT"),
        ("", "sales", "INT UNSIGNED"),
        ("", "is_recommend", "TINYINT(1)"),
        ("", "status", "TINYINT(1) DEFAULT 1"),
    ]),
]


def sc(v):
    return int(round(v * S))


def text_size(d, text, font):
    box = d.textbbox((0, 0), text, font=font)
    return box[2] - box[0], box[3] - box[1]


def box_size(t, l, w):
    rows = len(l)
    return 30 + (30 + rows * 25 + 10)


def draw_entity(d, title, table, x, y, w, fields):
    row_h = 25
    header_h = 44
    h = header_h + len(fields) * row_h + 14

    # 阴影 + 卡片
    d.rounded_rectangle((sc(x + 3), sc(y + 4), sc(x + w + 3), sc(y + h + 4)), radius=sc(12), fill=(226, 234, 229))
    d.rounded_rectangle((sc(x), sc(y), sc(x + w), sc(y + h)), radius=sc(12), fill=CARD_BG, outline=CARD_BORDER, width=sc(1.4))
    # 标题栏
    d.rounded_rectangle((sc(x), sc(y), sc(x + w), sc(y + header_h)), radius=sc(12), fill=HEADER_BG)
    d.rectangle((sc(x), sc(y + header_h - 12), sc(x + w), sc(y + header_h)), fill=HEADER_BG)
    d.line((sc(x), sc(y + header_h), sc(x + w), sc(y + header_h)), fill=HEADER_LINE, width=sc(1.2))
    d.text((sc(x + 16), sc(y + 9)), title, font=F_ENTITY, fill=ACCENT)
    tw, _ = text_size(d, title, F_ENTITY)
    d.text((sc(x + 16) + tw + sc(10), sc(y + 12)), "· " + table, font=F_TABLE, fill=MUTED)

    # 字段行
    for i, (badge, name, typ) in enumerate(fields):
        ry = y + header_h + 8 + i * row_h
        cx = x + 14
        if badge:
            bw = 30 if badge == "PK" else 28
            bg, fg = (PK_BG, PK_FG) if badge == "PK" else (FK_BG, FK_FG)
            d.rounded_rectangle((sc(cx), sc(ry + 3), sc(cx + bw), sc(ry + 19)), radius=sc(4), fill=bg)
            tw, th = text_size(d, badge, F_BADGE)
            d.text((sc(cx) + (sc(bw) - tw) // 2, sc(ry + 5)), badge, font=F_BADGE, fill=fg)
        d.text((sc(cx + 40), sc(ry)), name, font=F_FIELD, fill=TEXT)
        d.text((sc(cx + 185), sc(ry)), typ, font=F_FIELD, fill=MUTED)
    return h


def arrow_head(d, x, y, direction, color=LINE):
    """在 (x,y) 处绘制指向 direction 的小实心三角。"""
    s = 8
    if direction == "right":
        pts = [(x, y), (x - s, y - s * 0.7), (x - s, y + s * 0.7)]
    elif direction == "left":
        pts = [(x, y), (x + s, y - s * 0.7), (x + s, y + s * 0.7)]
    elif direction == "up":
        pts = [(x, y), (x - s * 0.7, y + s), (x + s * 0.7, y + s)]
    else:
        pts = [(x, y), (x - s * 0.7, y - s), (x + s * 0.7, y - s)]
    d.polygon([(sc(px), sc(py)) for px, py in pts], fill=color)


def label(d, x, y, text, sub=None):
    d.text((sc(x), sc(y)), text, font=F_LABEL, fill=ACCENT)
    if sub:
        d.text((sc(x), sc(y + 20)), sub, font=F_NOTE, fill=MUTED)


def main():
    img = Image.new("RGB", (sc(W), sc(H)), (247, 250, 248))
    d = ImageDraw.Draw(img)

    d.text((sc(40), sc(18)), "食趣智选 · 数据库 E-R 图", font=F_TITLE, fill=TEXT)
    tw, _ = text_size(d, "食趣智选 · 数据库 E-R 图", F_TITLE)
    d.text((sc(40) + tw + sc(16), sc(26)), "MySQL 8.0 · shiqu_zhixuan · 5 张表 · utf8mb4 / InnoDB", font=F_NOTE, fill=MUTED)

    geo = {}
    for title, table, x, y, w, fields in ENTITIES:
        h = draw_entity(d, title, table, x, y, w, fields)
        geo[table] = (x, y, w, h)

    # 关系 1：users 1 ─ N orders
    ux, uy, uw, uh = geo["users"]
    ox, oy, ow, oh = geo["orders"]
    y1 = uy + 130
    d.line((sc(ux + uw), sc(y1), sc(ox), sc(y1)), fill=LINE, width=sc(2))
    arrow_head(d, ox, y1, "right")
    d.ellipse((sc(ux + uw - 5), sc(y1 - 5), sc(ux + uw + 5), sc(y1 + 5)), fill=ACCENT)
    label(d, (ux + uw + ox) // 2 - 42, y1 - 48, "1  ──  N", "下单")

    # 关系 2：orders 1 ─ N order_items
    ix, iy, iw, ih = geo["order_items"]
    y2 = oy + 130
    d.line((sc(ox + ow), sc(y2), sc(ix), sc(y2)), fill=LINE, width=sc(2))
    arrow_head(d, ix, y2, "right")
    d.ellipse((sc(ox + ow - 5), sc(y2 - 5), sc(ox + ow + 5), sc(y2 + 5)), fill=ACCENT)
    label(d, (ox + ow + ix) // 2 - 48, y2 - 48, "1  ──  N", "包含")

    # 关系 3：categories 1 ─ N dishes
    cx, cy, cw, ch = geo["categories"]
    dx, dy, dw, dh = geo["dishes"]
    y3 = cy + 110
    d.line((sc(cx + cw), sc(y3), sc(dx), sc(y3)), fill=LINE, width=sc(2))
    arrow_head(d, dx, y3, "right")
    d.ellipse((sc(cx + cw - 5), sc(y3 - 5), sc(cx + cw + 5), sc(y3 + 5)), fill=ACCENT)
    label(d, (cx + cw + dx) // 2 - 42, y3 - 48, "1  ──  N", "属于")

    # 关系 4：dishes 1 ─ N order_items（折线：菜品右侧 → 向上 → 明细底部）
    start_x, start_y = dx + dw, dy + 190
    mid_x = ix + iw // 2
    end_y = iy + ih
    d.line((sc(start_x), sc(start_y), sc(mid_x), sc(start_y)), fill=LINE, width=sc(2))
    d.line((sc(mid_x), sc(start_y), sc(mid_x), sc(end_y)), fill=LINE, width=sc(2))
    arrow_head(d, mid_x, end_y, "up")
    d.ellipse((sc(start_x - 5), sc(start_y - 5), sc(start_x + 5), sc(start_y + 5)), fill=ACCENT)
    d.ellipse((sc(mid_x - 5), sc(start_y - 5), sc(mid_x + 5), sc(start_y + 5)), fill=ACCENT)
    label(d, mid_x + 14, (start_y + end_y) // 2 - 6, "1  ──  N", "点单引用")

    # 图例
    ly = H - 54
    d.text((sc(40), sc(ly)), "图例：", font=F_NOTE, fill=MUTED)
    lx = 92
    d.rounded_rectangle((sc(lx), sc(ly + 1), sc(lx + 30), sc(ly + 17)), radius=sc(4), fill=PK_BG)
    tw, _ = text_size(d, "PK", F_BADGE)
    d.text((sc(lx) + (sc(30) - tw) // 2, sc(ly + 3)), "PK", font=F_BADGE, fill=PK_FG)
    d.text((sc(lx + 38), sc(ly)), "主键", font=F_NOTE, fill=MUTED)
    lx2 = lx + 100
    d.rounded_rectangle((sc(lx2), sc(ly + 1), sc(lx2 + 28), sc(ly + 17)), radius=sc(4), fill=FK_BG)
    tw, _ = text_size(d, "FK", F_BADGE)
    d.text((sc(lx2) + (sc(28) - tw) // 2, sc(ly + 3)), "FK", font=F_BADGE, fill=FK_FG)
    d.text((sc(lx2 + 36), sc(ly)), "外键", font=F_NOTE, fill=MUTED)
    d.text((sc(lx2 + 100), sc(ly)), "1 ── N", font=F_NOTE, fill=ACCENT)
    d.text((sc(lx2 + 172), sc(ly)), "一对多关系（箭头指向“多”的一端）", font=F_NOTE, fill=MUTED)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    img.save(OUT)
    print("saved", OUT, img.size)


if __name__ == "__main__":
    main()
