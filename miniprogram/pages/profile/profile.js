/**
 * 个人中心页面
 */
Page({
  data: {
    userInfo: null,
    stats: null,
    loading: true
  },

  onLoad() {
    this.loadUserInfo();
    this.loadStats();
  },

  onShow() {
    // 每次显示时刷新用户信息
    if (!this.data.loading) {
      this.loadStats();
    }
  },

  /**
   * 加载用户信息
   */
  loadUserInfo() {
    const userInfo = getApp().globalData.userInfo || wx.getStorageSync('userInfo');
    if (userInfo) {
      this.setData({ userInfo });
    }
  },

  /**
   * 加载统计数据
   */
  loadStats() {
    const userId = getApp().globalData.userInfo?.id || 1;

    getApp().request(`/user/${userId}/stats`, {
      success: (data) => {
        this.setData({
          stats: data,
          loading: false
        });
      },
      fail: () => {
        this.setData({ loading: false });
      }
    });
  },

  /**
   * 编辑昵称
   */
  onEditNickname() {
    const userInfo = this.data.userInfo;
    if (!userInfo) return;

    wx.showModal({
      title: '修改昵称',
      editable: true,
      placeholderText: userInfo.nickname || '',
      success: (res) => {
        if (res.confirm && res.content) {
          this.updateProfile({ nickname: res.content });
        }
      }
    });
  },

  /**
   * 更新用户资料
   */
  updateProfile(data) {
    wx.showLoading({ title: '更新中...' });

    getApp().request('/user/profile', {
      method: 'PUT',
      data,
      success: (res) => {
        wx.hideLoading();
        wx.showToast({
          title: '更新成功',
          icon: 'success'
        });
        // 更新本地存储
        wx.setStorageSync('userInfo', res);
        getApp().globalData.userInfo = res;
        this.setData({ userInfo: res });
      },
      fail: () => {
        wx.hideLoading();
        wx.showToast({
          title: '更新失败',
          icon: 'none'
        });
      }
    });
  },

  /**
   * 菜单项点击
   */
  onMenuTap(e) {
    const action = e.currentTarget.dataset.action;

    switch (action) {
      case 'videos':
        wx.switchTab({
          url: '/pages/history/history'
        });
        break;

      case 'training':
        wx.navigateTo({
          url: '/pages/training/training'
        });
        break;

      case 'settings':
        wx.showToast({
          title: '功能开发中',
          icon: 'none'
        });
        break;

      case 'about':
        this.showAbout();
        break;

      case 'help':
        this.showHelp();
        break;
    }
  },

  /**
   * 关于
   */
  showAbout() {
    wx.showModal({
      title: '关于',
      content: '羽毛球视频分析系统\n\n基于MediaPipe Pose技术的专业技术诊断平台\n\n版本：1.0.0',
      showCancel: false
    });
  },

  /**
   * 帮助
   */
  showHelp() {
    wx.showModal({
      title: '使用帮助',
      content: '1. 点击"上传"录制或选择视频\n2. 等待AI分析完成\n3. 查看详细的分析报告和训练建议\n4. 根据建议进行针对性训练',
      showCancel: false
    });
  },

  /**
   * 清除缓存
   */
  onClearCache() {
    wx.showModal({
      title: '清除缓存',
      content: '确定要清除本地缓存吗？',
      success: (res) => {
        if (res.confirm) {
          try {
            wx.clearStorageSync();
            wx.showToast({
              title: '缓存已清除',
              icon: 'success'
            });
          } catch (e) {
            wx.showToast({
              title: '清除失败',
              icon: 'none'
            });
          }
        }
      }
    });
  },

  /**
   * 退出登录
   */
  onLogout() {
    wx.showModal({
      title: '退出登录',
      content: '确定要退出登录吗？',
      success: (res) => {
        if (res.confirm) {
          wx.clearStorageSync();
          getApp().globalData.userInfo = null;
          getApp().globalData.openid = null;
          getApp().globalData.token = null;

          wx.showToast({
            title: '已退出',
            icon: 'success'
          });

          setTimeout(() => {
            wx.reLaunch({
              url: '/pages/index/index'
            });
          }, 1500);
        }
      }
    });
  }
});
