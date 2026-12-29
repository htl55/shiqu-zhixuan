const { request } = require('../../utils/request.js');
const app = getApp();

Page({
  data: {
    mode: 'login',
    username: '',
    password: '',
    nickname: '',
    submitting: false
  },

  onUsername(e) { this.setData({ username: e.detail.value }); },
  onPassword(e) { this.setData({ password: e.detail.value }); },
  onNickname(e) { this.setData({ nickname: e.detail.value }); },

  switchMode() {
    this.setData({ mode: this.data.mode === 'login' ? 'register' : 'login' });
  },

  demoFill() {
    this.setData({ username: 'xiaolan', password: 'demo1234' }, () => this.submit());
  },

  submit() {
    if (this.data.submitting) return;
    const { mode, username, password, nickname } = this.data;
    if (!username || !password) {
      wx.showToast({ title: '请输入用户名和密码', icon: 'none' });
      return;
    }
    this.setData({ submitting: true });
    const before = mode === 'register'
      ? request('/auth/register', {
          method: 'POST',
          auth: false,
          data: { username, password, nickname: nickname || username }
        })
      : Promise.resolve();

    before.then(() => request('/auth/login', {
      method: 'POST',
      auth: false,
      data: { username, password }
    })).then((data) => {
      app.setLogin(data.token, data.user);
      this.setData({ submitting: false, password: '' });
      wx.showToast({ title: '欢迎，' + data.user.nickname, icon: 'success' });
      setTimeout(() => {
        const pages = getCurrentPages();
        if (pages.length > 1) wx.navigateBack();
        else wx.switchTab({ url: '/pages/index/index' });
      }, 600);
    }).catch(() => {
      this.setData({ submitting: false });
    });
  }
});
