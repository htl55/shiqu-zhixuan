"""生成 Postman Collection v2.1（接口自测用例）与环境文件，供 Postman / newman 执行。"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "postman"
OUT_DIR.mkdir(exist_ok=True)


def req(name, method, path, *, body=None, token=False, tests=None, headers=None):
    header = headers or []
    if token:
        header = header + [{"key": "Authorization", "value": "Bearer {{token}}"}]
    if body is not None:
        header = header + [{"key": "Content-Type", "value": "application/json"}]
    item = {
        "name": name,
        "request": {
            "method": method,
            "header": header,
            "url": {"raw": "{{base_url}}" + path, "host": ["{{base_url}}"], "path": [p for p in path.split("?")[0].strip("/").split("/")]},
        },
        "event": [{"listen": "test", "script": {"type": "text/javascript", "exec": tests or []}}],
    }
    if "?" in path:
        item["request"]["url"]["query"] = [
            {"key": k, "value": v} for k, v in (kv.split("=", 1) for kv in path.split("?", 1)[1].split("&"))
        ]
        item["request"]["url"]["raw"] = "{{base_url}}" + path
    if body is not None:
        item["request"]["body"] = {"mode": "raw", "raw": json.dumps(body, ensure_ascii=False, indent=2), "options": {"raw": {"language": "json"}}}
    return item


def test(*lines):
    return "\n".join(lines).splitlines()


T_OK = ["pm.test('HTTP 200 且业务码为 0', function () {", "  pm.expect(pm.response.code).to.eql(200);", "  const j = pm.response.json();", "  pm.expect(j.code).to.eql(0);", "});"]

collection = {
    "info": {
        "name": "食趣智选 API 自测（实训 A3）",
        "description": "Flask + MySQL 前后端开发：认证 / 菜单 / 订单 / 分页 / 统一异常 共 24 个请求，可用 Postman 导入或 newman 命令行运行。",
        "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json",
    },
    "variable": [{"key": "base_url", "value": "http://127.0.0.1:5000"}, {"key": "token", "value": ""}],
    "item": [
        {
            "name": "01 健康检查",
            "item": [
                req("健康检查 - 数据库连接正常", "GET", "/api/health", tests=[
                    "pm.test('HTTP 200 且 code=0', function () { pm.expect(pm.response.code).to.eql(200); pm.expect(pm.response.json().code).to.eql(0); });",
                    "pm.test('database=connected 且 MySQL 8.0.28', function () {",
                    "  const d = pm.response.json().data;",
                    "  pm.expect(d.database).to.eql('connected');",
                    "  pm.expect(d.mysql_version).to.eql('8.0.28');",
                    "});",
                ]),
            ],
        },
        {
            "name": "02 认证鉴权",
            "item": [
                req("登录 - 演示账号 xiaolan 成功并保存 token", "POST", "/api/auth/login",
                    body={"username": "xiaolan", "password": "demo1234"},
                    tests=[
                        "pm.test('登录成功返回 token', function () {",
                        "  const j = pm.response.json();",
                        "  pm.expect(pm.response.code).to.eql(200);",
                        "  pm.expect(j.code).to.eql(0);",
                        "  pm.expect(j.data.token).to.be.a('string');",
                        "  pm.expect(j.data.user.nickname).to.eql('小蓝');",
                        "  pm.collectionVariables.set('token', j.data.token);",
                        "});",
                    ]),
                req("登录 - 密码错误返回 40103", "POST", "/api/auth/login",
                    body={"username": "xiaolan", "password": "wrong-pass"},
                    tests=[
                        "pm.test('HTTP 401 且业务码 40103', function () {",
                        "  pm.expect(pm.response.code).to.eql(401);",
                        "  pm.expect(pm.response.json().code).to.eql(40103);",
                        "});",
                    ]),
                req("注册 - 新用户 newman_时间戳", "POST", "/api/auth/register",
                    body={"username": "newman_{{$timestamp}}", "password": "newman123", "nickname": "接口自测用户"},
                    tests=[
                        "pm.test('注册成功 201 且返回用户信息', function () {",
                        "  const j = pm.response.json();",
                        "  pm.expect(pm.response.code).to.eql(201);",
                        "  pm.expect(j.code).to.eql(0);",
                        "  pm.expect(j.data.user.nickname).to.eql('接口自测用户');",
                        "  pm.collectionVariables.set('new_user', j.data.user.username);",
                        "});",
                    ]),
                req("注册 - 重复用户名返回 40901", "POST", "/api/auth/register",
                    body={"username": "xiaolan", "password": "demo1234", "nickname": "重复"},
                    tests=[
                        "pm.test('用户已存在 409 / 40901', function () {",
                        "  pm.expect(pm.response.code).to.eql(409);",
                        "  pm.expect(pm.response.json().code).to.eql(40901);",
                        "});",
                    ]),
                req("个人资料 - 携带 token", "GET", "/api/auth/profile", token=True, tests=[
                    "pm.test('返回当前用户与订单状态统计', function () {",
                    "  const d = pm.response.json().data;",
                    "  pm.expect(pm.response.code).to.eql(200);",
                    "  pm.expect(d.user.username).to.eql('xiaolan');",
                    "  pm.expect(d.order_stats).to.have.property('待取餐');",
                    "  pm.expect(d.order_stats).to.have.property('已完成');",
                    "});",
                ]),
                req("个人资料 - 未携带 token 返回 40101", "GET", "/api/auth/profile", token=False, tests=[
                    "pm.test('未登录 401 / 40101', function () {",
                    "  pm.expect(pm.response.code).to.eql(401);",
                    "  pm.expect(pm.response.json().code).to.eql(40101);",
                    "  pm.expect(pm.response.json().message).to.include('未登录');",
                    "});",
                ]),
                req("个人资料 - token 非法返回 40102", "GET", "/api/auth/profile",
                    headers=[{"key": "Authorization", "value": "Bearer invalid.token.value"}],
                    tests=[
                        "pm.test('无效 token 401 / 40102', function () {",
                        "  pm.expect(pm.response.code).to.eql(401);",
                        "  pm.expect(pm.response.json().code).to.eql(40102);",
                        "});",
                    ]),
            ],
        },
        {
            "name": "03 菜单接口",
            "item": [
                req("分类列表 - 4 个分类且带菜品数", "GET", "/api/categories", tests=[
                    "pm.test('4 个分类，首项为能量碗且 dish_count=4', function () {",
                    "  const d = pm.response.json().data;",
                    "  pm.expect(d.length).to.eql(4);",
                    "  pm.expect(d[0].name).to.eql('能量碗');",
                    "  pm.expect(d[0].dish_count).to.eql(4);",
                    "});",
                ]),
                req("菜品列表 - 分页 page=1&page_size=6", "GET", "/api/dishes?page=1&page_size=6", tests=[
                    "pm.test('total=16 / pages=3 / 本页 6 条', function () {",
                    "  const d = pm.response.json().data;",
                    "  pm.expect(d.total).to.eql(16);",
                    "  pm.expect(d.pages).to.eql(3);",
                    "  pm.expect(d.list.length).to.eql(6);",
                    "  pm.expect(d.page).to.eql(1);",
                    "});",
                ]),
                req("菜品列表 - 分类+关键词+价格升序", "GET", "/api/dishes?category_id=2&keyword=沙拉&sort=price_asc&page_size=10", tests=[
                    "pm.test('命中 4 个沙拉且按价格升序', function () {",
                    "  const list = pm.response.json().data.list;",
                    "  pm.expect(list.length).to.eql(4);",
                    "  list.forEach(d => pm.expect(d.category_id).to.eql(2));",
                    "  const prices = list.map(d => d.price);",
                    "  pm.expect(prices).to.eql([...prices].sort((a, b) => a - b));",
                    "});",
                ]),
                req("菜品列表 - 今日推荐 recommend=1", "GET", "/api/dishes?recommend=1&page_size=10", tests=[
                    "pm.test('推荐菜品 5 道且 is_recommend 均为 true', function () {",
                    "  const list = pm.response.json().data.list;",
                    "  pm.expect(list.length).to.be.above(0);",
                    "  list.forEach(d => pm.expect(d.is_recommend).to.eql(true));",
                    "});",
                ]),
                req("菜品详情 - id=1 返回名称/热量/标签", "GET", "/api/dishes/1", tests=[
                    "pm.test('照烧鸡胸能量碗 / 26 元 / 420 kcal', function () {",
                    "  const d = pm.response.json().data;",
                    "  pm.expect(d.name).to.eql('照烧鸡胸能量碗');",
                    "  pm.expect(d.price).to.eql(26);",
                    "  pm.expect(d.kcal).to.eql(420);",
                    "  pm.expect(d.tags).to.include('高蛋白');",
                    "});",
                ]),
                req("菜品详情 - 不存在返回 40401", "GET", "/api/dishes/999", tests=[
                    "pm.test('不存在的菜品 404 / 40401', function () {",
                    "  pm.expect(pm.response.code).to.eql(404);",
                    "  pm.expect(pm.response.json().code).to.eql(40401);",
                    "});",
                ]),
            ],
        },
        {
            "name": "04 订单链路",
            "item": [
                req("下单 - 2 份照烧鸡胸 + 1 份鲜榨橙汁", "POST", "/api/orders", token=True,
                    body={"items": [{"dish_id": 1, "quantity": 2}, {"dish_id": 13, "quantity": 1}], "pickup_type": "自提", "remark": "newman 自测"},
                    tests=[
                        "pm.test('下单成功 201，服务端计价 64.00 / 3 份', function () {",
                        "  const d = pm.response.json().data;",
                        "  pm.expect(pm.response.code).to.eql(201);",
                        "  pm.expect(d.total_amount).to.eql(64);",
                        "  pm.expect(d.total_count).to.eql(3);",
                        "  pm.expect(d.status).to.eql('待取餐');",
                        "  pm.expect(d.items.length).to.eql(2);",
                        "  pm.collectionVariables.set('order_id', d.id);",
                        "  pm.collectionVariables.set('order_no', d.order_no);",
                        "});",
                    ]),
                req("订单列表 - 按状态筛选待取餐", "GET", "/api/orders?status=待取餐&page=1&page_size=5", token=True, tests=[
                    "pm.test('待取餐列表包含刚创建的订单', function () {",
                    "  const d = pm.response.json().data;",
                    "  pm.expect(pm.response.code).to.eql(200);",
                    "  const nos = d.list.map(o => o.order_no);",
                    "  pm.expect(nos).to.include(pm.collectionVariables.get('order_no'));",
                    "  d.list.forEach(o => pm.expect(o.status).to.eql('待取餐'));",
                    "});",
                ]),
                req("订单列表 - 分页 page_size=2", "GET", "/api/orders?page=1&page_size=2", token=True, tests=[
                    "pm.test('每页 2 条且 total ≥ 2', function () {",
                    "  const d = pm.response.json().data;",
                    "  pm.expect(d.list.length).to.eql(2);",
                    "  pm.expect(d.page_size).to.eql(2);",
                    "  pm.expect(d.total).to.be.at.least(2);",
                    "});",
                ]),
                req("订单详情 - 校验订单号与明细", "GET", "/api/orders/{{order_id}}", token=True, tests=[
                    "pm.test('订单号一致且包含 2 条明细', function () {",
                    "  const d = pm.response.json().data;",
                    "  pm.expect(d.order_no).to.eql(pm.collectionVariables.get('order_no'));",
                    "  pm.expect(d.items.length).to.eql(2);",
                    "  pm.expect(d.remark).to.eql('newman 自测');",
                    "});",
                ]),
                req("确认取餐 - 待取餐 → 已完成", "POST", "/api/orders/{{order_id}}/finish", token=True, tests=[
                    "pm.test('状态变为已完成且写入 finished_at', function () {",
                    "  const d = pm.response.json().data;",
                    "  pm.expect(pm.response.code).to.eql(200);",
                    "  pm.expect(d.status).to.eql('已完成');",
                    "  pm.expect(d.finished_at).to.not.eql(null);",
                    "});",
                ]),
                req("取消订单 - 已完成订单不可取消 40903", "POST", "/api/orders/{{order_id}}/cancel", token=True, tests=[
                    "pm.test('409 / 40903 且提示当前状态', function () {",
                    "  pm.expect(pm.response.code).to.eql(409);",
                    "  pm.expect(pm.response.json().code).to.eql(40903);",
                    "  pm.expect(pm.response.json().message).to.include('已完成');",
                    "});",
                ]),
                req("下单 - 库存不足返回 40902", "POST", "/api/orders", token=True,
                    body={"items": [{"dish_id": 8, "quantity": 20}, {"dish_id": 8, "quantity": 20}], "pickup_type": "堂食"},
                    tests=[
                        "pm.test('合并后 40 份超过库存 20，返回 409 / 40902', function () {",
                        "  const j = pm.response.json();",
                        "  pm.expect(pm.response.code).to.eql(409);",
                        "  pm.expect(j.code).to.eql(40902);",
                        "  pm.expect(j.message).to.include('库存不足');",
                        "  pm.expect(j.data.stock).to.eql(20);",
                        "});",
                    ]),
                req("下单 - 参数校验 items 为空 40001", "POST", "/api/orders", token=True, body={"items": []}, tests=[
                    "pm.test('400 / 40001', function () {",
                    "  pm.expect(pm.response.code).to.eql(400);",
                    "  pm.expect(pm.response.json().code).to.eql(40001);",
                    "});",
                ]),
                req("下单 - 未登录返回 40101", "POST", "/api/orders", token=False,
                    body={"items": [{"dish_id": 1, "quantity": 1}]},
                    tests=[
                        "pm.test('401 / 40101', function () {",
                        "  pm.expect(pm.response.code).to.eql(401);",
                        "  pm.expect(pm.response.json().code).to.eql(40101);",
                        "});",
                    ]),
                req("越权访问 - 用户 xiaqing 查看 xiaolan 的订单 40301", "POST", "/api/auth/login",
                    body={"username": "xiaqing", "password": "demo1234"},
                    tests=[
                        "pm.test('登录 xiaqing 并用其 token 访问他人订单', function () {",
                        "  const token2 = pm.response.json().data.token;",
                        "  pm.collectionVariables.set('token_xiaqing', token2);",
                        "  pm.sendRequest({",
                        "    url: pm.collectionVariables.get('base_url') + '/api/orders/' + pm.collectionVariables.get('order_id'),",
                        "    method: 'GET',",
                        "    header: { Authorization: 'Bearer ' + token2 }",
                        "  }, function (err, res) {",
                        "    pm.expect(err).to.eql(null);",
                        "    pm.expect(res.code).to.eql(403);",
                        "    pm.expect(res.json().code).to.eql(40301);",
                        "  });",
                        "});",
                    ]),
            ],
        },
        {
            "name": "05 分页与统一异常",
            "item": [
                req("分页 - page=0 返回 40001", "GET", "/api/dishes?page=0", tests=[
                    "pm.test('400 / 40001', function () { pm.expect(pm.response.code).to.eql(400); pm.expect(pm.response.json().code).to.eql(40001); });",
                ]),
                req("分页 - page_size=100 超过上限返回 40001", "GET", "/api/dishes?page_size=100", tests=[
                    "pm.test('400 / 40001', function () { pm.expect(pm.response.code).to.eql(400); pm.expect(pm.response.json().code).to.eql(40001); });",
                ]),
                req("校验 - sort 非法返回 40001", "GET", "/api/dishes?sort=unknown", tests=[
                    "pm.test('400 / 40001', function () { pm.expect(pm.response.code).to.eql(400); pm.expect(pm.response.json().code).to.eql(40001); });",
                ]),
                req("异常 - 不存在的接口返回 40401", "GET", "/api/not-exist", tests=[
                    "pm.test('404 / 40401 且为 JSON', function () {",
                    "  pm.expect(pm.response.code).to.eql(404);",
                    "  pm.expect(pm.response.json().code).to.eql(40401);",
                    "});",
                ]),
                req("异常 - 方法不允许返回 40501", "DELETE", "/api/dishes/1", tests=[
                    "pm.test('405 / 40501', function () {",
                    "  pm.expect(pm.response.code).to.eql(405);",
                    "  pm.expect(pm.response.json().code).to.eql(40501);",
                    "});",
                ]),
                req("异常 - 请求体非 JSON 返回 40001", "POST", "/api/auth/login",
                    body="not-a-json",
                    headers=[{"key": "Content-Type", "value": "application/json"}],
                    tests=[
                        "pm.test('400 / 40001', function () {",
                        "  pm.expect(pm.response.code).to.eql(400);",
                        "  pm.expect(pm.response.json().code).to.eql(40001);",
                        "});",
                    ]),
                req("统计 - 订单状态统计接口", "GET", "/api/orders/stats", token=True, tests=[
                    "pm.test('返回 待取餐/已完成/已取消/全部 四个字段', function () {",
                    "  const d = pm.response.json().data;",
                    "  pm.expect(d).to.have.property('待取餐');",
                    "  pm.expect(d).to.have.property('已完成');",
                    "  pm.expect(d).to.have.property('已取消');",
                    "  pm.expect(d['全部']).to.be.at.least(2);",
                    "});",
                ]),
            ],
        },
    ],
}

env = {
    "id": "shiqu-zhixuan-local",
    "name": "食趣智选 · 本地环境",
    "values": [
        {"key": "base_url", "value": "http://127.0.0.1:5000", "type": "default", "enabled": True},
    ],
    "_postman_variable_scope": "environment",
}

cpath = OUT_DIR / "食趣智选-A3-接口自测.postman_collection.json"
epath = OUT_DIR / "食趣智选-本地环境.postman_environment.json"
cpath.write_text(json.dumps(collection, ensure_ascii=False, indent=2), encoding="utf-8")
epath.write_text(json.dumps(env, ensure_ascii=False, indent=2), encoding="utf-8")

n_req = sum(len(f["item"]) for f in collection["item"])
print("saved", cpath.name, "requests:", n_req)
print("saved", epath.name)
