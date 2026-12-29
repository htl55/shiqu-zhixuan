const { request, money } = require('../../utils/request.js');
const app = getApp();

function decorate(d) {
  return Object.assign({}, d, { priceText: money(d.price) });
}

Page({
  data: {
    categories: [],
    categoryId: 0,
    keyword: '',
    recommend: [],
    dishes: [],
    page: 0,
    pages: 0,
    total: 0,
    loading: false,
    listTitle: '全部菜品'
  },

  onLoad() {
    this.loadCategories();
    this.loadRecommend();
    this.reload();
  },

  onShow() {
    app.updateCartBadge();
  },

  onPullDownRefresh() {
    this.reload().then(() => wx.stopPullDownRefresh());
  },

  onReachBottom() {
    this.loadMore();
  },

  loadCategories() {
    request('/categories').then((list) => this.setData({ categories: list })).catch(() => {});
  },

  loadRecommend() {
    request('/dishes?recommend=1&page_size=4&sort=default').then((res) => {
      this.setData({ recommend: res.list.map(decorate) });
    }).catch(() => {});
  },

  query(page) {
    const d = this.data;
    let q = `/dishes?page=${page}&page_size=6&sort=default`;
    if (d.categoryId > 0) q += `&category_id=${d.categoryId}`;
    if (d.keyword) q += `&keyword=${encodeURIComponent(d.keyword)}`;
    return q;
  },

  fetchPage(page, reset) {
    if (this._loading) return Promise.resolve();
    this._loading = true;
    this.setData({ loading: true });
    return request(this.query(page)).then((res) => {
      const items = res.list.map(decorate);
      this._loading = false;
      this.setData({
        dishes: reset ? items : this.data.dishes.concat(items),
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

  onCategoryTap(e) {
    const id = Number(e.currentTarget.dataset.id || 0);
    const name = e.currentTarget.dataset.name || '全部菜品';
    this.setData({ categoryId: id, listTitle: name });
    this.reload();
  },

  onKeywordInput(e) {
    const keyword = e.detail.value;
    this.setData({ keyword });
    clearTimeout(this._timer);
    this._timer = setTimeout(() => this.reload(), 350);
  },

  onSearch() {
    clearTimeout(this._timer);
    this.reload();
  },

  clearKeyword() {
    clearTimeout(this._timer);
    this.setData({ keyword: '' });
    this.reload();
  },

  goDetail(e) {
    wx.navigateTo({ url: '/pages/detail/detail?id=' + e.currentTarget.dataset.id });
  },

  addCart(e) {
    const id = Number(e.currentTarget.dataset.id);
    const dish = this.data.dishes.find((d) => d.id === id) || this.data.recommend.find((d) => d.id === id);
    if (!dish) return;
    app.addToCart(dish, 1);
    wx.showToast({ title: '已加入购物车', icon: 'none' });
  }
});
