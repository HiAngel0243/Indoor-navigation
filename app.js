App({
  globalData: {
    apiBaseUrl: 'http://localhost:8003',
    sceneId: 1,
    currentFloorId: 1,
    selectedPoi: null
  },

  onLaunch: function () {
    console.log('App Launch')
  },

  onShow: function () {
    console.log('App Show')
  },

  onHide: function () {
    console.log('App Hide')
  }
})