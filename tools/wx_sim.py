"""微信开发者工具模拟器控制工具（仅本机联调/截图用）

原理：开发者工具以 `--remote-debugging-port=9222` 启动后，模拟器里的小程序渲染层
（Webview: pages/xxx）、逻辑层（AppService）都会暴露 CDP 调试目标。
本模块用 CDP 完成：
  - 读取真实模拟器渲染层 DOM、按文字/选择器定位元素；
  - 派发真实触摸事件（touchStart/touchEnd）点击；
  - 截取模拟器页面（Page.captureScreenshot）；
  - 在逻辑层调用 wx API（如 wx.switchTab 切换原生 tabBar）。
"""
import base64
import json
import time

import requests
import websocket

CDP_HTTP = "http://127.0.0.1:9222"


def list_targets():
    return requests.get(CDP_HTTP + "/json/list", timeout=5).json()


def page_webview():
    """返回当前小程序页面渲染层 target 列表。"""
    return [t for t in list_targets() if t.get("type") == "webview" and "Webview: pages/" in t.get("title", "")]


def appservice_webview():
    return [t for t in list_targets() if t.get("type") == "webview" and "逻辑层" in t.get("title", "")]


class WS:
    def __init__(self, target):
        self.ws = websocket.create_connection(target["webSocketDebuggerUrl"], timeout=20, suppress_origin=True)
        self.seq = 0

    def call(self, method, params=None):
        self.seq += 1
        self.ws.send(json.dumps({"id": self.seq, "method": method, "params": params or {}}))
        while True:
            msg = json.loads(self.ws.recv())
            if msg.get("id") == self.seq:
                if "error" in msg:
                    raise RuntimeError(msg["error"])
                return msg.get("result", {})

    def eval(self, expr):
        r = self.call("Runtime.evaluate", {"expression": expr, "returnByValue": True, "awaitPromise": True})
        if "exceptionDetails" in r:
            raise RuntimeError(str(r["exceptionDetails"])[:300])
        return r.get("result", {}).get("value")

    def close(self):
        try:
            self.ws.close()
        except Exception:
            pass


def current_route():
    """逻辑层获取当前栈顶页面路由，如 pages/index/index。"""
    try:
        l = Logic()
        try:
            return l.eval("getCurrentPages().slice(-1)[0].route")
        finally:
            l.close()
    except Exception:
        return None


