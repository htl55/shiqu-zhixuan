/* 食趣智选 · 移动端联调页（与微信小程序端调用同一套 /api 接口）
 * 路由用 hash 实现： #/home  #/dish/:id  #/cart  #/orders  #/order/:id  #/login  #/mine
 */
(function () {
  'use strict';

  var API = '/api';
  var view = document.getElementById('view');
  var titleEl = document.getElementById('page-title');
  var backBtn = document.getElementById('back-btn');
  var toastEl = document.getElementById('toast');

  function $(sel, root) { return (root || document).querySelector(sel); }
  function $$(sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); }
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function money(n) { return '¥' + Number(n || 0).toFixed(2); }

  // ---------------- 本地状态 ----------------
  var store = {
    get token() { return localStorage.getItem('sq_token') || ''; },
    set token(v) { if (v) localStorage.setItem('sq_token', v); else localStorage.removeItem('sq_token'); },
    get user() { try { return JSON.parse(localStorage.getItem('sq_user') || 'null'); } catch (e) { return null; } },
    set user(v) { if (v) localStorage.setItem('sq_user', JSON.stringify(v)); else localStorage.removeItem('sq_user'); },
    get cart() { try { return JSON.parse(localStorage.getItem('sq_cart') || '[]'); } catch (e) { return []; } },
    set cart(v) { localStorage.setItem('sq_cart', JSON.stringify(v)); updateCartBadge(); }
  };

  var state = {
    categories: null,
    list: { category_id: null, keyword: '', sort: 'default', page: 1, page_size: 6, pages: 0, total: 0, items: [], loading: false },
    pickup: '自提',
    remark: '',
    loginRedirect: '',
    orders: { status: '', page: 1, page_size: 5, pages: 0, total: 0, items: [], loading: false },
    loginMode: 'login'
  };

  var toastTimer = null;
  function toast(msg) {
    toastEl.textContent = msg;
    toastEl.classList.add('show');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { toastEl.classList.remove('show'); }, 1900);
  }

  // ---------------- 请求封装 ----------------
  function request(path, opts) {
    opts = opts || {};
    var method = opts.method || 'GET';
    var headers = { 'Content-Type': 'application/json' };
    if (opts.auth !== false && store.token) headers.Authorization = 'Bearer ' + store.token;
    var init = { method: method, headers: headers };
    if (opts.body !== undefined) init.body = JSON.stringify(opts.body);

    return fetch(API + path, init).then(function (res) {
      return res.json().catch(function () { throw new Error('接口返回格式异常'); }).then(function (payload) {
        if (payload.code !== 0) {
          if (payload.code === 40101 || payload.code === 40102) {
            store.token = '';
            store.user = null;
            if (location.hash.indexOf('#/login') !== 0) {
              state.loginRedirect = location.hash || '#/home';
              location.hash = '#/login';
            }
          }
          var err = new Error(payload.message || '请求失败');
          err.code = payload.code;
          err.data = payload.data;
          throw err;
        }
        return payload.data;
      });
    }, function () {
      throw new Error('网络异常，请确认后端服务已启动');
    });
  }

  // ---------------- 购物车 ----------------
  function addToCart(dish, qty) {
    qty = qty || 1;
    var cart = store.cart;
    var row = cart.filter(function (i) { return i.dish_id === dish.id; })[0];
    if (row) {
      row.quantity = Math.min(20, row.quantity + qty);
    } else {
      cart.push({ dish_id: dish.id, name: dish.name, price: dish.price, emoji: dish.emoji, quantity: qty });
    }
    store.cart = cart;
    toast('已加入购物车：' + dish.name);
  }

  function cartCount() {
    return store.cart.reduce(function (sum, i) { return sum + i.quantity; }, 0);
  }

  function updateCartBadge() {
    var badge = document.getElementById('cart-badge');
    if (!badge) return;
    var n = cartCount();
    badge.textContent = n > 99 ? '99+' : String(n);
    badge.classList.toggle('hidden', n === 0);
  }

  // ---------------- 首页 ----------------
  function renderHome() {
    state.list.category_id = null;
    state.list.page = 1;
    state.list.items = [];
    state.list.pages = 0;
    state.list.total = 0;

    view.innerHTML =
      '<section class="hero">' +
        '<div class="hero-tagline">HEALTHY &amp; FRESH · 校园轻食</div>' +
        '<div class="hero-title">今天也要好好吃饭</div>' +
        '<div class="hero-sub">现点现做 · 低卡轻负担 · 到店自提免排队</div>' +
        '<div class="searchbar"><span>🔍</span>' +
          '<input id="search-input" type="search" placeholder="搜索菜品或标签，如 鸡胸、低卡" value="' + esc(state.list.keyword) + '">' +
          '<button class="search-clear' + (state.list.keyword ? '' : ' hidden') + '" id="search-clear" type="button">清除</button>' +
        '</div>' +
      '</section>' +
      '<div class="chips" id="cat-chips"></div>' +
      '<div id="rec-section" class="' + (state.list.keyword ? 'hidden' : '') + '">' +
        '<div class="section-title">今日推荐 <small>低卡又好吃</small></div>' +
        '<div class="rec-scroll" id="rec-scroll"></div>' +
      '</div>' +
      '<div class="section-title"><span id="list-title">全部菜品</span><small id="list-meta"></small></div>' +
      '<div class="dish-list" id="dish-list"></div>' +
      '<div id="list-foot"></div>';

    var input = $('#search-input', view);
    var timer = null;
    input.addEventListener('input', function () {
      $('#search-clear', view).classList.toggle('hidden', !input.value);
      clearTimeout(timer);
      timer = setTimeout(function () {
        state.list.keyword = input.value.trim();
        $('#rec-section', view).classList.toggle('hidden', !!state.list.keyword);
        reloadList();
      }, 280);
    });
    $('#search-clear', view).addEventListener('click', function () {
      input.value = '';
      state.list.keyword = '';
      $('#search-clear', view).classList.add('hidden');
      $('#rec-section', view).classList.remove('hidden');
      reloadList();
    });

    $('#cat-chips', view).addEventListener('click', function (e) {
      var chip = e.target.closest('.chip');
      if (!chip) return;
      state.list.category_id = chip.dataset.id ? Number(chip.dataset.id) : null;
      $$('.chip', $('#cat-chips', view)).forEach(function (c) { c.classList.toggle('active', c === chip); });
      $('#list-title', view).textContent = chip.dataset.name || '全部菜品';
      reloadList();
    });

    $('#dish-list', view).addEventListener('click', function (e) {
      var add = e.target.closest('[data-add]');
      if (add) {
        e.stopPropagation();
        var dish = state.list.items.filter(function (d) { return d.id === Number(add.dataset.add); })[0];
        if (dish) addToCart(dish, 1);
        return;
      }
      var card = e.target.closest('.dish-card');
      if (card) location.hash = '#/dish/' + card.dataset.id;
    });
    $('#rec-scroll', view).addEventListener('click', function (e) {
      var card = e.target.closest('.rec-card');
      if (card) location.hash = '#/dish/' + card.dataset.id;
    });
    $('#list-foot', view).addEventListener('click', function (e) {
      if (e.target.closest('.load-more')) loadNextPage();
    });

    renderChips();
    loadCategories();
    loadRecommend();
    reloadList();
  }

  function renderChips() {
    var box = $('#cat-chips', view);
    if (!box) return;
    var cats = state.categories || [];
    var html = '<button class="chip' + (state.list.category_id == null ? ' active' : '') + '" data-id="" data-name="全部菜品">全部</button>';
    cats.forEach(function (c) {
      html += '<button class="chip' + (state.list.category_id === c.id ? ' active' : '') + '" data-id="' + c.id + '" data-name="' + esc(c.name) + '">' +
        esc(c.icon) + ' ' + esc(c.name) + '</button>';
    });
    box.innerHTML = html;
    var active = $('.chip.active', box);
    if (active && active.scrollIntoView) { try { active.scrollIntoView({ block: 'nearest', inline: 'center' }); } catch (e) {} }
  }

  function loadCategories() {
    if (state.categories) return;
    request('/categories').then(function (list) {
      state.categories = list;
      if (location.hash === '#/home' || location.hash === '') renderChips();
    }).catch(function () {});
  }

  function loadRecommend() {
    request('/dishes?recommend=1&page_size=4&sort=default').then(function (data) {
      var box = $('#rec-scroll', view);
      if (!box) return;
      if (!data.list.length) { $('#rec-section', view).classList.add('hidden'); return; }
      box.innerHTML = data.list.map(function (d) {
        return '<div class="rec-card" data-id="' + d.id + '">' +
          '<div class="rec-thumb">' + esc(d.emoji) + '</div>' +
          '<div class="rec-name">' + esc(d.name) + '</div>' +
          '<div class="rec-meta"><span class="price">' + money(d.price) + '</span><span class="kcal">' + d.kcal + 'kcal</span></div>' +
        '</div>';
      }).join('');
    }).catch(function () {});
  }

  function dishQuery(page) {
    var l = state.list;
    var q = ['page=' + page, 'page_size=' + l.page_size, 'sort=' + l.sort];
    if (l.category_id != null) q.push('category_id=' + l.category_id);
    if (l.keyword) q.push('keyword=' + encodeURIComponent(l.keyword));
    return '/dishes?' + q.join('&');
  }

  function reloadList() {
    state.list.page = 1;
    state.list.items = [];
    state.list.loading = true;
    request(dishQuery(1)).then(function (data) {
      state.list.loading = false;
      state.list.items = data.list;
      state.list.pages = data.pages;
      state.list.total = data.total;
      state.list.page = 1;
      paintList();
    }).catch(function (e) {
      state.list.loading = false;
      $('#dish-list', view).innerHTML = '';
      $('#list-foot', view).innerHTML = '<div class="empty"><span class="emoji">😵</span>' + esc(e.message) + '</div>';
    });
  }

  function loadNextPage() {
    if (state.list.loading || state.list.page >= state.list.pages) return;
    state.list.loading = true;
    var next = state.list.page + 1;
    request(dishQuery(next)).then(function (data) {
      state.list.loading = false;
      state.list.page = next;
      state.list.items = state.list.items.concat(data.list);
      state.list.pages = data.pages;
      paintList();
    }).catch(function (e) {
      state.list.loading = false;
      toast(e.message);
    });
  }

  function paintList() {
    var l = state.list;
    var meta = $('#list-meta', view);
    if (meta) meta.textContent = '共 ' + l.total + ' 道';
    var box = $('#dish-list', view);
    if (!box) return;
    if (!l.items.length) {
      box.innerHTML = '<div class="empty"><span class="emoji">🥲</span>没有找到相关菜品，换个关键词试试</div>';
      $('#list-foot', view).innerHTML = '';
      return;
    }
    box.innerHTML = l.items.map(function (d) {
      return '<article class="dish-card" data-id="' + d.id + '">' +
        '<div class="dish-thumb">' + esc(d.emoji) + '</div>' +
        '<div class="dish-info">' +
          '<div class="dish-name">' + esc(d.name) + (d.is_recommend ? '<span class="badge-rec">推荐</span>' : '') + '</div>' +
          '<div class="dish-desc">' + esc(d.description) + '</div>' +
          '<div class="dish-tags">' + d.tags.map(function (t) { return '<span class="tag">' + esc(t) + '</span>'; }).join('') + '</div>' +
          '<div class="dish-bottom">' +
            '<span><span class="price">' + money(d.price) + '</span><span class="kcal">' + d.kcal + ' kcal · 已售' + d.sales + '</span></span>' +
            '<button class="add-btn" data-add="' + d.id + '" type="button" aria-label="加入购物车">+</button>' +
          '</div>' +
        '</div>' +
      '</article>';
    }).join('');
    var foot = $('#list-foot', view);
    if (l.page < l.pages) {
      foot.innerHTML = '<button class="load-more" type="button">加载更多（' + l.items.length + '/' + l.total + '）</button>';
    } else {
      foot.innerHTML = '<div class="list-end">— 已经到底啦，共 ' + l.total + ' 道菜品 —</div>';
    }
  }

  // ---------------- 菜品详情 ----------------
  function renderDish(id) {
    var qty = 1;
    view.innerHTML = '<div class="empty"><span class="emoji">⏳</span>加载中…</div>';
    request('/dishes/' + id).then(function (d) {
      view.innerHTML =
        '<div class="detail-hero">' + esc(d.emoji) + '</div>' +
        '<div class="detail-body">' +
          '<h2 class="detail-name">' + esc(d.name) + '</h2>' +
          '<div class="detail-tags">' + d.tags.map(function (t) { return '<span class="tag">' + esc(t) + '</span>'; }).join('') +
            '<span class="tag">' + esc(d.category_name) + '</span></div>' +
          '<div class="detail-price-row"><span><span class="price">' + money(d.price) + '</span><span class="kcal"> / 份 · ' + d.kcal + ' kcal</span></span>' +
            '<span class="muted">已售 ' + d.sales + ' 份</span></div>' +
          '<div class="card" style="margin:12px 0 0;padding:12px 14px">' +
            '<div class="muted" style="margin-bottom:4px">菜品介绍</div>' +
            '<p class="detail-desc" style="margin:0">' + esc(d.description) + '</p>' +
          '</div>' +
          '<div class="qty-row">' +
            '<span class="muted">剩余库存 <b style="color:#15803d">' + d.stock + '</b> 份</span>' +
            '<div class="qty-stepper">' +
              '<button class="qty-btn" id="minus" type="button">−</button>' +
              '<span class="qty-num" id="qty-num">1</span>' +
              '<button class="qty-btn" id="plus" type="button">+</button>' +
            '</div>' +
          '</div>' +
        '</div>' +
        '<div class="action-bar">' +
          '<div class="total">合计<b id="detail-total">' + money(d.price) + '</b></div>' +
          '<button class="btn btn-ghost" id="add-cart" type="button">加入购物车</button>' +
          '<button class="btn btn-primary" id="buy-now" type="button">立即下单</button>' +
        '</div>';

      function paintQty() {
        $('#qty-num', view).textContent = String(qty);
        $('#detail-total', view).textContent = money(d.price * qty);
      }
      $('#minus', view).addEventListener('click', function () { if (qty > 1) { qty -= 1; paintQty(); } });
      $('#plus', view).addEventListener('click', function () { if (qty < Math.min(20, d.stock)) { qty += 1; paintQty(); } else { toast('已达可购上限'); } });
      $('#add-cart', view).addEventListener('click', function () { addToCart(d, qty); });
      $('#buy-now', view).addEventListener('click', function () {
        addToCart(d, qty);
        location.hash = '#/cart';
      });
    }).catch(function (e) {
      view.innerHTML = '<div class="empty"><span class="emoji">😵</span>' + esc(e.message) +
        '<br><button class="btn btn-ghost" type="button" onclick="location.hash=\'#/home\'">返回首页</button></div>';
    });
  }

  // ---------------- 购物车 ----------------
  function renderCart() {
    var cart = store.cart;
    if (!cart.length) {
      view.innerHTML = '<div class="empty"><span class="emoji">🛒</span>购物车还是空的<br><span class="muted">去挑几样喜欢的轻食吧</span>' +
        '<br><button class="btn btn-primary" type="button" onclick="location.hash=\'#/home\'">去点单</button></div>';
      return;
    }
    var total = cart.reduce(function (s, i) { return s + i.price * i.quantity; }, 0);
    view.innerHTML =
      '<div class="cart-list">' +
        cart.map(function (i, idx) {
          return '<div class="cart-item">' +
            '<div class="cart-emoji">' + esc(i.emoji) + '</div>' +
            '<div class="cart-info"><div class="cart-name">' + esc(i.name) + '</div>' +
              '<div class="cart-price">' + money(i.price) + '</div></div>' +
            '<div class="qty-stepper">' +
              '<button class="qty-btn" data-act="minus" data-idx="' + idx + '" type="button">−</button>' +
              '<span class="qty-num">' + i.quantity + '</span>' +
              '<button class="qty-btn" data-act="plus" data-idx="' + idx + '" type="button">+</button>' +
            '</div>' +
            '<button class="cart-remove" data-act="remove" data-idx="' + idx + '" type="button" aria-label="删除">✕</button>' +
          '</div>';
        }).join('') +
      '</div>' +
      '<div class="card">' +
        '<div class="form-row"><span class="form-label">取餐方式</span>' +
          '<div class="seg" id="pickup-seg">' +
            '<button type="button" data-pickup="自提" class="' + (state.pickup === '自提' ? 'active' : '') + '">到店自提</button>' +
            '<button type="button" data-pickup="堂食" class="' + (state.pickup === '堂食' ? 'active' : '') + '">堂食</button>' +
          '</div></div>' +
        '<div class="form-row"><span class="form-label">订单备注</span>' +
          '<input class="remark-input" id="remark-input" maxlength="100" placeholder="口味偏好、少冰等（选填）" value="' + esc(state.remark) + '"></div>' +
      '</div>' +
      '<div class="action-bar">' +
        '<div class="total">共 ' + cartCount() + ' 件<b id="cart-total">' + money(total) + '</b></div>' +
        '<button class="btn btn-primary" id="submit-order" type="button">提交订单</button>' +
      '</div>';

    $$('.cart-item [data-act]', view).forEach(function (btn) {
      btn.addEventListener('click', function () {
        var c = store.cart;
        var idx = Number(btn.dataset.idx);
        var act = btn.dataset.act;
        if (act === 'plus') c[idx].quantity = Math.min(20, c[idx].quantity + 1);
        if (act === 'minus') { if (c[idx].quantity > 1) c[idx].quantity -= 1; else c.splice(idx, 1); }
        if (act === 'remove') c.splice(idx, 1);
        store.cart = c;
        renderCart();
      });
    });
    $$('#pickup-seg button', view).forEach(function (btn) {
      btn.addEventListener('click', function () {
        state.pickup = btn.dataset.pickup;
        $$('#pickup-seg button', view).forEach(function (b) { b.classList.toggle('active', b === btn); });
      });
    });
    $('#remark-input', view).addEventListener('input', function (e) { state.remark = e.target.value; });
    $('#submit-order', view).addEventListener('click', submitOrder);
  }

  function submitOrder() {
    var cart = store.cart;
    if (!cart.length) { toast('购物车是空的'); return; }
    if (!store.token) {
      state.loginRedirect = '#/cart';
      toast('请先登录后再下单');
      location.hash = '#/login';
      return;
    }
    var btn = $('#submit-order', view);
    btn.disabled = true;
    btn.textContent = '提交中…';
    request('/orders', {
      method: 'POST',
      body: {
        items: cart.map(function (i) { return { dish_id: i.dish_id, quantity: i.quantity }; }),
        pickup_type: state.pickup,
        remark: state.remark
      }
    }).then(function (order) {
      store.cart = [];
      state.remark = '';
      toast('下单成功，请到店取餐');
      location.hash = '#/order/' + order.id;
    }).catch(function (e) {
      toast(e.message);
      if (btn) { btn.disabled = false; btn.textContent = '提交订单'; }
    });
  }

  // ---------------- 订单列表 ----------------
  function statusClass(s) {
    if (s === '待取餐') return 'status-pending';
    if (s === '已完成') return 'status-done';
    return 'status-cancel';
  }

  function renderOrders() {
    if (!store.token) {
      view.innerHTML = '<div class="empty"><span class="emoji">🔐</span>登录后查看我的订单' +
        '<br><button class="btn btn-primary" type="button" onclick="state.loginRedirect=\'#/orders\';location.hash=\'#/login\'">去登录</button></div>';
      return;
    }
    state.orders.status = '';
    state.orders.page = 1;
    state.orders.items = [];
    view.innerHTML =
      '<div class="order-tabs chips" id="order-tabs" style="padding:12px 14px 0">' +
        '<button class="chip active" data-status="">全部</button>' +
        '<button class="chip" data-status="待取餐">待取餐</button>' +
        '<button class="chip" data-status="已完成">已完成</button>' +
        '<button class="chip" data-status="已取消">已取消</button>' +
      '</div>' +
      '<div id="orders-list"></div><div id="orders-foot"></div>';

    $('#order-tabs', view).addEventListener('click', function (e) {
      var chip = e.target.closest('.chip');
      if (!chip) return;
      state.orders.status = chip.dataset.status;
      $$('.chip', $('#order-tabs', view)).forEach(function (c) { c.classList.toggle('active', c === chip); });
      loadOrders(true);
    });
    $('#orders-list', view).addEventListener('click', function (e) {
      var btn = e.target.closest('[data-oact]');
      if (!btn) return;
      handleOrderAction(Number(btn.dataset.id), btn.dataset.oact, function () { loadOrders(true); });
    });
    $('#orders-foot', view).addEventListener('click', function (e) {
      if (e.target.closest('.load-more')) loadOrders(false);
    });
    loadOrders(true);
  }

  function loadOrders(reset) {
    var o = state.orders;
    if (o.loading) return;
    if (reset) { o.page = 1; o.items = []; }
    else if (o.page >= o.pages) return;
    var next = reset ? 1 : o.page + 1;
    o.loading = true;
    var q = '/orders?page=' + next + '&page_size=' + o.page_size + (o.status ? '&status=' + encodeURIComponent(o.status) : '');
    request(q).then(function (data) {
      o.loading = false;
      o.page = next;
      o.pages = data.pages;
      o.total = data.total;
      o.items = reset ? data.list : o.items.concat(data.list);
      paintOrders();
    }).catch(function (e) {
      o.loading = false;
      var box = $('#orders-list', view);
      if (box) box.innerHTML = '<div class="empty"><span class="emoji">😵</span>' + esc(e.message) + '</div>';
    });
  }

  function orderCard(o) {
    var itemsHtml = o.items.map(function (it) {
      return '<div class="order-item"><span class="oi-emoji">' + esc(it.emoji) + '</span>' +
        '<span class="oi-name">' + esc(it.dish_name) + '</span>' +
        '<span class="oi-qty">×' + it.quantity + '</span>' +
        '<span>' + money(it.subtotal) + '</span></div>';
    }).join('');
    var actions = '<button class="mini-btn" data-oact="detail" data-id="' + o.id + '" type="button">查看详情</button>';
    if (o.status === '待取餐') {
      actions += '<button class="mini-btn" data-oact="cancel" data-id="' + o.id + '" type="button">取消订单</button>' +
        '<button class="mini-btn primary" data-oact="finish" data-id="' + o.id + '" type="button">确认取餐</button>';
    }
    return '<div class="order-card">' +
      '<div class="order-head"><span class="order-no">' + esc(o.order_no) + '</span>' +
        '<span class="status ' + statusClass(o.status) + '">' + esc(o.status) + '</span></div>' +
      '<div class="order-items">' + itemsHtml + '</div>' +
      '<div class="order-foot"><span>' + esc(o.created_at.slice(5, 16)) + ' · ' + esc(o.pickup_type) + ' · 共 ' + o.total_count + ' 份</span>' +
        '<span>合计<b>' + money(o.total_amount) + '</b></span></div>' +
      '<div class="order-actions">' + actions + '</div>' +
    '</div>';
  }

  function paintOrders() {
    var o = state.orders;
    var box = $('#orders-list', view);
    if (!box) return;
    if (!o.items.length) {
      box.innerHTML = '<div class="empty"><span class="emoji">🧾</span>暂无' + (o.status ? '「' + esc(o.status) + '」' : '') + '订单' +
        '<br><button class="btn btn-primary" type="button" onclick="location.hash=\'#/home\'">去点单</button></div>';
      $('#orders-foot', view).innerHTML = '';
      return;
    }
    box.innerHTML = o.items.map(orderCard).join('');
    if (o.page < o.pages) {
      $('#orders-foot', view).innerHTML = '<button class="load-more" type="button">加载更多（' + o.items.length + '/' + o.total + '）</button>';
    } else {
      $('#orders-foot', view).innerHTML = '<div class="list-end">— 共 ' + o.total + ' 笔订单 —</div>';
    }
  }

  function handleOrderAction(orderId, action, done) {
    if (action === 'detail') { location.hash = '#/order/' + orderId; return; }
    var path = '/orders/' + orderId + (action === 'cancel' ? '/cancel' : '/finish');
    request(path, { method: 'POST' }).then(function (o) {
      toast(o.status === '已取消' ? '订单已取消，库存已返还' : '已确认取餐');
      if (done) done();
    }).catch(function (e) {
      toast(e.message);
      if (done) done();
    });
  }

  // ---------------- 订单详情 ----------------
  function renderOrderDetail(id) {
    if (!store.token) { location.hash = '#/login'; return; }
    view.innerHTML = '<div class="empty"><span class="emoji">⏳</span>加载中…</div>';
    request('/orders/' + id).then(function (o) {
      var banner = { '待取餐': ['⏳', '等待取餐', '请凭订单号到取餐台取餐'], '已完成': ['✅', '已完成', '感谢惠顾，欢迎再次光临'], '已取消': ['🚫', '已取消', '库存已返还，可重新下单'] }[o.status] || ['🧾', o.status, ''];
      var rows = [
        ['订单编号', o.order_no], ['下单时间', o.created_at], ['取餐方式', o.pickup_type],
        ['备注', o.remark || '无'], ['菜品份数', o.total_count + ' 份']
      ];
      if (o.finished_at) rows.push(['完成时间', o.finished_at]);
      if (o.cancelled_at) rows.push(['取消时间', o.cancelled_at]);
      var itemsHtml = o.items.map(function (it) {
        return '<div class="order-item"><span class="oi-emoji">' + esc(it.emoji) + '</span>' +
          '<span class="oi-name">' + esc(it.dish_name) + ' <span class="muted">' + money(it.unit_price) + ' × ' + it.quantity + '</span></span>' +
          '<span>' + money(it.subtotal) + '</span></div>';
      }).join('');
      var actions = '';
      if (o.status === '待取餐') {
        actions = '<div class="action-bar">' +
          '<div class="total">合计<b>' + money(o.total_amount) + '</b></div>' +
          '<button class="btn btn-ghost" id="d-cancel" type="button">取消订单</button>' +
          '<button class="btn btn-primary" id="d-finish" type="button">确认取餐</button></div>';
      }
      view.innerHTML =
        '<div class="order-banner ' + (o.status === '已取消' ? 'cancel' : '') + '">' +
          '<div class="ob-icon">' + banner[0] + '</div><div><div class="ob-title">' + banner[1] + '</div><div class="ob-sub">' + banner[2] + '</div></div></div>' +
        '<div class="card">' + rows.map(function (r) { return '<div class="kv"><span>' + r[0] + '</span><span>' + esc(r[1]) + '</span></div>'; }).join('') + '</div>' +
        '<div class="card"><div class="muted" style="margin-bottom:6px">菜品明细</div>' +
          '<div class="order-items" style="margin:0">' + itemsHtml + '</div>' +
          '<div class="divider"></div>' +
          '<div class="kv"><span>合计</span><span style="color:#ea580c;font-weight:700;font-size:16px">' + money(o.total_amount) + '</span></div>' +
        '</div>' + actions;

      if (o.status === '待取餐') {
        $('#d-cancel', view).addEventListener('click', function () {
          handleOrderAction(o.id, 'cancel', function () { renderOrderDetail(o.id); });
        });
        $('#d-finish', view).addEventListener('click', function () {
          handleOrderAction(o.id, 'finish', function () { renderOrderDetail(o.id); });
        });
      }
    }).catch(function (e) {
      view.innerHTML = '<div class="empty"><span class="emoji">😵</span>' + esc(e.message) +
        '<br><button class="btn btn-ghost" type="button" onclick="location.hash=\'#/orders\'">返回订单列表</button></div>';
    });
  }

  // ---------------- 登录 / 注册 ----------------
  function renderLogin() {
    var mode = state.loginMode;
    view.innerHTML =
      '<div class="login-wrap">' +
        '<div class="login-logo">🥗</div>' +
        '<h2 class="login-title">' + (mode === 'login' ? '欢迎回来' : '注册新账号') + '</h2>' +
        '<p class="login-sub">登录后即可下单、查看订单</p>' +
        '<div class="field"><label>用户名</label><input id="login-username" type="text" autocomplete="username" placeholder="3~20 位字母、数字或下划线"></div>' +
        '<div class="field"><label>密码</label><input id="login-password" type="password" autocomplete="current-password" placeholder="6~32 位"></div>' +
        (mode === 'register' ? '<div class="field"><label>昵称</label><input id="login-nickname" type="text" placeholder="怎么称呼你（选填）"></div>' : '') +
        '<button class="btn btn-primary btn-block" id="login-submit" type="button" style="margin-top:16px">' + (mode === 'login' ? '登录' : '注册并登录') + '</button>' +
        '<p class="login-tip">' +
          (mode === 'login' ? '还没有账号？<button class="link-btn" id="to-register" type="button">注册一个</button>' : '已有账号？<button class="link-btn" id="to-login" type="button">去登录</button>') +
        '</p>' +
        '<p class="login-tip">演示账号：xiaolan / demo1234　<button class="link-btn" id="demo-fill" type="button">一键填入</button></p>' +
      '</div>';

    function submit() {
      var username = $('#login-username', view).value.trim();
      var password = $('#login-password', view).value;
      var nickname = mode === 'register' && $('#login-nickname', view) ? $('#login-nickname', view).value.trim() : '';
      if (!username || !password) { toast('请输入用户名和密码'); return; }
      var btn = $('#login-submit', view);
      btn.disabled = true;
      var p = mode === 'register'
        ? request('/auth/register', { method: 'POST', body: { username: username, password: password, nickname: nickname || username }, auth: false })
        : Promise.resolve();
      p.then(function () {
        return request('/auth/login', { method: 'POST', body: { username: username, password: password }, auth: false });
      }).then(function (data) {
        store.token = data.token;
        store.user = data.user;
        state.loginMode = 'login';
        toast('欢迎，' + data.user.nickname);
        var target = state.loginRedirect || '#/mine';
        state.loginRedirect = '';
        location.hash = target;
      }).catch(function (e) {
        toast(e.message);
        btn.disabled = false;
      });
    }

    $('#login-submit', view).addEventListener('click', submit);
    $('#login-password', view).addEventListener('keydown', function (e) { if (e.key === 'Enter') submit(); });
    if ($('#to-register', view)) $('#to-register', view).addEventListener('click', function () {
      var u = $('#login-username', view).value, pw = $('#login-password', view).value;
      state.loginMode = 'register'; renderLogin();
      $('#login-username', view).value = u; $('#login-password', view).value = pw;
    });
    if ($('#to-login', view)) $('#to-login', view).addEventListener('click', function () {
      state.loginMode = 'login'; renderLogin();
    });
    $('#demo-fill', view).addEventListener('click', function () {
      $('#login-username', view).value = 'xiaolan';
      $('#login-password', view).value = 'demo1234';
      submit();
    });
  }

  // ---------------- 我的 ----------------
  function renderMine() {
    if (!store.token) {
      view.innerHTML = '<div class="empty"><span class="emoji">👋</span>还没有登录<br>' +
        '<span class="muted">登录后查看订单与个人资料</span>' +
        '<br><button class="btn btn-primary" type="button" onclick="location.hash=\'#/login\'">去登录</button></div>';
      return;
    }
    view.innerHTML = '<div class="empty"><span class="emoji">⏳</span>加载中…</div>';
    request('/auth/profile').then(function (data) {
      var u = data.user, s = data.order_stats;
      var initial = (u.nickname || u.username || '食').slice(0, 1);
      view.innerHTML =
        '<div class="profile"><div class="avatar">' + esc(initial) + '</div>' +
          '<div><div class="profile-name">' + esc(u.nickname) + '</div>' +
          '<div class="profile-sub">@' + esc(u.username) + ' · ' + esc((u.created_at || '').slice(0, 10)) + ' 加入</div></div></div>' +
        '<div class="stat-row">' +
          '<div class="stat"><b>' + s['待取餐'] + '</b><span>待取餐</span></div>' +
          '<div class="stat"><b>' + s['已完成'] + '</b><span>已完成</span></div>' +
          '<div class="stat"><b>' + s['已取消'] + '</b><span>已取消</span></div>' +
        '</div>' +
        '<div class="menu-list">' +
          '<a class="menu-row" href="#/orders"><span>🧾</span>我的订单<span class="arrow">›</span></a>' +
          '<a class="menu-row" href="#/home"><span>🥗</span>去点单<span class="arrow">›</span></a>' +
          '<a class="menu-row" href="#/cart"><span>🛒</span>购物车<span class="arrow">›</span></a>' +
        '</div>' +
        '<div class="card" style="margin-top:12px">' +
          '<div class="kv"><span>手机号</span><span>' + esc(u.phone || '未填写') + '</span></div>' +
          '<div class="kv"><span>登录态</span><span>Bearer token（有效期 24 小时）</span></div>' +
        '</div>' +
        '<div style="padding:18px 14px 0"><button class="btn btn-ghost btn-block" id="logout-btn" type="button">退出登录</button></div>';
      $('#logout-btn', view).addEventListener('click', function () {
        store.token = '';
        store.user = null;
        toast('已退出登录');
        location.hash = '#/home';
      });
    }).catch(function (e) {
      view.innerHTML = '<div class="empty"><span class="emoji">😵</span>' + esc(e.message) + '</div>';
    });
  }

  // ---------------- 路由 ----------------
  var routes = [
    { re: /^#\/home$/, render: renderHome, tab: 'home', title: '食趣智选', sub: false },
    { re: /^#\/dish\/(\d+)$/, render: function (m) { renderDish(m[1]); }, tab: 'home', title: '菜品详情', sub: true, back: '#/home' },
    { re: /^#\/cart$/, render: renderCart, tab: 'cart', title: '购物车', sub: false },
    { re: /^#\/orders$/, render: renderOrders, tab: 'orders', title: '我的订单', sub: false },
    { re: /^#\/order\/(\d+)$/, render: function (m) { renderOrderDetail(m[1]); }, tab: 'orders', title: '订单详情', sub: true, back: '#/orders' },
    { re: /^#\/login$/, render: renderLogin, tab: '', title: '登录', sub: true, back: '#/mine' },
    { re: /^#\/mine$/, render: renderMine, tab: 'mine', title: '我的', sub: false }
  ];

  function router() {
    var hash = location.hash || '#/home';
    var matched = null;
    for (var i = 0; i < routes.length; i++) {
      var m = hash.match(routes[i].re);
      if (m) { matched = { route: routes[i], m: m }; break; }
    }
    if (!matched) { location.hash = '#/home'; return; }
    var r = matched.route;
    document.body.classList.toggle('subpage', !!r.sub);
    titleEl.textContent = r.title;
    backBtn.classList.toggle('hidden', !r.sub);
    backBtn.onclick = function () { location.hash = r.back || '#/home'; };
    $$('#tabbar .tab').forEach(function (a) { a.classList.toggle('active', a.dataset.tab === r.tab); });
    window.scrollTo(0, 0);
    updateCartBadge();
    r.render(matched.m);
  }

  // 暴露少量函数给内联 onclick
  window.state = state;
  window.location.hash = location.hash || '#/home';
  window.addEventListener('hashchange', router);
  router();
})();
