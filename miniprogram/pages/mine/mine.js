const { request } = require('../../utils/request.js');
const app = getApp();

Page({
  data: {
    loggedIn: false,
    user: null,
    stats: { '待取餐': 0, '已完成': 0, '已取消': 0 },
    initial: '食',
    joinedText: ''
  },

  onShow() {
    if (!wx.getStorageSync('sq_token')) {
      this.setData({ loggedIn: false, user: null });
      return;
    }
    request('/auth/profile').then((data) => {
      const user = data.user;
      this.setData({
        loggedIn: true,
        user,
        stats: data.order_stats,
        initial: (user.nickname || user.username || '食').slice(0, 1),
        joinedText: (user.created_at || '').slice(0, 10)
      });
    }).catch(() => {});
  },

  goLogin() { wx.navigateTo({ url: '/pages/login/login' }); },
  goOrders() { wx.switchTab({ url: '/pages/orders/orders' }); },
  goHome() { wx.switchTab({ url: '/pages/index/index' }); },
  goCart() { wx.switchTab({ url: '/pages/cart/cart' }); },

  logout() {
    app.logout();
    this.setData({ loggedIn: false, user: null });
    wx.showToast({ title: '已退出登录', icon: 'none' });
    setTimeout(() => wx.switchTab({ url: '/pages/index/index' }), 400);
  }
});
