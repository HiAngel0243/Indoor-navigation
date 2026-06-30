const { API_BASE_URL } = require('../../utils/config.js');

Page({
  data: {
    name: '',
    time: 0,
    locationDesc: '1F 走廊',
    currentX: 0,
    currentY: 0,
    currentType: '',
    currentFloor: 1,
    startPointName: '',
    startX: 0,
    startY: 0,
    searchKeyword: '',
    targetX: -1,
    targetY: -1,
    nearestLocation: null,
    selectedMarker: '',
    history: []
  },

  typeList: [
    { label: '全部', value: '' },
    { label: '厕所', value: 'toilet' },
    { label: '餐饮', value: 'shop' },
    { label: '入口', value: 'entrance' }
  ],

  onLoad: function () {
    this.loadHistory();
    this.refreshLocation();
  },

  loadHistory: function () {
    try {
      const history = wx.getStorageSync('history');
      this.setData({
        history: history || []
      });
    } catch (e) {
      console.error('读取历史记录失败:', e);
      this.setData({ history: [] });
    }
  },

  saveHistory: function (locationName) {
    try {
      let history = this.data.history || [];
      
      const index = history.indexOf(locationName);
      if (index > -1) {
        history.splice(index, 1);
      }
      
      history.unshift(locationName);
      
      if (history.length > 5) {
        history = history.slice(0, 5);
      }
      
      this.setData({ history });
      wx.setStorageSync('history', history);
    } catch (e) {
      console.error('保存历史记录失败:', e);
    }
  },

  refreshLocation: function () {
    const myX = Math.random() * 100;
    const myY = Math.random() * 100;

    this.setData({
      currentX: myX.toFixed(1),
      currentY: myY.toFixed(1)
    });

    const data = {
      my_x: myX,
      my_y: myY,
      my_floor: this.data.currentFloor
    };

    if (this.data.currentType) {
      data.type = this.data.currentType;
    }

    wx.request({
      url: `${API_BASE_URL}/nearest`,
      method: 'GET',
      data: data,
      success: (res) => {
        if (res.data && res.data.found_in_other_floor) {
          const nearest = res.data.nearest_location;
          const targetFloor = res.data.target_floor;
          const typeName = this.getTypeName(this.data.currentType);
          
          wx.showModal({
            title: '温馨提示',
            content: `该楼层没有${typeName}，但在 ${targetFloor} 发现了最近的地点，是否切换查看？`,
            success: (modalRes) => {
              if (modalRes.confirm) {
                const floorNum = parseInt(targetFloor);
                this.setData({
                  currentFloor: floorNum,
                  locationDesc: `${targetFloor} 走廊`,
                  name: nearest.name,
                  time: nearest.walking_time
                });
                this.saveHistory(nearest.name);
              }
            }
          });
        } else if (res.data && res.data.nearest_location) {
          const nearest = res.data.nearest_location;
          this.setData({
            name: nearest.name,
            time: nearest.walking_time,
            targetX: nearest.x,
            targetY: nearest.y,
            nearestLocation: nearest
          });
          
          this.saveHistory(nearest.name);
        } else if (res.data && res.data.message) {
          this.setData({
            name: res.data.message,
            time: 0
          });
        }
      },
      fail: (err) => {
        console.error('请求失败:', err);
        this.setData({
          name: '请求失败',
          time: 0
        });
      }
    });
  },

  getTypeName: function (type) {
    const typeMap = {
      'toilet': '厕所',
      'shop': '餐饮',
      'entrance': '入口'
    };
    return typeMap[type] || '该类型';
  },

  onStartPointTap: function () {
    wx.showActionSheet({
      itemList: ['📍 扫码定位（模拟）', '📝 手动选择附近地标'],
      success: (res) => {
        if (res.tapIndex === 0) {
          // 扫码定位 - 模拟主入口坐标
          this.setData({
            startPointName: '主入口',
            startX: 0,
            startY: 0
          });
          wx.showToast({
            title: '已设置为主入口',
            icon: 'success'
          });
        } else {
          // 手动选择附近地标
          this.fetchNearbyLandmarks();
        }
      }
    });
  },

  fetchNearbyLandmarks: function () {
    wx.request({
      url: `${API_BASE_URL}/nearby-landmarks`,
      method: 'GET',
      data: { x: 50, y: 50 },
      success: (res) => {
        if (res.data && res.data.landmarks && res.data.landmarks.length > 0) {
          const landmarks = res.data.landmarks;
          const itemList = landmarks.map(l => `${l.name} (${l.floor})`);
          
          wx.showActionSheet({
            itemList: itemList,
            success: (res) => {
              const selected = landmarks[res.tapIndex];
              this.setData({
                startPointName: selected.name,
                startX: selected.x,
                startY: selected.y
              });
              wx.showToast({
                title: `已设置为${selected.name}`,
                icon: 'success'
              });
            }
          });
        } else {
          wx.showToast({
            title: '暂无可选地标',
            icon: 'none'
          });
        }
      },
      fail: (err) => {
        console.error('获取地标失败:', err);
        wx.showToast({
          title: '获取地标失败',
          icon: 'none'
        });
      }
    });
  },

  onSearchInput: function (e) {
    this.setData({
      searchKeyword: e.detail.value
    });
  },

  onSearchConfirm: function () {
    const keyword = this.data.searchKeyword.trim();
    if (!keyword) {
      wx.showToast({
        title: '请输入搜索关键词',
        icon: 'none'
      });
      return;
    }

    const myX = this.data.startX || 50;
    const myY = this.data.startY || 50;

    wx.request({
      url: `${API_BASE_URL}/nearest`,
      method: 'GET',
      data: {
        my_x: myX,
        my_y: myY,
        my_floor: this.data.currentFloor,
        keyword: keyword
      },
      success: (res) => {
        if (res.data && res.data.found_in_other_floor) {
          const nearest = res.data.nearest_location;
          const targetFloor = res.data.target_floor;
          
          wx.showModal({
            title: '温馨提示',
            content: `该楼层没有"${keyword}"，但在 ${targetFloor} 发现了最近的地点，是否切换查看？`,
            success: (modalRes) => {
              if (modalRes.confirm) {
                const floorNum = parseInt(targetFloor);
                this.setData({
                  currentFloor: floorNum,
                  locationDesc: `${targetFloor} 走廊`,
                  name: nearest.name,
                  time: nearest.walking_time
                });
                this.saveHistory(nearest.name);
              }
            }
          });
        } else if (res.data && res.data.nearest_location) {
          const nearest = res.data.nearest_location;
          this.setData({
            name: nearest.name,
            time: nearest.walking_time
          });
          this.saveHistory(nearest.name);
        } else if (res.data && res.data.message) {
          this.setData({
            name: res.data.message,
            time: 0
          });
        }
      },
      fail: (err) => {
        console.error('搜索失败:', err);
        wx.showToast({
          title: '搜索失败',
          icon: 'none'
        });
      }
    });
  },

  onRefresh: function () {
    this.refreshLocation();
  },

  onTypeChange: function (e) {
    const type = e.currentTarget.dataset.type;
    this.setData({
      currentType: type
    });
    this.refreshLocation();
  },

  onHistoryClick: function (e) {
    const name = e.currentTarget.dataset.name;
    this.setData({
      name: name,
      time: '--'
    });
    this.saveHistory(name);
  },

  onMarkerTap: function (e) {
    const type = e.currentTarget.dataset.type;
    this.setData({
      selectedMarker: type
    });
    
    if (type === 'target' && this.data.nearestLocation) {
      this.setData({
        name: this.data.nearestLocation.name,
        time: this.data.nearestLocation.walking_time
      });
    }
  },

  onCardTap: function () {
    this.setData({
      selectedMarker: ''
    });
  },

  onMapError: function (e) {
    console.error('地图图片加载失败:', e);
  }
});