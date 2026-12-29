const { request, money } = require('../../utils/request.js');

const STATUS_LIST = ['', '待取餐', '已完成', '已取消'];

function statusClass(s) {
  if (s === '待取餐') return 'status-pending';
  if (s === '已完成') return 'status-done';
  return 'status-cancel';
}

function decorate(o) {
  return Object.assign({}, o, {
    statusClass: statusClass(o.status),
    createdText: (o.created_at || '').slice(5, 16),
    totalText: money(o.total_amount),
    items: o.items.map((it) => Object.assign({}, it, { subtotalText: money(it.subtotal) }))
  });
}

Page({
  data: {
    loggedIn: false,
    statuses: STATUS_LIST,
    status: '',
    orders: [],
    page: 0,
    pages: 0,
    total: 0,
    loading: false
  },

  onShow() {
    const loggedIn = !!wx.getStorageSync('sq_token');
    this.setData({ loggedIn });
    if (loggedIn) this.reload();
  },

  onPullDownRefresh() {
    if (!this.data.loggedIn) { wx.stopPullDownRefresh(); return; }
    this.reload().then(() => wx.stopPullDownRefresh());
  },

  onReachBottom() {
    this.loadMore();
  },

  statusLabel(s) {
    return s || '全部';
  },

  fetchPage(page, reset) {
    if (this._loading) return Promise.resolve();
    this._loading = true;
    this.setData({ loading: true });
    let q = `/orders?page=${page}&page_size=5`;
    if (this.data.status) q += '&status=' + encodeURIComponent(this.data.status);
    return request(q).then((res) => {
      const items = res.list.map(decorate);
      this._loading = false;
      this.setData({
        orders: reset ? items : this.data.orders.concat(items),
        page: res.page,
        pages: res.pages,
        total: res.total,
        loading: false
      });
    }).catch(() => {
      this._loading = false;
      this.setData({ loading: false });
    });
  },

  reload() {
    return this.fetchPage(1, true);
  },

  loadMore() {
    if (this._loading || this.data.page >= this.data.pages) return;
    this.fetchPage(this.data.page + 1, false);
  },

  onTab(e) {
    this.setData({ status: e.currentTarget.dataset.status || '' });
    this.reload();
  },

  goLogin() {
    wx.navigateTo({ url: '/pages/login/login' });
  },

  goHome() {
    wx.switchTab({ url: '/pages/index/index' });
  },

  goDetail(e) {
    wx.navigateTo({ url: '/pages/order-detail/order-detail?id=' + e.currentTarget.dataset.id });
  },

  cancel(e) {
    const id = e.currentTarget.dataset.id;
    request(`/orders/${id}/cancel`, { method: 'POST' }).then(() => {
      wx.showToast({ title: '订单已取消', icon: 'none' });
      this.reload();
    }).catch(() => {});
  },

  finish(e) {
    const id = e.currentTarget.dataset.id;
    request(`/orders/${id}/finish`, { method: 'POST' }).then(() => {
      wx.showToast({ title: '已确认取餐', icon: 'success' });
      this.reload();
    }).catch(() => {});
  }
});
