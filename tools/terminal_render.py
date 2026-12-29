"""把真实命令行输出渲染成终端风格截图（ASCII 用 Consolas，中文用微软雅黑，等宽对齐）。"""
import unicodedata

from PIL import Image, ImageDraw, ImageFont

MONO = r"C:\Windows\Fonts\consola.ttf"
MONO_B = r"C:\Windows\Fonts\consolab.ttf"
CJK = r"C:\Windows\Fonts\msyh.ttc"

COLORS = {
    "title": (224, 230, 238),
    "cmd": (126, 231, 135),   # 绿色：命令行
    "out": (121, 192, 255),   # 蓝色：输出
    "dim": (139, 148, 158),
}


def _wide(ch: str) -> bool:
    return unicodedata.east_asian_width(ch) in ("W", "F")


def render_terminal(lines, out_path, title, scale=2, font_size=15, line_gap=8):
    """lines: [(kind, text)]，kind ∈ cmd/out/dim"""
    fs = font_size * scale
    mono = ImageFont.truetype(MONO, fs)
    mono_b = ImageFont.truetype(MONO_B, fs)
    cjk = ImageFont.truetype(CJK, int(fs * 0.92))
    adv = mono.getlength("M")
    line_h = fs + line_gap * scale

    def width_of(text):
        return sum(adv * 2 if _wide(ch) else adv for ch in text)

    max_w = max(width_of(t) for _, t in lines)
    pad_x = 22 * scale
    top = 52 * scale
    width = int(max(max_w + pad_x * 2, 760 * scale))
    height = int(top + pad_x + len(lines) * line_h + 14 * scale)

    img = Image.new("RGB", (width, height), (13, 17, 23))
    d = ImageDraw.Draw(img)
    # 标题栏
    d.rectangle((0, 0, width, 38 * scale), fill=(22, 27, 34))
    for i, color in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
        cx = (16 + i * 22) * scale
        rr = 6 * scale
        d.ellipse((cx, 13 * scale, cx + 2 * rr, 13 * scale + 2 * rr), fill=color)
    d.text((90 * scale, 9 * scale), title, font=mono_b if all(ord(c) < 128 for c in title) else cjk, fill=COLORS["title"])

    y = top
    for kind, text in lines:
        color = COLORS.get(kind, COLORS["out"])
        font_mono = mono_b if kind == "cmd" else mono
        x = pad_x
        # 逐字符绘制：ASCII 用等宽字体，中日韩字符用雅黑并在 2 个字符格内居中
        for ch in text:
            if _wide(ch):
                cw = font_mono.getlength("M")
                gw = cjk.getlength(ch)
                d.text((x + (2 * cw - gw) / 2, y - fs * 0.12), ch, font=cjk, fill=color)
                x += 2 * cw
            else:
                d.text((x, y), ch, font=font_mono, fill=color)
                x += font_mono.getlength(ch)
        y += line_h

    img.save(out_path)
    return img.size
