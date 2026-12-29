"""运行 newman（Postman 官方 CLI）执行接口自测，并把真实输出渲染为终端截图。

用法： python tools/make_postman_shot.py [--no-run]
输出： screenshots/postman/01..04_*.png 与 newman_output.txt
"""
import argparse
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from terminal_render import render_terminal  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "screenshots" / "postman"
OUT.mkdir(parents=True, exist_ok=True)
COLLECTION = ROOT / "postman" / "食趣智选-A3-接口自测.postman_collection.json"
ENV = ROOT / "postman" / "食趣智选-本地环境.postman_environment.json"
RAW_LOG = OUT / "newman_output.txt"

# 分段标题：按 newman 输出中的分组标记切分
SECTIONS = [
    ("01_接口自测_健康检查与认证.png", "□ 02", "□ 03", "newman 自测（1/4：健康检查 / 认证鉴权）"),
    ("02_接口自测_菜单接口.png", "□ 03", "□ 04", "newman 自测（2/4：菜单接口）"),
    ("03_接口自测_订单链路.png", "□ 04", "□ 05", "newman 自测（3/4：订单链路）"),
    ("04_接口自测_异常与汇总.png", "□ 05", None, "newman 自测（4/4：分页、统一异常与执行汇总）"),
]
CMD = "PS shiqu-zhixuan> npx newman run \"postman/食趣智选-A3-接口自测.postman_collection.json\" -e \"postman/食趣智选-本地环境.postman_environment.json\" --reporters cli"


def run_newman():
    cmd = [
        "npx", "--yes", "newman@6", "run", str(COLLECTION), "-e", str(ENV),
        "--color", "off", "--reporters", "cli",
    ]
    env = os.environ.copy()
    env.setdefault("npm_config_cache", str(Path.home() / ".npm-cache"))
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="ignore", env=env, timeout=300, shell=True)
    text = proc.stdout + proc.stderr
    RAW_LOG.write_text(text, encoding="utf-8")
    return text, proc.returncode


def find(lines, key, start=0):
    for i in range(start, len(lines)):
        if key in lines[i]:
            return i
    return None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-run", action="store_true", help="不重新运行 newman，直接读取已有 newman_output.txt")
    args = parser.parse_args()

    if args.no_run and RAW_LOG.exists():
        text = RAW_LOG.read_text(encoding="utf-8")
    else:
        text, code = run_newman()
        print("newman exit code:", code)
    lines = [ln.rstrip() for ln in text.splitlines()]
    while lines and not lines[-1].strip():
        lines.pop()

    first = find(lines, "□ 01")
    for name, start_key, end_key, title in SECTIONS:
        s = find(lines, start_key)
        e = find(lines, end_key) if end_key else len(lines)
        chunk = lines[s:e] if s is not None else lines[first:first + 10]
        body = [("out", ln) for ln in chunk]
        if name.startswith("04"):
            body = [("out", ln) for ln in chunk]
        lines_rendered = [("cmd", CMD), ("out", "")] + body
        size = render_terminal(lines_rendered, str(OUT / name), title, scale=2, font_size=12, line_gap=4)
        print("saved", name, size, "lines", len(body))

    summary = [ln.strip() for ln in lines if "requests" in ln or "assertions" in ln]
    print("summary:", summary[-2:])


if __name__ == "__main__":
    main()
