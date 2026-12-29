// utils/request.js — wx.request 封装：统一 baseUrl、token 请求头、业务码判断与 401 跳登录
const config = require('../config.js');

function request(path, options = {}) {
  const { method = 'GET', data, auth = true } = options;
  return new Promise((resolve, reject) => {
    const header = { 'content-type': 'application/json' };
    const token = wx.getStorageSync('sq_token');
    if (auth && token) header.Authorization = 'Bearer ' + token;

    wx.request({
      url: config.baseUrl + '/api' + path,
      method,
      data,
      header,
      timeout: 8000,
      success(res) {
        const payload = res.data || {};
        if (payload.code === 0) {
          resolve(payload.data);
          return;
        }
        if (payload.code === 40101 || payload.code === 40102) {
          wx.removeStorageSync('sq_token');
          wx.removeStorageSync('sq_user');
          const app = getApp();
          app.globalData.token = '';
          app.globalData.user = null;
          wx.showToast({ title: '请先登录', icon: 'none' });
          const pages = getCurrentPages();
          const current = pages[pages.length - 1];
          if (!current || current.route !== 'pages/login/login') {
            setTimeout(() => wx.navigateTo({ url: '/pages/login/login' }), 400);
          }
        } else {
          wx.showToast({ title: payload.message || '请求失败', icon: 'none' });
        }
        reject(new Error(payload.message || '请求失败'));
      },
      fail() {
        wx.showToast({ title: '网络异常，请确认后端服务已启动', icon: 'none' });
        reject(new Error('网络异常'));
      }
    });
  });
}

function money(n) {
  return '¥' + Number(n || 0).toFixed(2);
}

module.exports = { request, money };
