/**
 * 首页
 */
Page({
  data: {
    userInfo: null,
    latestVideo: null,
    quickActions: [
      {
        icon: '📹',
        title: '上传视频',
        desc: '分析你的技术动作',
        url: '/pages/upload/upload'
      },
      {
        icon: '📊',
        title: '查看报告',
        desc: '了解技术分析结果',
        url: '/pages/history/history'
      },
      {
        icon: '💪',
        title: '训练计划',
        desc: '个性化训练建议',
        url: '/pages/training/training'
      },
      {
        icon: '📈',
        title: '进步追踪',
        desc: '查看技术提升',
        url: '/pages/history/history'
      }
    ],
    tips: [
      '保持良好的准备姿势，随时应对来球',
      '注意转腰带动挥拍，不要只用手臂发力',
      '挥拍时膝盖应保持微曲，形成稳定的支点',
      '握拍要放松，击球瞬间再握紧'
    ]
  },

  onLoad() {
    this.getUserInfo();
    this.loadLatestVideo();
  },

  onShow() {
    // 每次显示时刷新最新视频
    this.loadLatestVideo();
  },

  /**
   * 获取用户信息
   */
  getUserInfo() {
    const userInfo = getApp().globalData.userInfo || wx.getStorageSync('userInfo');
    if (userInfo) {
      this.setData({ userInfo });
    }
  },

  /**
   * 加载最新视频
   */
  loadLatestVideo() {
    const userId = getApp().globalData.userInfo?.id || 1;
    getApp().request(`/user/${userId}/videos`, {
      success: (data) => {
        if (data.videos && data.videos.length > 0) {
          this.setData({
            latestVideo: data.videos[0]
          });
        }
      }
    });
  },

  /**
   * 快捷操作点击
   */
  onQuickAction(e) {
    const url = e.currentTarget.dataset.url;
    if (url) {
      wx.navigateTo({ url });
    }
  },

  /**
   * 查看最新视频详情
   */
  onViewLatest() {
    if (this.data.latestVideo) {
      if (this.data.latestVideo.status === 'completed') {
        wx.navigateTo({
          url: `/pages/result/result?videoId=${this.data.latestVideo.id}`
        });
      } else {
        wx.showToast({
          title: '视频分析中...',
          icon: 'none'
        });
      }
    }
  },

  /**
   * 点击随机提示
   */
  onTapTip() {
    const tips = this.data.tips;
    const randomTip = tips[Math.floor(Math.random() * tips.length)];
    wx.showModal({
      title: '技术提示',
      content: randomTip,
      showCancel: false
    });
  }
});
