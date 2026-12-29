# 食趣智选 · 校园轻食点单小程序

> Flask + MySQL 前后端开发实训项目（工单 A3）：微信小程序原生端 + Flask REST API + MySQL 8.0 + 可选 H5 联调端。

![小程序首页](screenshots/wx/01_点单首页.png)

## 一、项目解决什么问题

校园里的轻食 / 咖啡档口在午餐高峰常见三个问题：

| 痛点 | 本项目的做法 |
|---|---|
| 排队点单慢、口头点单容易记错 | 小程序端直接浏览菜单、选规格份数下单，订单落库为结构化数据 |
| 菜单、库存、销量分散在纸质台账，无法实时统计 | MySQL 统一存 `categories / dishes / orders / order_items / users` 五张表，下单在事务内扣库存、记销量 |
| 前后端接口口径不统一、出错返回格式混乱 | Flask 蓝图统一 `/api` 前缀，统一 `{code, message, data}` 响应、统一异常处理、统一分页结构，JWT token 登录态 |

完整链路：

```
微信小程序（WXML/WXSS/JS + wx.request）  ─┐
                                          ├─►  Flask REST API（蓝图 / JWT / 统一异常 / 分页） ─►  MySQL 8.0（5 张表，InnoDB 外键 + 事务）
H5 联调端（web/，同一套接口，浏览器可跑） ─┘
```

实测结果（2026-12-29 真实运行，数据为演示快照）：

| 指标 | 结果 |
|---|---|
| 接口数量 | 13 个（认证 3、菜单 3、订单 6、健康检查 1） |
| 数据库 | `shiqu_zhixuan` 5 张表：3 个用户、4 个分类、16 道菜品、8 笔订单（已完成 6 / 待取餐 1 / 已取消 1）、15 条订单明细 |
| Postman 自测 | 集合 31 个请求，`newman` 执行 32 次 HTTP 请求（含越权用例内 1 次子请求），**32 条断言全部通过、0 失败**，平均响应 44 ms |
| 微信小程序端 | 微信开发者工具 2.02.2612020 模拟器内真实跑通「浏览 → 详情 → 加购 → 登录 → 下单 → 订单 → 确认取餐」，`tools/e2e_wx.py` 10 步全通过 |
| H5 联调端 | `tools/e2e_h5.py` 9 步全通过，下单金额 ¥64.00 与服务端计价一致 |
| 下单事务 | 重复菜品合并、库存行锁（`SELECT ... FOR UPDATE`）、服务端计价、库存不足返回 409 且不落单 |

