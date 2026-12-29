const { request, money } = require('../../utils/request.js');

const BANNERS = {
  '待取餐': { icon: '⏳', title: '等待取餐', sub: '请凭订单号到取餐台取餐', cls: '' },
  '已完成': { icon: '✅', title: '已完成', sub: '感谢惠顾，欢迎再次光临', cls: '' },
  '已取消': { icon: '🚫', title: '已取消', sub: '库存已返还，可重新下单', cls: 'cancel' }
};

Page({
  data: {
    order: null,
    banner: BANNERS['待取餐'],
    rows: [],
    items: [],
    notFound: false
  },

  onLoad(options) {
    this.orderId = Number(options.id || 0);
    this.load();
  },

  load() {
    if (!wx.getStorageSync('sq_token')) {
      wx.navigateTo({ url: '/pages/login/login' });
      return;
    }
    request('/orders/' + this.orderId).then((o) => {
      const rows = [
        { k: '订单编号', v: o.order_no },
        { k: '下单时间', v: o.created_at },
        { k: '取餐方式', v: o.pickup_type },
        { k: '备注', v: o.remark || '无' },
        { k: '菜品份数', v: o.total_count + ' 份' }
      ];
      if (o.finished_at) rows.push({ k: '完成时间', v: o.finished_at });
      if (o.cancelled_at) rows.push({ k: '取消时间', v: o.cancelled_at });
      const items = o.items.map((it) => Object.assign({}, it, {
        unitText: money(it.unit_price),
        subtotalText: money(it.subtotal)
      }));
      this.setData({
        order: Object.assign({}, o, { totalText: money(o.total_amount) }),
        banner: BANNERS[o.status] || { icon: '🧾', title: o.status, sub: '', cls: '' },
        rows,
        items,
        notFound: false
      });
      wx.setNavigationBarTitle({ title: '订单详情 · ' + o.status });
    }).catch(() => this.setData({ notFound: true }));
  },

  cancel() {
    request(`/orders/${this.orderId}/cancel`, { method: 'POST' }).then(() => {
      wx.showToast({ title: '订单已取消', icon: 'none' });
      this.load();
    }).catch(() => {});
  },

  finish() {
    request(`/orders/${this.orderId}/finish`, { method: 'POST' }).then(() => {
      wx.showToast({ title: '已确认取餐', icon: 'success' });
      this.load();
    }).catch(() => {});
  },

  goOrders() {
    wx.switchTab({ url: '/pages/orders/orders' });
  }
});
