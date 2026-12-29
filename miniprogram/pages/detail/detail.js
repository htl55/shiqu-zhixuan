const { request, money } = require('../../utils/request.js');
const app = getApp();

Page({
  data: {
    dish: null,
    qty: 1,
    totalText: '¥0.00',
    notFound: false
  },

  onLoad(options) {
    this.dishId = Number(options.id || 0);
    this.load();
  },

  load() {
    request('/dishes/' + this.dishId).then((d) => {
      this.setData({
        dish: Object.assign({}, d, { priceText: money(d.price) }),
        qty: 1,
        totalText: money(d.price),
        notFound: false
      });
    }).catch(() => this.setData({ notFound: true }));
  },

  minus() {
    if (this.data.qty > 1) this.setQty(this.data.qty - 1);
  },

  plus() {
    const max = Math.min(20, this.data.dish.stock);
    if (this.data.qty >= max) {
      wx.showToast({ title: '已达可购上限', icon: 'none' });
      return;
    }
    this.setQty(this.data.qty + 1);
  },

  setQty(qty) {
    this.setData({ qty, totalText: money(this.data.dish.price * qty) });
  },

  addCart() {
    app.addToCart(this.data.dish, this.data.qty);
    wx.showToast({ title: '已加入购物车', icon: 'none' });
  },

  buyNow() {
    app.addToCart(this.data.dish, this.data.qty);
    wx.switchTab({ url: '/pages/cart/cart' });
  },

  goHome() {
    wx.switchTab({ url: '/pages/index/index' });
  }
});
