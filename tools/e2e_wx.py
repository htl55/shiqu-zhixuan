"""微信开发者工具模拟器端到端联调与真实截图

前置条件：
  1. 后端已启动：cd backend && python run.py
  2. 微信开发者工具已打开本项目（miniprogram 目录）且编译成功，
     启动命令示例： 微信开发者工具.exe --remote-debugging-port=9222
  3. 数据库为初始演示数据（sql/init.sql）
  4. mini-program 本地缓存为未登录、空购物车状态

运行： python tools/e2e_wx.py
输出： screenshots/wx/*.png （模拟器渲染层截图） + 终端每一步的真实结果
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wx_sim as wx  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "screenshots" / "wx"
OUT.mkdir(parents=True, exist_ok=True)


def shot(page, name):
    path = OUT / name
    page.screenshot(str(path))
    print(f"    screenshot -> screenshots/wx/{name}", flush=True)


def main():
    logic = wx.Logic()
    print("[0] 清空本地缓存（登录态/购物车）并重新进入首页", flush=True)
    logic.eval("wx.clearStorageSync()")
    logic.eval("wx.reLaunch({url:'/pages/index/index'})")
    time.sleep(3)

    page = wx.wait_page("pages/index/index", timeout=15, require_text="照烧鸡胸能量碗")
    page.wait_text("今日推荐")
    cards = page.count(".dish-card")
    chips = page.count(".chip")
    recs = page.count(".rec-card")
    print(f"[1] 首页加载成功：推荐 {recs} 个 / 分类 {chips} 个 / 首屏菜品 {cards} 张", flush=True)
    shot(page, "01_点单首页.png")

    # 分类筛选
    page.tap(text="轻食沙拉")
    page.wait_text("凯撒鸡胸沙拉")
    print("[2] 切换分类「轻食沙拉」成功，列表已刷新为沙拉类", flush=True)
    shot(page, "02_分类筛选.png")
    page.tap(text="全部", exact=True)
    page.wait_text("今日推荐")

    # 打开详情
    page.tap(text="照烧鸡胸能量碗")
    page = wx.wait_page("pages/detail/detail", require_text="菜品介绍")
    page.wait_text("420 kcal")
    print("[3] 进入菜品详情页：照烧鸡胸能量碗 / 420 kcal", flush=True)
    shot(page, "03_菜品详情.png")

    # 数量 +1 → 2 份，加入购物车
    page.tap(selector=".qty-btn", index=1)
    page.wait_text("52.00")
    page.tap(text="加入购物车")
    time.sleep(0.4)
    print("[4] 数量调为 2 份（合计 ¥52.00），点击「加入购物车」", flush=True)
    shot(page, "04_加入购物车.png")
    page.close()

    # 返回首页
    logic.navigate_back()
    page = wx.wait_page("pages/index/index", require_text="今日推荐")
    # 再点一杯饮品 → 详情 → 立即下单
    page.tap(text="鲜榨橙汁")
    page = wx.wait_page("pages/detail/detail", require_text="当日鲜榨")
    page.tap(text="立即下单")
    page = wx.wait_page("pages/cart/cart", require_text="提交订单")
    page.wait_text("照烧鸡胸能量碗")
    page.tap(text="提交订单")
    page = wx.wait_page("pages/login/login", require_text="欢迎回来")
    print("[5] 购物车 2 种菜品，提交订单时因未登录被拦截并跳转到登录页", flush=True)
    shot(page, "05_登录页.png")

    # 一键填入演示账号并登录
    page.tap(text="一键填入")
    time.sleep(2.5)
    # 登录成功返回上一页（购物车）
    try:
        page = wx.wait_page("pages/cart/cart", timeout=8, require_text="提交订单")
    except TimeoutError:
        # 若权限弹窗等导致返回失败，则显式回到购物车
        logic.switch_tab("/pages/cart/cart")
        page = wx.wait_page("pages/cart/cart", require_text="提交订单")
    page.close()

    # 在购物车填写备注
    page = wx.wait_page("pages/cart/cart", require_text="提交订单")
    page.type_text("少冰，谢谢")
    time.sleep(0.3)
    print("[6] 演示账号 xiaolan 登录成功并返回购物车，备注：少冰，谢谢", flush=True)
    shot(page, "06_购物车.png")

    # 提交订单
    page.tap(text="提交订单")
    page = wx.wait_page("pages/order-detail/order-detail", require_text="等待取餐")
    time.sleep(0.6)
    order_no = page.ws.eval("(document.querySelector('.kv-val')||{}).innerText || ''")
    total = page.ws.eval("(document.querySelector('.order-total')||{}).innerText || ''")
    print(f"[7] 下单成功：订单号 {order_no} / 合计 {total} / 状态 待取餐", flush=True)
    shot(page, "07_下单成功_订单详情.png")

    # 确认取餐
    page.tap(text="确认取餐")
    page.wait_text("已完成", timeout=8)
    print("[8] 点击「确认取餐」后订单状态变为 已完成", flush=True)
    shot(page, "08_确认取餐_已完成.png")
    page.close()

    # 订单列表
    logic.switch_tab("/pages/orders/orders")
    page = wx.wait_page("pages/orders/orders", require_text="待取餐")
    time.sleep(0.6)
    n = page.count(".order-card")
    print(f"[9] 订单列表显示 {n} 笔订单（含刚完成的 1 笔）", flush=True)
    shot(page, "09_订单列表.png")
    page.close()

    # 我的
    logic.switch_tab("/pages/mine/mine")
    page = wx.wait_page("pages/mine/mine", require_text="小蓝")
    time.sleep(0.5)
    print("[10] 「我的」页面显示昵称 小蓝、订单统计与登录态", flush=True)
    shot(page, "10_我的.png")
    page.close()

    # 回到首页，保持现场
    logic.switch_tab("/pages/index/index")
    logic.close()
    print("WX E2E OK", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