class Page:
    """当前小程序栈顶页面的操作句柄。"""

    def __init__(self, timeout=10, route=None):
        deadline = time.time() + timeout
        target = None
        while time.time() < deadline:
            pages = page_webview()
            if pages:
                if route is None:
                    route = current_route()
                if route:
                    cand = [t for t in pages if t.get("title", "") == "Webview: " + route]
                    if cand:
                        target = cand[0]
                if target is None and len(pages) == 1:
                    target = pages[0]
            if target is not None:
                break
            time.sleep(0.2)
        if target is None:
            raise RuntimeError("未找到小程序页面渲染层，请确认开发者工具已打开项目并编译成功")
        self.target = target
        self.title = target.get("title", "")
        self.route = route or self.title.replace("Webview: ", "")
        self.ws = WS(target)

    # ---------- 查询 ----------
    def text(self):
        return self.ws.eval("document.body.innerText")

    def wait_text(self, text, timeout=10):
        deadline = time.time() + timeout
        while time.time() < deadline:
            try:
                if text in (self.text() or ""):
                    return True
            except Exception:
                # 页面切换中，target 可能已失效
                pass
            time.sleep(0.25)
        raise TimeoutError(f"等待文本超时：{text}")

    def find(self, text=None, selector=None, index=0, exact=False):
        """返回匹配元素的中心坐标（视口 CSS 像素）。"""
        if selector:
            expr = (
                "(function(){const els=Array.from(document.querySelectorAll(%s));"
                "const el=els[%d]; if(!el) return null; const r=el.getBoundingClientRect();"
                "return {x:r.x+r.width/2, y:r.y+r.height/2, w:r.width, h:r.height, text:(el.innerText||'').trim().slice(0,30)};})()"
                % (json.dumps(selector), index)
            )
        else:
            expr = (
                "(function(){const t=%s; const exact=%s; const all=Array.from(document.querySelectorAll('body *'));"
                "const hits=all.filter(el=>{const tag=el.tagName; if(tag==='SCRIPT'||tag==='STYLE'||tag==='HEAD') return false;"
                "const r=el.getBoundingClientRect(); if(r.width<=0||r.height<=0) return false;"
                "const s=(el.innerText||'').trim(); if(!s) return false;"
                "return exact ? s===t : s.indexOf(t)>=0;});"
                "hits.sort((a,b)=>{const ra=a.getBoundingClientRect(), rb=b.getBoundingClientRect();"
                "return (ra.width*ra.height)-(rb.width*rb.height);});"
                "const el=hits[%d]; if(!el) return null; const r=el.getBoundingClientRect();"
                "return {x:r.x+r.width/2, y:r.y+r.height/2, w:r.width, h:r.height, text:(el.innerText||'').trim().slice(0,40)};})()"
                % (json.dumps(text), "true" if exact else "false", index)
            )
        return self.ws.eval(expr)

    def count(self, selector):
        return self.ws.eval("document.querySelectorAll(%s).length" % json.dumps(selector))

    # ---------- 操作 ----------
    def tap_xy(self, x, y):
        """派发真实鼠标点击（模拟器把鼠标事件转换为小程序 tap）。"""
        self.ws.call("Input.dispatchMouseEvent", {"type": "mousePressed", "x": float(x), "y": float(y), "button": "left", "clickCount": 1})
        time.sleep(0.05)
        self.ws.call("Input.dispatchMouseEvent", {"type": "mouseReleased", "x": float(x), "y": float(y), "button": "left", "clickCount": 1})
        time.sleep(0.4)

    def tap(self, text=None, selector=None, index=0, exact=False):
        hit = self.find(text=text, selector=selector, index=index, exact=exact)
        if not hit:
            raise LookupError(f"未找到元素：text={text!r} selector={selector!r} index={index}")
        self.tap_xy(hit["x"], hit["y"])
        return hit

    def type_text(self, text, selector="input"):
        """向当前焦点输入框输入文本（先点击聚焦）。"""
        hit = self.find(selector=selector)
        if hit:
            self.tap_xy(hit["x"], hit["y"])
        self.ws.call("Input.insertText", {"text": text})
        time.sleep(0.2)

    def screenshot(self, path):
        data = self.ws.call("Page.captureScreenshot", {"format": "png"})["data"]
        with open(path, "wb") as f:
            f.write(base64.b64decode(data))
        return path

    def close(self):
        self.ws.close()


def wait_page(route, timeout=12, require_text=None):
    """等待栈顶页面切换到 route，并返回其操作句柄。"""
    deadline = time.time() + timeout
    last_err = None
    while time.time() < deadline:
        cur = current_route()
        pages = page_webview()
        if cur == route and any(t.get("title", "") == "Webview: " + route for t in pages):
            try:
                pg = Page(timeout=2, route=route)
                if require_text is None or require_text in (pg.text() or ""):
                    return pg
                pg.close()
            except Exception as exc:  # 页面仍在加载
                last_err = exc
        time.sleep(0.25)
    raise TimeoutError(f"等待页面超时：{route}（当前 {current_route()}，{last_err}）")


class Logic:
    """小程序逻辑层：调用 wx API（用于切换原生 tabBar / 返回上一页）。"""

    def __init__(self):
        target = appservice_webview()[0]
        self.ws = WS(target)

    def eval(self, expr):
        return self.ws.eval(expr)

    def switch_tab(self, url):
        self.ws.eval("wx.switchTab({url: %s})" % json.dumps(url))
        time.sleep(1.2)

    def navigate_back(self):
        self.ws.eval("wx.navigateBack({delta: 1})")
        time.sleep(1.0)

    def navigate_to(self, url):
        self.ws.eval("wx.navigateTo({url: %s})" % json.dumps(url))
        time.sleep(1.2)

    def close(self):
        self.ws.close()
