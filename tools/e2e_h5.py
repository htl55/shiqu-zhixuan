"""H5 联调端端到端脚本（Playwright + 本机 Chrome）

用途：
  1. 以 390×844 手机视口打开 http://127.0.0.1:5000/h5/ ；
  2. 真实走一遍「浏览 → 详情 → 加购 → 登录 → 下单 → 订单列表 → 订单详情 → 我的」链路；
  3. 把每一步的真实页面截图保存到 screenshots/h5/（--shots 1 时）。

运行前需先启动后端： cd backend && python run.py
用法： python tools/e2e_h5.py [--shots 1]
"""
import argparse
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:5000"
ROOT = Path(__file__).resolve().parent.parent


def log(msg):
    print(msg, flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--shots", type=int, default=0, help="1=保存截图到 screenshots/h5/")
    parser.add_argument("--username", default="xiaolan")
    parser.add_argument("--password", default="demo1234")
    args = parser.parse_args()

    out_dir = ROOT / "screenshots" / "h5"
    if args.shots:
        out_dir.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        ctx = browser.new_context(
            viewport={"width": 390, "height": 844},
            device_scale_factor=2,
            is_mobile=True,
            has_touch=True,
            locale="zh-CN",
        )
        page = ctx.new_page()
        page.on("console", lambda m: log(f"[console:{m.type}] {m.text}") if m.type == "error" else None)
        page.on("pageerror", lambda e: log(f"[pageerror] {e}"))

        def shot(name):
            if args.shots:
                path = out_dir / name
                page.screenshot(path=str(path))
                log(f"  screenshot -> {path.name}")

        # 1. 首页
        page.goto(BASE + "/h5/", wait_until="networkidle")
        page.wait_for_selector(".dish-card")
        title = page.inner_text(".hero-title")
        cards = page.locator(".dish-card").count()
        log(f"[1] 首页 OK：{title} / 首屏菜品 {cards} 张 / 分类 {page.locator('#cat-chips .chip').count()} 个")
        # 等推荐区渲染
        page.wait_for_selector(".rec-card")
        log(f"    今日推荐 {page.locator('.rec-card').count()} 张")
        shot("01_首页点单.png")

        # 2. 分类切换 + 菜名
        page.click("#cat-chips .chip[data-id='2']")
        page.wait_for_timeout(500)
        first_name = page.locator(".dish-card .dish-name").first.inner_text()
        log(f"[2] 切换分类「轻食沙拉」→ 首张卡片：{first_name}")
        shot("02_分类筛选.png")
        page.click("#cat-chips .chip[data-id='']")
        page.wait_for_timeout(400)

        # 3. 详情页 + 加购 2 份
        page.click(".dish-card[data-id='1']")
        page.wait_for_selector(".detail-name")
        log(f"[3] 详情页 OK：{page.inner_text('.detail-name')} / {page.inner_text('.detail-price-row .price')}")
        shot("03_菜品详情.png")
        page.click("#plus")
        page.wait_for_timeout(150)
        assert page.inner_text("#qty-num") == "2"
        page.click("#add-cart")
        page.wait_for_timeout(300)
        log(f"    已加购 2 份，购物车角标 = {page.inner_text('#cart-badge')}")

        # 4. 再点一杯饮品
        page.goto(BASE + "/h5/#/dish/13", wait_until="networkidle")
        page.wait_for_selector(".detail-name")
        page.click("#buy-now")  # 加购 1 份并跳转购物车
        page.wait_for_selector(".cart-item")
        items = page.locator(".cart-item").count()
        total = page.inner_text("#cart-total")
        log(f"[4] 购物车 OK：{items} 种，合计 {total}")
        page.fill("#remark-input", "少冰，谢谢")
        shot("04_购物车.png")

        # 5. 未登录提交 → 跳登录页
        page.click("#submit-order")
        page.wait_for_selector("#login-submit")
        log(f"[5] 未登录提交被拦截，跳到登录页：{page.inner_text('.login-title')}")
        shot("05_登录.png")
        page.click("#demo-fill")
        page.wait_for_selector(".cart-item", timeout=8000)  # 登录成功后回到购物车
        log("[6] 登录成功并回到购物车，再次提交订单…")
        page.click("#submit-order")
        page.wait_for_selector(".order-banner", timeout=8000)
        log(f"[6] 下单成功，订单详情：{page.inner_text('.ob-title')} / {page.inner_text('.order-banner')}")
        shot("06_下单成功_订单详情.png")

        # 6. 订单列表
        page.goto(BASE + "/h5/#/orders", wait_until="networkidle")
        page.wait_for_selector(".order-card")
        n_orders = page.locator(".order-card").count()
        first_status = page.locator(".order-card .status").first.inner_text()
        log(f"[7] 订单列表 OK：{n_orders} 笔，首笔状态 {first_status}")
        shot("07_订单列表.png")

        # 7. 我的
        page.goto(BASE + "/h5/#/mine", wait_until="networkidle")
        page.wait_for_selector(".stat-row")
        log(f"[8] 我的 OK：{page.inner_text('.profile-name')} / 待取餐 {page.locator('.stat b').first.inner_text()}")
        shot("08_我的.png")

        # 8. 确认取餐：把最新一笔待取餐订单完成
        page.goto(BASE + "/h5/#/orders", wait_until="networkidle")
        page.wait_for_selector(".order-card")
        finish_btn = page.locator(".order-card button:has-text('确认取餐')").first
        if finish_btn.count():
            finish_btn.click()
            page.wait_for_timeout(900)
            log("[9] 点击「确认取餐」完成一笔订单")
        shot("09_订单已完成.png")

        browser.close()
    log("E2E OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
