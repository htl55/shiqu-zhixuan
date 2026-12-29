// app.js — 全局配置与购物车/登录态管理
App({
  globalData: {
    baseUrl: 'http://127.0.0.1:5000',
    token: '',
    user: null
  },

  onLaunch() {
    this.globalData.token = wx.getStorageSync('sq_token') || '';
    this.globalData.user = wx.getStorageSync('sq_user') || null;
  },

  // ---------------- 购物车 ----------------
  getCart() {
    return wx.getStorageSync('sq_cart') || [];
  },

  saveCart(cart) {
    wx.setStorageSync('sq_cart', cart);
    this.updateCartBadge();
  },

  addToCart(dish, qty = 1) {
    const cart = this.getCart();
    const row = cart.find((i) => i.dish_id === dish.id);
    if (row) {
      row.quantity = Math.min(20, row.quantity + qty);
    } else {
      cart.push({ dish_id: dish.id, name: dish.name, price: dish.price, emoji: dish.emoji, quantity: qty });
    }
    this.saveCart(cart);
  },

  cartCount() {
    return this.getCart().reduce((sum, i) => sum + i.quantity, 0);
  },

  updateCartBadge() {
    const count = this.cartCount();
    if (count > 0) {
      wx.setTabBarBadge({ index: 1, text: String(Math.min(count, 99)), fail() {} });
    } else {
      wx.removeTabBarBadge({ index: 1, fail() {} });
    }
  },

  // ---------------- 登录态 ----------------
  setLogin(token, user) {
    this.globalData.token = token;
    this.globalData.user = user;
    wx.setStorageSync('sq_token', token);
    wx.setStorageSync('sq_user', user);
  },

  logout() {
    this.globalData.token = '';
    this.globalData.user = null;
    wx.removeStorageSync('sq_token');
    wx.removeStorageSync('sq_user');
  }
});
