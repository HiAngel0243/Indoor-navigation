const app = getApp()
const { get } = require('../../utils/request')

Page({
  data: {
    keyword: '',
    searchResults: [],
    historyList: [],
    inputFocus: true,
    hotKeywords: ['星巴克', '洗手间', '电梯', 'ATM', '电影院', '餐饮', '优衣库'],
    currentFloorId: 1
  },

  onLoad: function (options) {
    this.loadHistory()
    this.setData({
      currentFloorId: app.globalData.currentFloorId || 1
    })
    
    if (options.keyword) {
      this.setData({
        keyword: options.keyword,
        inputFocus: false
      })
      this.search(options.keyword)
    }
  },

  onShow: function () {
    this.setData({
      currentFloorId: app.globalData.currentFloorId || 1
    })
  },

  loadHistory: function () {
    try {
      const history = wx.getStorageSync('searchHistory') || []
      this.setData({
        historyList: history.slice(0, 10)
      })
    } catch (error) {
      console.error('加载搜索历史失败:', error)
    }
  },

  saveHistory: function (keyword) {
    try {
      let history = wx.getStorageSync('searchHistory') || []
      history = history.filter(k => k !== keyword)
      history.unshift(keyword)
      history = history.slice(0, 10)
      wx.setStorageSync('searchHistory', history)
      this.setData({
        historyList: history
      })
    } catch (error) {
      console.error('保存搜索历史失败:', error)
    }
  },

  onInput: function (e) {
    const keyword = e.detail.value
    this.setData({
      keyword
    })
    
    if (keyword.trim()) {
      this.debounceSearch(keyword)
    } else {
      this.setData({
        searchResults: []
      })
    }
  },

  debounceTimer: null,
  
  debounceSearch: function (keyword) {
    if (this.debounceTimer) {
      clearTimeout(this.debounceTimer)
    }
    
    this.debounceTimer = setTimeout(() => {
      this.search(keyword)
    }, 300)
  },

  onSearch: async function () {
    const keyword = this.data.keyword.trim()
    if (!keyword) {
      return
    }
    await this.search(keyword)
  },

  search: async function (keyword) {
    try {
      const sceneId = app.globalData.sceneId || 1
      const results = await get(`/api/scenes/${sceneId}/search`, { keyword })
      
      this.setData({
        searchResults: results
      })

      if (keyword.trim()) {
        this.saveHistory(keyword)
      }
    } catch (error) {
      console.error('搜索失败:', error)
      wx.showToast({
        title: '搜索失败',
        icon: 'none'
      })
    }
  },

  searchByHistory: function (e) {
    const keyword = e.currentTarget.dataset.keyword
    this.setData({
      keyword,
      inputFocus: false
    })
    this.search(keyword)
  },

  searchByHot: function (e) {
    const keyword = e.currentTarget.dataset.keyword
    this.setData({
      keyword,
      inputFocus: false
    })
    this.search(keyword)
  },

  selectResult: function (e) {
    const poi = e.currentTarget.dataset.poi
    const currentFloorId = this.data.currentFloorId
    
    if (poi.floor_id !== currentFloorId) {
      this.showCrossFloorActionSheet(poi)
    } else {
      this.navigateToPoi(poi)
    }
  },

  showCrossFloorActionSheet: function (poi) {
    wx.showActionSheet({
      itemList: [`切换到 ${poi.floor_name} 地图`, '查看文字路线指引'],
      title: `目标在 ${poi.floor_name}`,
      success: (res) => {
        if (res.tapIndex === 0) {
          this.navigateToPoi(poi)
        } else {
          this.showTextGuide(poi)
        }
      }
    })
  },

  navigateToPoi: function (poi) {
    app.globalData.currentFloorId = poi.floor_id
    app.globalData.selectedPoi = poi
    
    wx.showToast({
      title: `已选择: ${poi.name}`,
      icon: 'success'
    })

    setTimeout(() => {
      wx.switchTab({
        url: '/pages/map/index'
      })
    }, 1500)
  },

  showTextGuide: function (poi) {
    app.globalData.selectedPoi = poi
    
    const content = poi.text_guide || '暂无文字指引'
    
    wx.showModal({
      title: `${poi.name} - 文字导航`,
      content: content,
      confirmText: '切换楼层',
      cancelText: '关闭',
      success: (res) => {
        if (res.confirm) {
          this.navigateToPoi(poi)
        }
      }
    })
  },

  viewTextGuide: function (e) {
    const poi = e.currentTarget.dataset.poi
    this.showTextGuide(poi)
  },

  clearHistory: function () {
    try {
      wx.removeStorageSync('searchHistory')
      this.setData({
        historyList: []
      })
      wx.showToast({
        title: '已清空',
        icon: 'success'
      })
    } catch (error) {
      console.error('清空历史失败:', error)
    }
  },

  goBack: function () {
    wx.switchTab({
      url: '/pages/map/index'
    })
  },

  getPoiClass: function (category) {
    const categoryMap = {
      'entrance': 'entrance',
      'toilet': 'toilet',
      '厕所': 'toilet',
      'elevator': 'elevator',
      '电梯': 'elevator',
      'food': 'food',
      '餐饮': 'food',
      'atm': 'atm'
    }
    return categoryMap[category] || 'other'
  },

  getPoiIcon: function (category) {
    const iconMap = {
      'entrance': '🚪',
      'toilet': '🚽',
      '厕所': '🚽',
      'elevator': '🛗',
      '电梯': '🛗',
      'food': '🍔',
      '餐饮': '🍔',
      'atm': '🏧',
      '娱乐': '🎬',
      '服装': '👔'
    }
    return iconMap[category] || '📍'
  }
})