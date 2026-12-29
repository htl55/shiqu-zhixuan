# AI 使用日志（实训 A3 · 食趣智选小程序）

- 课程：Python 项目开发综合实训（工单 A3：食趣智选小程序——Flask+MySQL 前后端开发）
- AI 辅助工具：WorkBuddy AI 助手（桌面端代码智能体，对话式完成需求拆解、代码生成、排障与文档）
- 使用原则：AI 生成的代码与文档全部在本机真实运行验证后再采用；接口、页面、命令与数据均人工逐条校对；数据与截图只用真实运行结果。

## 一、AI 辅助总览

| 轮次 | 目标 | 关键 Prompt 要点 | AI 输出 | 我的校对 / 修改 | 验证方式 |
|---|---|---|---|---|---|
| 1 | 选题与接口清单 | 以“食趣智选”点餐为参考，自选校园生活服务主题，输出页面原型与接口清单 | 建议主题「校园轻食点单」；4 个 tab（点单/购物车/订单/我的）+ 3 个子页（详情/订单详情/登录）；接口清单 15 个 | 删除服务端购物车、支付、评价等超范围接口，收敛为 13 个；补充订单状态机与分页约定 | 对照工单步骤 1 逐项检查；接口写入 `docs/接口文档.md` |
| 2 | E-R 与建表 | 5 张表、主外键规范、测试数据完整，覆盖用户/菜品/订单 | `sql/init.sql`：users、categories、dishes、orders、order_items + 外键/唯一索引 + 16 道菜品 / 4 分类 / 3 用户 / 6 笔历史订单 | 增加 `order_items` 的 `dish_name / emoji / unit_price` 快照字段；金额改 `DECIMAL`；加 `kcal / tags / is_recommend / stock / sales` 以支持轻食场景 | MySQL 8.0.28 执行 `sql/init.sql`；`SHOW TABLES`、外键查询、行数核对（`screenshots/db/`） |
| 3 | 后端骨架 | Flask 蓝图模块化、统一响应、统一异常、分页 | `create_app` 工厂 + auth/menu/orders 三个蓝图 + `ApiError` + 全局异常处理 + `paginate()` | 把笼统的 400 细分为 40001/40101/40102/40103/40301/40401/40501/40901~40904/50000；补 `HTTPException` 单独映射，避免 404 返回 HTML | 逐个 curl / Postman 请求核对 JSON 结构 |
| 4 | 鉴权与下单事务 | token 登录态校验；下单并发安全、库存与金额 | PyJWT HS256 签发/校验、`@login_required`；下单 `SELECT ... FOR UPDATE` 锁行、合并重复菜品、服务端计价、扣库存加销量、失败回滚；取消返库存 | 增加 `pickup_type / remark` 校验与长度限制；增加单次 20 种 / 50 份上限；确认取消订单同时扣回 `sales`；`with_for_update` 只在事务内使用 | 订单链路 Postman 用例；库存不足 40902、越权 40301、状态冲突 40903 实测 |
| 5 | 小程序端 | 微信原生 WXML/WXSS/JS，页面齐全，`wx.request` 对接后端 | `app.js`（购物车/token 本地存储）、`utils/request.js`、7 个页面（index/detail/cart/orders/order-detail/login/mine）与样式 | 修复 `¥{{priceText}}` 重复货币符号；`&amp;` 改为纯文本；隐藏桌面 webview 滚动条；详情页按钮固定底部；购物车备注输入与取餐方式联动 | 微信开发者工具 2.02.2612020 模拟器真实运行 + `tools/e2e_wx.py` 10 步通过 |
| 6 | H5 联调端 | 无开发者工具时也能完整联调同一套接口，页面与小程序一一对应 | `web/index.html`、`style.css`、`app.js`（hash 路由 + fetch 封装 + 本地 token / 购物车） | 补充「登录后回到购物车再提交」的引导；401 时保存 `loginRedirect` 返回原页面；toast / 空状态 / 加载态补齐 | `tools/e2e_h5.py` 9 步通过，截图存 `screenshots/h5/` |
| 7 | 联调排障 | 记录 bug 与 AI 排查建议 | 逐项定位（见 `docs/联调问题记录.md` 12 条） | 每条都在本机复现并验证修复；无法自动化的部分（微信登录 / AppID）改为人工准备 | 修复后重跑 e2e 与 newman，32/32 通过 |
| 8 | 文档与脱敏 | README、接口文档、E-R 图、报告所需截图，公开前脱敏 | 生成 README 骨架、接口文档、E-R 绘图脚本，并在 Windows Terminal 中真实运行命令截取数据库与接口自测画面 | 逐条核对数字与源码一致；AppID 不写仓库（`project.config.json` 保持 `touristappid` 占位，`project.private.config.json` 入 `.gitignore`）；密码仅走环境变量 | 全仓库扫描姓名/学号/密码/本机路径；公开仓库不含个人 AppID |

## 二、AI 输出采纳与理解要点

1. **建表**：AI 初稿把 `price` 写成 `FLOAT`，我改为 `DECIMAL(8,2)` 并在 ORM 用 `Numeric`，避免金额精度问题；`order_items` 保存下单时菜名与单价快照，保证菜单改价不影响历史订单。
2. **下单单事务**：`SELECT ... FOR UPDATE` 锁定的意义是防止两个请求同时读到相同库存后超卖；校验在锁内完成，任何异常 `rollback`，保证不会出现「订单已落库但库存没扣」。
3. **统一异常**：`@app.errorhandler(Exception)` 若直接捕获会把 404/405 也变成 500，因此在处理器里判断 `isinstance(err, HTTPException)` 再交给专门分支；这是实测 `GET /api/dish` 返回 500 后修正的。
4. **token 载荷**：PyJWT 新版要求 `sub` 为字符串，因此写成 `str(user.id)`，解析时再 `int()`；过期 token 单独提示「登录已过期」便于前端引导重新登录。
5. **小程序购物车**：购物车放在本地存储（`sq_cart`），下单时只提交 `dish_id + quantity`，金额以服务端计算为准；`app.updateCartBadge()` 用 `wx.setTabBarBadge` 同步 tabBar 角标（在非 tab 页调用会失败，因此加了 `fail(){}`）。
6. **WXSS**：小程序没有 `gap` 的完整兼容性保障，卡片间距统一用 `margin`；`rpx` 以 750 设计稿换算（1px = 2rpx）。
7. **模拟器自动化**：开发者工具的模拟器页面是 `webview` 类型调试目标，必须按逻辑层 `getCurrentPages()` 栈顶路由匹配目标，且派发鼠标事件（touch 事件在桌面模拟器中不会转为 tap）——这些结论都是先尝试、看到数量未变化后再修正得到的。

## 三、AI 使用的不足与反思

- AI 能快速给出结构与样板代码，但**边界条件**（金额精度、重复菜品合并、库存返还、越权、状态机）必须对照自己的业务规则重新推演，不能直接照搬。
- AI 生成的文档数字必须回到数据库 / 日志核对：例如 README 中的 32 次请求、32 条断言、8 笔订单、¥64.00 均来自真实运行输出，而不是估算。
- AI 无法替代本机环境操作：微信开发者工具登录、AppID 选择、服务端口等需要人工完成；涉及个人 AppID / 密码 / 密钥的信息一律不写入代码与仓库。
- 后续可改进：补 pytest + CI、token 刷新与黑名单、真实菜品图片与支付流程。