更多截图见 [Screenshots](#十二截图清单)。

## 二、主要功能

| 模块 | 功能 | 实现位置 |
|---|---|---|
| 认证鉴权 | 注册、登录（PBKDF2 密码哈希 + HS256 JWT，有效期 24h）、个人资料与订单统计、`@login_required` 拦截 | `backend/api/auth.py`、`backend/utils/auth.py` |
| 菜单 | 分类列表（含菜品数）、菜品分页列表（分类 / 关键词 / 推荐 / 4 种排序）、菜品详情 | `backend/api/menu.py` |
| 订单 | 下单、订单分页列表（状态筛选）、订单详情、取消订单（返还库存）、确认取餐、状态统计 | `backend/api/orders.py` |
| 统一规范 | 统一响应 `{code, message, data}`、业务错误码表、404/405/400/500 统一 JSON、分页参数校验 | `backend/utils/response.py`、`errors.py`、`pagination.py`、`backend/app.py` |
| 数据模型 | 5 张表与 ORM 映射、外键、唯一索引、`Numeric` 金额、`onupdate` 级联 | `backend/models.py`、`sql/init.sql` |
| 小程序端 | 点单首页（搜索 / 分类 / 今日推荐 / 分页加载）、菜品详情、购物车（取餐方式 / 备注 / 金额）、登录注册、订单列表、订单详情、我的 | `miniprogram/pages/*`、`miniprogram/utils/request.js` |
| H5 联调端 | 与小程序端同结构同接口的移动端页面，方便无开发者工具时用浏览器联调与截图 | `web/index.html`、`web/app.js`、`web/style.css` |
| 接口自测 | Postman Collection v2.1（5 个分组 31 个请求，含断言）+ 本地环境文件，可用 Postman / newman 运行 | `postman/*.json` |
| 自动化验证 | H5 端到端（Playwright + 本机 Chrome）、小程序端到端（CDP 操作开发者工具模拟器） | `tools/e2e_h5.py`、`tools/e2e_wx.py`、`tools/wx_sim.py` |
| 文档与图表 | README、接口文档、E-R 图、AI 使用日志、联调问题记录、数据库 / 接口 / 运行截图 | `docs/`、`screenshots/` |

## 三、目录结构

```text
shiqu-zhixuan/
├─ backend/                     # Flask 后端（可直接 python run.py 启动）
│  ├─ app.py                    # 应用工厂：注册蓝图、全局异常、健康检查、托管 /h5/
│  ├─ run.py                    # 启动入口
│  ├─ config.py                 # 环境变量配置（数据库、JWT）
│  ├─ extensions.py             # SQLAlchemy 实例
│  ├─ models.py                 # User / Category / Dish / Order / OrderItem
│  ├─ api/                      # 蓝图：auth / menu / orders
│  └─ utils/                    # response / errors / auth / pagination
├─ miniprogram/                 # 微信小程序原生端（开发者工具导入此目录）
│  ├─ app.js / app.json / app.wxss / sitemap.json / project.config.json / config.js
│  ├─ utils/request.js          # wx.request 封装（baseUrl、token、错误码、401 跳登录）
│  └─ pages/                    # index / detail / cart / orders / order-detail / login / mine
├─ web/                         # H5 联调端（由 Flask 托管在 /h5/）
├─ postman/                     # Postman 集合与环境文件
├─ sql/
│  ├─ init.sql                  # 建库建表 + 演示数据（可重复执行）
│  └─ dump.sql                  # 最终数据快照（mysqldump 导出）
├─ docs/
│  ├─ 接口文档.md               # 13 个接口的请求/响应/错误码说明与真实示例
│  ├─ AI使用日志.md             # AI 辅助记录（需求、设计、排障、采纳与理解）
│  ├─ 联调问题记录.md           # 联调 bug、AI 排查建议与采纳情况
│  └─ er_diagram.png            # 数据库 E-R 图
├─ screenshots/
│  ├─ wx/                       # 微信开发者工具模拟器真实截图（00-10）
│  ├─ db/                       # Windows Terminal 中 mysql 客户端真实查询窗口截图（01-04）
│  ├─ postman/                  # Windows Terminal 中 newman 真实运行窗口截图（01-04）
│  └─ h5/                       # H5 联调端 Playwright 真实截图（01-09）
├─ tools/                       # 联调 / 自测 / 文档脚本（e2e_h5.py、e2e_wx.py、wx_sim.py、make_er_diagram.py、make_postman_collection.py）
├─ README.md
├─ LICENSE                      # MIT
├─ requirements.txt             # 后端依赖
├─ requirements-dev.txt         # 自测/截图工具依赖
└─ .gitignore
```

## 四、安装方法

### 4.1 环境要求

| 项 | 实测版本 | 说明 |
|---|---|---|
| 操作系统 | Windows 11 64 位 | 后端与小程序代码跨平台；`tools/` 中截图工具使用 Windows 字体/本机浏览器 |
| Python | 3.12.14（虚拟环境 `.venv`） | 工单建议 3.10，本项目在 3.12 上开发与实测 |
| MySQL | 8.0.28（`utf8mb4`） | 默认 `127.0.0.1:3306` |
| 微信开发者工具 | 2.02.2612020 Stable（Windows 64） | 运行小程序端；需登录微信账号并使用可用 AppID |
| Node.js | 22.x | 仅运行 `npx newman` 时需要（可选） |
| 浏览器 | Chrome | H5 联调端与 `tools/e2e_h5.py` 使用（可选） |

### 4.2 安装后端依赖

```bash
cd shiqu-zhixuan
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
# 如需运行 tools/ 下自测脚本：
.venv\Scripts\python -m pip install -r requirements-dev.txt
```

`requirements.txt` 固定版本：`Flask==3.1.3`、`Flask-SQLAlchemy==3.1.1`、`SQLAlchemy==2.1.10`、`PyMySQL==1.2.4`、`cryptography==51.0.1`（MySQL 8 默认 `caching_sha2_password` 需要）、`PyJWT==2.15.1`。

### 4.3 初始化数据库

启动本机 MySQL 8.0 后执行：

```bash
mysql -h127.0.0.1 -uroot -p --default-character-set=utf8mb4 < sql/init.sql
```

`sql/init.sql` 会创建数据库 `shiqu_zhixuan`、5 张表，并写入演示数据（4 个分类、16 道菜品、3 个用户、6 笔历史订单）。脚本开头会 `DROP TABLE IF EXISTS`，**重复执行会清空现有订单**，请勿在有真实数据时直接重跑。

也可以直接导入快照（包含小程序 / H5 端到端演示产生的 2 笔订单，共 8 笔）：

```bash
mysql -h127.0.0.1 -uroot -p --default-character-set=utf8mb4 < sql/dump.sql
```

### 4.4 环境变量

| 变量 | 默认值 | 说明 |
|---|---|---|
| `MYSQL_HOST` | `127.0.0.1` | MySQL 主机 |
| `MYSQL_PORT` | `3306` | MySQL 端口 |
| `MYSQL_USER` | `root` | MySQL 用户 |
| `MYSQL_PASSWORD` | 空 | MySQL 密码，**只从环境变量读取，不写入源码** |
| `MYSQL_DB` | `shiqu_zhixuan` | 数据库名 |
| `JWT_SECRET` | 本地开发默认值 | 生产环境必须覆盖为 32 字节以上随机串 |
| `JWT_EXPIRE_HOURS` | `24` | token 有效期（小时） |
| `APP_HOST` / `APP_PORT` | `127.0.0.1` / `5000` | 后端监听地址与端口 |

PowerShell 示例：

```powershell
$env:MYSQL_PASSWORD = "你的密码"
$env:JWT_SECRET   = "请替换为32字节以上的随机字符串"
cd backend
..\.venv\Scripts\python.exe run.py
```

### 4.5 启动后端

```bash
cd backend
..\.venv\Scripts\python.exe run.py
```

看到 `Running on http://127.0.0.1:5000` 后验证：

```bash
curl http://127.0.0.1:5000/api/health
# {"code":0,"data":{"database":"connected","mysql_version":"8.0.28","status":"ok"},"message":"success"}
```

### 4.6 微信小程序端

1. 打开微信开发者工具（需登录微信账号）。
2. 「导入项目」→ 目录选择 `miniprogram/`。
3. **AppID**：仓库内 `miniprogram/project.config.json` 的 `appid` 为占位值 `touristappid`（新版开发者工具已不支持游客模式）。请在导入弹窗里选择你自己账号下的测试号 / 小程序 AppID；**不要把自己的 AppID 提交到仓库**（开发者工具会把它写入 `project.config.json` 和 `project.private.config.json`，后者已在 `.gitignore` 中）。
4. 「详情 → 本地设置」确认勾选 **不校验合法域名、web-view（业务域名）、TLS 版本以及 HTTPS 证书**（`project.config.json` 已预设 `"urlCheck": false`）。
5. 真机预览时，把 `miniprogram/config.js` 的 `baseUrl` 改成电脑局域网地址（如 `http://192.168.1.10:5000`），并保证手机与电脑同一网段。

### 4.7 Postman / newman

- 图形界面：Postman → Import → 依次导入 `postman/食趣智选-A3-接口自测.postman_collection.json` 与 `postman/食趣智选-本地环境.postman_environment.json`，右上角选择「食趣智选 · 本地环境」后按分组运行。
- 命令行（无需打开 Postman）：

```bash
npx --yes newman@6 run "postman/食趣智选-A3-接口自测.postman_collection.json" \
  -e "postman/食趣智选-本地环境.postman_environment.json" --reporters cli
```

## 五、使用方法

### 5.1 演示账号

| 用户名 | 密码 | 昵称 |
|---|---|---|
| `xiaolan` | `demo1234` | 小蓝 |
| `xiaqing` | `demo1234` | 小晴 |
| `xiahe` | `demo1234` | 小禾 |

均为虚构测试账号，密码在 `sql/init.sql` 中以 PBKDF2-SHA256 哈希存储。

### 5.2 小程序端操作链路

1. 首页「点单」：可搜索（如「鸡胸」「低卡」）、切换分类（能量碗 / 轻食沙拉 / 手作三明治 / 鲜萃果饮）、查看「今日推荐」、上拉/点击加载更多（每页 6 条）。
2. 点击菜品进入详情，使用 `− / +` 选择份数（1~20，且不超过库存），「加入购物车」或「立即下单」。
3. 「购物车」修改份数、选择取餐方式（到店自提 / 堂食）、填写备注，点击「提交订单」；未登录会先跳转登录页，登录后回到购物车再次提交（登录态保存在本地存储）。
4. 「订单」查看列表（全部 / 待取餐 / 已完成 / 已取消），可对「待取餐」订单「确认取餐」或「取消订单」。
5. 「我的」查看昵称、订单统计与登录态。

### 5.3 H5 联调端

浏览器打开 <http://127.0.0.1:5000/h5/>（移动端视口效果最佳），页面结构与小程序端一一对应，调用同一套 `/api` 接口。

### 5.4 curl 快速体验

```bash
# 1) 登录拿 token
curl -s -X POST http://127.0.0.1:5000/api/auth/login \
  -H "Content-Type: application/json" \
  -d "{\"username\":\"xiaolan\",\"password\":\"demo1234\"}"

# 2) 菜品分页 + 关键词 + 价格升序
curl -s "http://127.0.0.1:5000/api/dishes?keyword=沙拉&sort=price_asc&page=1&page_size=10"

# 3) 下单（把 <TOKEN> 换成上一步返回的 token）
curl -s -X POST http://127.0.0.1:5000/api/orders \
  -H "Content-Type: application/json" -H "Authorization: Bearer <TOKEN>" \
  -d "{\"items\":[{\"dish_id\":1,\"quantity\":2},{\"dish_id\":13,\"quantity\":1}],\"pickup_type\":\"自提\",\"remark\":\"少冰\"}"

# 4) 我的订单（待取餐）
curl -s "http://127.0.0.1:5000/api/orders?status=待取餐&page=1&page_size=5" -H "Authorization: Bearer <TOKEN>"
```

### 5.5 端到端自测脚本

```bash
# H5 端到端（需后端已启动；--shots 1 同时输出截图到 screenshots/h5/）
.venv\Scripts\python.exe tools\e2e_h5.py --shots 1

# 微信小程序端到端（需：开发者工具已打开项目并编译成功，并以调试端口启动）
#   "微信开发者工具.exe" --remote-debugging-port=9222
.venv\Scripts\python.exe tools\e2e_wx.py

# 重新生成 E-R 图
.venv\Scripts\python.exe tools\make_er_diagram.py
```

数据库与接口自测截图（`screenshots/db/`、`screenshots/postman/`）都是在 Windows Terminal 中直接运行真实命令后截取的窗口画面，复现方式：

```bash
# 接口自测（截图来源，完整输出另存于 screenshots/postman/newman_output.txt）
npx --yes newman@6 run "postman/食趣智选-A3-接口自测.postman_collection.json" -e "postman/食趣智选-本地环境.postman_environment.json" --reporters cli

# 数据库核对（截图来源，交互式 mysql 客户端）
mysql -h127.0.0.1 -uroot -p -D shiqu_zhixuan --default-character-set=utf8mb4 -t
```

> `tools/e2e_*.py` 与 newman 都会真实创建订单 / 用户；重置演示数据请重新执行 `sql/init.sql`，或导入 `sql/dump.sql` 快照。

## 六、输入输出示例

以下均为本机真实请求 / 响应（2026-12-29 运行，部分长响应已截断）。

### 6.1 登录 `POST /api/auth/login`

请求：

```json
{"username": "xiaolan", "password": "demo1234"}
```

响应 `200`：

```json
{
  "code": 0,
  "message": "登录成功",
  "data": {
    "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9....",
    "token_type": "Bearer",
    "expires_in": 86400,
    "user": {"id": 1, "username": "xiaolan", "nickname": "小蓝", "phone": "13800000001", "created_at": "2026-12-20 09:00:00"}
  }
}
```

密码错误响应 `401`：

```json
{"code": 40103, "message": "用户名或密码错误", "data": null}
```

### 6.2 菜品分页 `GET /api/dishes?page=1&page_size=2`

响应 `200`（`list` 只留 1 条示意）：

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "list": [
      {
        "id": 13, "name": "鲜榨橙汁", "category_id": 4, "category_name": "鲜萃果饮",
        "description": "当日鲜榨，不加糖不加水，富含维生素 C",
        "price": 12.0, "kcal": 110, "tags": ["维C", "无添加"], "emoji": "🍊",
        "stock": 58, "sales": 144, "is_recommend": true, "status": 1
      }
    ],
    "total": 16, "page": 1, "page_size": 2, "pages": 8,
    "filters": {"category_id": null, "keyword": "", "recommend": null, "sort": "default"}
  }
}
```

支持的查询参数：

| 参数 | 取值 | 说明 |
|---|---|---|
| `category_id` | 分类 id | 不存在返回 404 / 40401 |
| `keyword` | ≤30 字符 | 模糊匹配菜名、描述、标签 |
| `recommend` | `0` / `1` | 只看推荐 / 非推荐 |
| `sort` | `default` / `sales` / `price_asc` / `price_desc` | 默认：推荐优先 + 销量降序 |
| `page` | ≥1 | 非法返回 400 / 40001 |
| `page_size` | 1~50 | 超过 50 返回 400 / 40001 |

### 6.3 下单 `POST /api/orders`（需 token）

请求：

```json
{
  "items": [{"dish_id": 1, "quantity": 2}, {"dish_id": 13, "quantity": 1}],
  "pickup_type": "自提",
  "remark": "少冰，谢谢"
}
```

响应 `201`：

```json
{
  "code": 0,
  "message": "下单成功",
  "data": {
    "id": 100, "order_no": "SQ20261229101439615", "user_id": 1,
    "total_amount": 64.0, "total_count": 3, "pickup_type": "自提", "remark": "少冰，谢谢",
    "status": "待取餐", "created_at": "2026-12-29 10:14:39", "finished_at": null, "cancelled_at": null,
    "items": [
      {"dish_id": 1, "dish_name": "照烧鸡胸能量碗", "emoji": "🍱", "unit_price": 26.0, "quantity": 2, "subtotal": 52.0},
      {"dish_id": 13, "dish_name": "鲜榨橙汁", "emoji": "🍊", "unit_price": 12.0, "quantity": 1, "subtotal": 12.0}
    ]
  }
}
```

库存不足响应 `409`（同一菜品重复提交会先合并再校验）：

```json
{"code": 40902, "message": "「牛油果虾仁沙拉」库存不足，仅剩 20 份", "data": {"dish_id": 8, "stock": 20, "need": 40}}
```

未登录响应 `401`：

```json
{"code": 40101, "message": "未登录，请在请求头携带 Authorization: Bearer <token>", "data": null}
```

### 6.4 订单列表 / 详情 / 状态流转

`GET /api/orders?status=待取餐&page=1&page_size=5` → `200`：

```json
{
  "code": 0, "message": "success",
  "data": {
    "list": [{"id": 1, "order_no": "SQ20261228114200101", "total_amount": 36.0, "total_count": 2, "status": "待取餐", "items": [{"dish_name": "凯撒鸡胸沙拉", "quantity": 1, "subtotal": 24.0}]}],
    "total": 1, "page": 1, "page_size": 5, "pages": 1, "filters": {"status": "待取餐"}
  }
}
```

`POST /api/orders/100/finish` → `200`：

```json
{"code": 0, "message": "已确认取餐", "data": {"id": 100, "status": "已完成", "finished_at": "2026-12-29 10:14:41", "...": "其余字段同订单详情"}}
```

`POST /api/orders/100/cancel`（订单已完成）→ `409`：

```json
{"code": 40903, "message": "当前订单状态为「已完成」，仅「待取餐」订单可以取消", "data": {"order_id": 100, "status": "已完成"}}
```

### 6.5 统一错误返回

| 场景 | HTTP | 响应体 `code` | `message` 示例 |
|---|---|---|---|
| 参数不合法（`page=0`） | 400 | 40001 | `page 必须是不小于 1 的整数` |
| 未携带 token | 401 | 40101 | `未登录，请在请求头携带 Authorization: Bearer <token>` |
| token 非法或过期 | 401 | 40102 | `token 无效，请重新登录` |
| 用户名或密码错误 | 401 | 40103 | `用户名或密码错误` |
| 访问他人订单 | 403 | 40301 | `无权访问他人的订单` |
| 资源不存在（菜品 / 订单 / 接口） | 404 | 40401 | `菜品 999 不存在或已下架` / `接口或资源不存在` |
| 请求方法不允许 | 405 | 40501 | `请求方法不被允许` |
| 用户名已存在 | 409 | 40901 | `用户名「xiaolan」已被注册` |
| 库存不足 | 409 | 40902 | `「牛油果虾仁沙拉」库存不足，仅剩 20 份` |
| 订单状态不允许操作 | 409 | 40903 | `当前订单状态为「已完成」，仅「待取餐」订单可以取消` |
| 菜品已下架 | 409 | 40904 | `「xxx」已下架，无法下单` |
| 服务器内部错误 | 500 | 50000 | `服务器内部错误，请稍后重试` |

### 6.6 数据库输出示例

```text
mysql> SELECT status AS 状态, COUNT(*) AS 笔数, SUM(total_amount) AS 金额合计 FROM orders GROUP BY status;
+--------+------+----------+
| 状态   | 笔数 | 金额合计 |
+--------+------+----------+
| 已取消 |    1 |    24.00 |
| 已完成 |    6 |   319.00 |
| 待取餐 |    1 |    36.00 |
+--------+------+----------+
```

真实截图：`screenshots/db/01_数据库表与行数.png`、`02_菜品测试数据.png`、`03_订单与明细.png`、`04_外键约束.png`。

## 七、接口一览

| 方法 | 路径 | 鉴权 | 说明 |
|---|---|---|---|
| GET | `/api/health` | 否 | 健康检查，返回数据库连通性与 MySQL 版本 |
| POST | `/api/auth/register` | 否 | 注册（username 3~20 位字母数字下划线，password 6~32 位） |
| POST | `/api/auth/login` | 否 | 登录，返回 `Bearer` token（有效期 24 小时） |
| GET | `/api/auth/profile` | 是 | 当前用户资料 + 订单状态统计 |
| GET | `/api/categories` | 否 | 分类列表（含各分类上架菜品数） |
| GET | `/api/dishes` | 否 | 菜品分页列表（筛选 / 搜索 / 排序 / 分页） |
| GET | `/api/dishes/<id>` | 否 | 菜品详情 |
| POST | `/api/orders` | 是 | 下单（事务扣库存、服务端计价） |
| GET | `/api/orders` | 是 | 我的订单分页列表（`status` 可选） |
| GET | `/api/orders/stats` | 是 | 我的订单状态统计（待取餐 / 已完成 / 已取消 / 全部） |
| GET | `/api/orders/<id>` | 是 | 订单详情（仅本人） |
| POST | `/api/orders/<id>/cancel` | 是 | 取消订单（仅待取餐，返还库存与销量） |
| POST | `/api/orders/<id>/finish` | 是 | 确认取餐（仅待取餐 → 已完成） |

详细字段、状态码与真实响应见 [`docs/接口文档.md`](docs/接口文档.md)。

## 八、数据库设计

![E-R 图](docs/er_diagram.png)

| 表 | 说明 | 关键约束 |
|---|---|---|
| `users` | 用户 | `username` 唯一；`password_hash` 为 PBKDF2 哈希 |
| `categories` | 菜品分类 | `name` 唯一；`sort_order` 排序 |
| `dishes` | 菜品 | `category_id` → `categories.id`（RESTRICT）；`price DECIMAL(8,2)`、`stock`、`sales`、`status` |
| `orders` | 订单 | `order_no` 唯一；`user_id` → `users.id`（RESTRICT）；`status ∈ {待取餐, 已完成, 已取消}` |
| `order_items` | 订单明细 | `order_id` → `orders.id`（CASCADE）；`dish_id` → `dishes.id`（RESTRICT）；保存菜名 / 单价快照 |

设计要点：

- 金额统一 `DECIMAL`，Python 侧用 `Numeric`，避免浮点误差；返回 JSON 时转 `float` 展示。
- 订单明细保存 `dish_name / emoji / unit_price` 快照，菜单改价不影响历史订单。
- 下单在单个事务中完成：锁定菜品行 → 校验上架与库存 → 写订单与明细 → 扣库存加销量 → 提交；任意校验失败整体回滚。
- 取消订单仅允许 `待取餐`，在事务中返还 `stock` 并扣回 `sales`。
- `sql/init.sql` 可重复执行（会重建表并重置演示数据）。

## 九、核心设计说明

### 9.1 蓝图分层

`app.py` 只做应用装配：加载配置 → 初始化 SQLAlchemy → 注册 `auth / menu / orders` 三个蓝图 → 注册全局异常处理 → 挂载 `/api/health` 与 `/h5/` 静态页。视图函数只做参数解析与调用，跨接口复用的逻辑放在 `utils/`（响应、异常、token、分页）。

### 9.2 统一响应与异常

- 成功一律 `{"code": 0, "message": "...", "data": ...}`，配合合适 HTTP 状态码（创建返回 201）。
- 业务异常抛 `ApiError(message, code, http_status, data)`，由全局处理器转为统一 JSON；HTTP 异常（400/404/405/413）与未捕获异常（500 / 50000）同样输出 JSON，不返回 HTML 错误页。
- 业务错误码按 `HTTP 状态 × 100 + 序号` 组织（如 40902 库存不足），便于前端按 `code` 做分支。

### 9.3 token 登录态

- 登录成功用 PyJWT 签发 HS256 token，载荷 `sub`（用户 id）、`username`、`iat`、`exp`。
- `@login_required` 读取 `Authorization: Bearer <token>`，解析失败分别返回 40101 / 40102，并把 `User` 放入 `g.current_user`。
- 小程序端 / H5 端把 token 存在本地存储，遇到 40101 / 40102 自动清除并跳转登录页；越权访问他人订单返回 403 / 40301。

### 9.4 分页

`utils/pagination.py` 统一解析并校验 `page`、`page_size`（1~50），使用 Flask-SQLAlchemy 的 `db.paginate` 返回：

```json
{"list": [], "total": 16, "page": 1, "page_size": 6, "pages": 3}
```

### 9.5 小程序端请求封装

`miniprogram/utils/request.js` 统一拼接 `config.baseUrl + '/api'`，自动附带 `Authorization`，根据 `payload.code` 判断成功 / 失败；40101 / 40102 时清除本地 token 并跳转登录页；网络失败给出中文 Toast。

## 十、测试与验证

| 验证方式 | 脚本 / 文件 | 结果 |
|---|---|---|
| 接口断言（Postman 集合） | `postman/食趣智选-A3-接口自测.postman_collection.json` | 32 次请求 / 32 条断言全部通过、0 失败 |
| H5 端到端 | `tools/e2e_h5.py` | 9 步通过：首页 → 分类 → 详情 → 加购 → 未登录拦截 → 登录 → 下单 → 订单列表 → 我的 → 确认取餐 |
| 小程序端到端 | `tools/e2e_wx.py`（微信开发者工具模拟器） | 10 步通过：首页 → 分类 → 详情 → 数量 +1 → 加购 → 购物车 → 登录页 → 下单 → 确认取餐 → 订单列表 → 我的 |
| 数据库核对 | `mysql` 客户端真实查询（截图见 `screenshots/db/`） | 5 张表行数 3 / 4 / 16 / 8 / 15；订单状态 已完成 6（¥319.00）、待取餐 1（¥36.00）、已取消 1（¥24.00） |

端到端链路实际产生的两笔订单（`sql/dump.sql` 中可见）：

| 订单号 | 来源 | 内容 | 金额 |
|---|---|---|---|
| `SQ20261229101439615` | 微信小程序模拟器 | 照烧鸡胸能量碗 ×2 + 鲜榨橙汁 ×1，自提，备注「少冰，谢谢」 | ¥64.00 |
| `SQ20261229101451978` | H5 联调端 | 照烧鸡胸能量碗 ×2 + 鲜榨橙汁 ×1，自提，备注「少冰，谢谢」 | ¥64.00 |

## 十一、已知限制

1. **AppID 需自备**：仓库内 `miniprogram/project.config.json` 是 `touristappid` 占位。新版微信开发者工具不再支持游客模式，需在导入时选择自己账号的测试号 / AppID；`project.private.config.json` 已加入 `.gitignore`，不会把个人 AppID 提交到仓库。
2. **无支付功能**：下单后为「待取餐」状态，取餐确认由用户点击「确认取餐」，不涉及微信支付。
3. **token 无刷新与黑名单**：token 过期需重新登录，退出登录仅清理本地存储。
4. **并发与库存**：下单用 `SELECT ... FOR UPDATE` 行锁保证单库并发安全，未做分布式锁与压测；高并发场景需进一步评估。
5. **菜品无真实图片**：演示用 emoji 作为菜品视觉元素，未接入图片存储 / CDN。
6. **H5 端定位**：`web/` 是联调演示端，用于没有微信开发者工具也能完整跑通前后端，不是生产 Web 商城。
7. **演示数据为虚构**：用户、手机号（1380000000x）、订单均为虚构，密码为公开演示口令 `demo1234`。
8. **端到端脚本会写数据**：`tools/e2e_*.py`、newman 会真实创建订单 / 用户，截图数据为一次性快照，重跑后数字会变化。

## 十二、截图清单

| 截图 | 说明 |
|---|---|
| `screenshots/wx/00_微信开发者工具_模拟器运行.png` | 微信开发者工具 2.02.2612020 打开项目 `shiqu-zhixuan`，模拟器运行首页，底部显示页面路径 `pages/index/index` |
| `screenshots/wx/01_点单首页.png` ~ `10_我的.png` | 模拟器渲染层逐页真实截图：首页、分类筛选、菜品详情、加入购物车、登录页、购物车、下单成功订单详情、确认取餐完成、订单列表、我的 |
| `screenshots/db/01_数据库表与行数.png` ~ `04_外键约束.png` | Windows Terminal 中 `mysql` 客户端真实查询窗口截图：5 张表与行数、菜品测试数据、订单快照、外键约束 |
| `screenshots/postman/01_接口自测_健康检查与认证.png` ~ `04_接口自测_异常与汇总.png` | Windows Terminal 中 `newman` 真实运行窗口截图：认证 / 菜单 / 订单 / 异常用例与 32/32 汇总 |
| `screenshots/h5/01_首页点单.png` ~ `09_订单已完成.png` | H5 联调端 Playwright 真实截图（390×844 手机视口） |
| `docs/er_diagram.png` | 数据库 E-R 图 |

## 十三、合规与隐私声明

- 所有用户、手机号、订单均为虚构演示数据，不包含真实个人信息。
- 数据库密码、JWT 密钥、微信 AppID 均不写入源码或仓库；`tools/` 中的数据库截图脚本通过 `MYSQL_PASSWORD` 环境变量读取密码。
- 小程序端仅使用 `wx.request` 访问本地后端，未使用云开发、未采集微信用户信息。
- 本项目代码与文档采用 [MIT License](LICENSE)；文档中引用的菜品名称为演示虚构名称。
