const app = getApp()
const { get } = require('../../utils/request')

Page({
  data: {
    sceneId: 1,
    sceneName: '',
    floors: [],
    currentFloorId: 1,
    currentFloor: null,
    pois: [],
    scale: 1,
    selectedPoi: null,
    highlightedPoi: null,
    startPoint: null,
    showStartModal: false,
    showNavGuide: false,
    navGuideContent: '',
    targetFloorId: null,
    touchStartY: 0,
    touchStartX: 0,
    lastTouchDistance: null
  },

  onLoad: function (options) {
    if (options.from === 'search') {
      this.handleReturnFromSearch()
    }
    this.loadSceneData()
  },

  onShow: function () {
    if (app.globalData.selectedPoi && app.globalData.selectMode === 'start') {
      this.setData({
        startPoint: app.globalData.selectedPoi,
        showStartModal: false
      })
      app.globalData.selectMode = null
      app.globalData.selectedPoi = null
      wx.showToast({
        title: `已设置起点: ${this.data.startPoint.name}`,
        icon: 'success'
      })
    }
  },

  handleReturnFromSearch: function () {
    if (app.globalData.pendingNavigation) {
      const pending = app.globalData.pendingNavigation
      this.setData({
        highlightedPoi: pending.poi,
        targetFloorId: pending.floorId
      })
      app.globalData.pendingNavigation = null
      
      wx.showToast({
        title: `已高亮: ${pending.poi.name}`,
        icon: 'success'
      })
    }
  },

  loadSceneData: async function () {
    try {
      const sceneId = app.globalData.sceneId || this.data.sceneId
      const sceneData = await get(`/api/scenes/${sceneId}`)
      
      this.setData({
        floors: sceneData.floors || [],
        sceneId: sceneData.id,
        sceneName: sceneData.name
      })

      if (sceneData.floors && sceneData.floors.length > 0) {
        const defaultFloor = sceneData.floors.find(f => f.is_active) || sceneData.floors[0]
        this.setData({
          currentFloorId: defaultFloor.id,
          currentFloor: defaultFloor
        })
        this.loadFloorPois(defaultFloor.id)
        
        this.showStartPointModal()
      }
    } catch (error) {
      console.error('加载场景数据失败:', error)
      wx.showToast({
        title: '加载失败',
        icon: 'none'
      })
    }
  },

  showStartPointModal: function () {
    if (app.globalData.startPoint) {
      this.setData({
        startPoint: app.globalData.startPoint
      })
      return
    }
    
    wx.showModal({
      title: '设置起点',
      content: '请选择导航起点',
      confirmText: '当前位置',
      cancelText: '手动选择',
      success: (res) => {
        if (res.confirm) {
          this.setCurrentAsStart()
        } else if (res.cancel) {
          this.goToSelectStart()
        }
      }
    })
  },

  setCurrentAsStart: function () {
    const defaultStart = {
      name: this.data.sceneName + '-主入口',
      floor_id: this.data.currentFloorId,
      floor_name: this.data.currentFloor?.floor_name || '1F',
      x_coord: 10,
      y_coord: 10,
      category: 'entrance'
    }
    
    this.setData({
      startPoint: defaultStart
    })
    app.globalData.startPoint = defaultStart
    
    wx.showToast({
      title: '已设置当前位置为起点',
      icon: 'success'
    })
  },

  goToSelectStart: function () {
    app.globalData.selectMode = 'start'
    wx.switchTab({
      url: '/pages/search/index'
    })
  },

  loadFloorPois: async function (floorId) {
    try {
      const pois = await get(`/api/floors/${floorId}/pois`)
      const currentFloor = this.data.floors.find(f => f.id === floorId)
      
      this.setData({
        pois,
        currentFloor,
        currentFloorId: floorId,
        highlightedPoi: null,
        targetFloorId: null
      })
    } catch (error) {
      console.error('加载楼层POI失败:', error)
    }
  },

  switchFloor: function (e) {
    const floorId = parseInt(e.currentTarget.dataset.floorId)
    this.loadFloorPois(floorId)
  },

  goToSearch: function () {
    app.globalData.selectMode = null
    wx.switchTab({
      url: '/pages/search/index'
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

  onPoiTap: function (e) {
    const poi = e.currentTarget.dataset.poi
    const floorName = this.data.currentFloor?.floor_name || ''
    const floorId = this.data.currentFloorId || 0
    
    this.setData({
      selectedPoi: {
        ...poi,
        floor_name: floorName,
        floor_id: floorId
      }
    })
  },

  closeModal: function () {
    this.setData({
      selectedPoi: null
    })
  },

  onCardTap: function (e) {
    e.stopPropagation()
  },

  startNavigation: function () {
    const poi = this.data.selectedPoi
    
    if (poi.floor_id !== this.data.currentFloorId) {
      this.showCrossFloorAction(poi)
    } else {
      this.setData({
        highlightedPoi: poi,
        targetFloorId: this.data.currentFloorId
      })
      this.closeModal()
      wx.showToast({
        title: `已高亮: ${poi.name}`,
        icon: 'success'
      })
    }
  },

  showCrossFloorAction: function (poi) {
    wx.showActionSheet({
      itemList: [`切换到 ${poi.floor_name} 地图`, '查看文字路线指引'],
      title: `目标在 ${poi.floor_name}`,
      success: (res) => {
        if (res.tapIndex === 0) {
          this.switchToTargetFloor(poi)
        } else {
          this.showTextGuide(poi)
        }
      }
    })
  },

  switchToTargetFloor: function (poi) {
    this.closeModal()
    this.loadFloorPois(poi.floor_id)
    
    setTimeout(() => {
      this.setData({
        highlightedPoi: poi
      })
    }, 500)
    
    wx.showToast({
      title: `已切换到 ${poi.floor_name}`,
      icon: 'success'
    })
  },

  showTextGuide: function (poi) {
    this.closeModal()
    this.setData({
      showNavGuide: true,
      navGuideContent: poi.text_guide || '暂无文字指引，请使用地图导航',
      selectedPoi: poi
    })
  },

  closeNavGuide: function () {
    this.setData({
      showNavGuide: false
    })
  },

  switchToGuideFloor: function () {
    const poi = this.data.selectedPoi
    if (poi && poi.floor_id) {
      this.closeNavGuide()
      this.switchToTargetFloor(poi)
    }
  },

  switchFloorByNavGuide: function () {
    const poi = this.data.selectedPoi
    if (poi) {
      this.switchToTargetFloor(poi)
    }
  },

  goToFloorFromHighlight: function (e) {
    const poi = e.currentTarget.dataset.poi
    if (poi.floor_id !== this.data.currentFloorId) {
      this.showCrossFloorAction(poi)
    }
  },

  clearHighlight: function () {
    this.setData({
      highlightedPoi: null,
      targetFloorId: null
    })
  },

  zoomIn: function () {
    const newScale = Math.min(this.data.scale + 0.2, 3)
    this.setData({ scale: newScale })
  },

  zoomOut: function () {
    const newScale = Math.max(this.data.scale - 0.2, 0.5)
    this.setData({ scale: newScale })
  },

  onTouchStart: function (e) {
    if (e.touches.length === 2) {
      const touch1 = e.touches[0]
      const touch2 = e.touches[1]
      this.setData({
        lastTouchDistance: this.getDistance(touch1, touch2)
      })
    }
  },

  onTouchMove: function (e) {
    if (e.touches.length === 2 && this.data.lastTouchDistance) {
      const touch1 = e.touches[0]
      const touch2 = e.touches[1]
      const distance = this.getDistance(touch1, touch2)
      const delta = distance - this.data.lastTouchDistance
      
      let newScale = this.data.scale + delta * 0.002
      newScale = Math.max(0.5, Math.min(newScale, 3))
      
      this.setData({
        scale: newScale,
        lastTouchDistance: distance
      })
    }
  },

  onTouchEnd: function () {
    this.setData({
      lastTouchDistance: null
    })
  },

  getDistance: function (touch1, touch2) {
    const dx = touch1.clientX - touch2.clientX
    const dy = touch1.clientY - touch2.clientY
    return Math.sqrt(dx * dx + dy * dy)
  },

  onMapLoad: function () {
    console.log('地图加载完成')
  }
})