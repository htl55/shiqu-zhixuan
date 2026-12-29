const { request, money } = require('../../utils/request.js');
const app = getApp();

Page({
  data: {
    cart: [],
    count: 0,
    totalText: '¥0.00',
    pickup: '自提',
    remark: '',
    submitting: false
  },

  onShow() {
    this.refresh();
  },

  refresh() {
    const cart = app.getCart().map((i) => Object.assign({}, i, { priceText: money(i.price) }));
    const count = cart.reduce((s, i) => s + i.quantity, 0);
    const total = cart.reduce((s, i) => s + i.price * i.quantity, 0);
    this.setData({ cart, count, totalText: money(total) });
    app.updateCartBadge();
  },

  inc(e) {
    const idx = Number(e.currentTarget.dataset.idx);
    const cart = app.getCart();
    cart[idx].quantity = Math.min(20, cart[idx].quantity + 1);
    app.saveCart(cart);
    this.refresh();
  },

  dec(e) {
    const idx = Number(e.currentTarget.dataset.idx);
    const cart = app.getCart();
    if (cart[idx].quantity > 1) cart[idx].quantity -= 1;
    else cart.splice(idx, 1);
    app.saveCart(cart);
    this.refresh();
  },

  remove(e) {
    const idx = Number(e.currentTarget.dataset.idx);
    const cart = app.getCart();
    cart.splice(idx, 1);
    app.saveCart(cart);
    this.refresh();
  },

  setPickup(e) {
    this.setData({ pickup: e.currentTarget.dataset.val });
  },

  onRemark(e) {
    this.setData({ remark: e.detail.value });
  },

  goHome() {
    wx.switchTab({ url: '/pages/index/index' });
  },

  submit() {
    if (this.data.submitting) return;
    const cart = app.getCart();
    if (!cart.length) {
      wx.showToast({ title: '购物车是空的', icon: 'none' });
      return;
    }
    if (!wx.getStorageSync('sq_token')) {
      wx.showToast({ title: '请先登录后再下单', icon: 'none' });
      setTimeout(() => wx.navigateTo({ url: '/pages/login/login' }), 350);
      return;
    }
    this.setData({ submitting: true });
    request('/orders', {
      method: 'POST',
      data: {
        items: cart.map((i) => ({ dish_id: i.dish_id, quantity: i.quantity })),
        pickup_type: this.data.pickup,
        remark: this.data.remark
      }
    }).then((order) => {
      app.saveCart([]);
      this.setData({ submitting: false, remark: '' });
      wx.showToast({ title: '下单成功', icon: 'success' });
      setTimeout(() => {
        wx.navigateTo({ url: '/pages/order-detail/order-detail?id=' + order.id });
      }, 500);
    }).catch(() => {
      this.setData({ submitting: false });
    });
  }
});
