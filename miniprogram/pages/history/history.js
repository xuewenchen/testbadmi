/**
 * 历史记录页面
 */
Page({
  data: {
    videos: [],
    loading: true,
    currentTab: 'all'
  },

  onLoad() {
    this.loadVideos();
  },

  onShow() {
    // 每次显示时刷新列表
    if (!this.data.loading) {
      this.loadVideos();
    }
  },

  /**
   * 加载视频列表
   */
  loadVideos() {
    const userId = getApp().globalData.userInfo?.id || 1;

    wx.showLoading({ title: '加载中...' });

    getApp().request(`/user/${userId}/videos`, {
      success: (data) => {
        wx.hideLoading();
        this.setData({
          videos: data.videos || [],
          loading: false
        });
      },
      fail: () => {
        wx.hideLoading();
        this.setData({ loading: false });
        wx.showToast({
          title: '加载失败',
          icon: 'none'
        });
      }
    });
  },

  /**
   * 切换标签
   */
  onTabChange(e) {
    const tab = e.currentTarget.dataset.tab;
    this.setData({ currentTab: tab });
  },

  /**
   * 获取状态文本
   */
  getStatusText(status) {
    const statusMap = {
      'pending': '待处理',
      'processing': '分析中',
      'completed': '已完成',
      'failed': '失败'
    };
    return statusMap[status] || status;
  },

  /**
   * 获取状态样式
   */
  getStatusClass(status) {
    const classMap = {
      'pending': 'status-pending',
      'processing': 'status-processing',
      'completed': 'status-completed',
      'failed': 'status-failed'
    };
    return classMap[status] || '';
  },

  /**
   * 获取评分样式
   */
  getScoreClass(score) {
    if (!score) return '';
    if (score >= 80) return 'score-high';
    if (score >= 60) return 'score-medium';
    return 'score-low';
  },

  /**
   * 查看视频详情
   */
  onViewVideo(e) {
    const videoId = e.currentTarget.dataset.id;
    const video = this.data.videos.find(v => v.id === videoId);

    if (video) {
      if (video.status === 'completed') {
        wx.navigateTo({
          url: `/pages/result/result?videoId=${videoId}`
        });
      } else {
        wx.showToast({
          title: this.getStatusText(video.status),
          icon: 'none'
        });
      }
    }
  },

  /**
   * 删除视频
   */
  onDeleteVideo(e) {
    const videoId = e.currentTarget.dataset.id;
    const video = this.data.videos.find(v => v.id === videoId);

    if (video) {
      wx.showModal({
        title: '确认删除',
        content: '确定要删除这个视频吗？删除后无法恢复。',
        success: (res) => {
          if (res.confirm) {
            this.deleteVideo(videoId);
          }
        }
      });
    }
  },

  /**
   * 执行删除
   */
  deleteVideo(videoId) {
    wx.showLoading({ title: '删除中...' });

    getApp().request(`/upload/video/${videoId}`, {
      method: 'DELETE',
      success: () => {
        wx.hideLoading();
        wx.showToast({
          title: '删除成功',
          icon: 'success'
        });
        // 刷新列表
        this.loadVideos();
      },
      fail: () => {
        wx.hideLoading();
        wx.showToast({
          title: '删除失败',
          icon: 'none'
        });
      }
    });
  },

  /**
   * 重新分析
   */
  onReanalyze(e) {
    const videoId = e.currentTarget.dataset.id;
    const video = this.data.videos.find(v => v.id === videoId);

    if (video && video.status !== 'processing') {
      wx.showLoading({ title: '提交中...' });

      getApp().request(`/analysis/analyze/${videoId}`, {
        method: 'POST',
        success: () => {
          wx.hideLoading();
          wx.showToast({
            title: '已提交重新分析',
            icon: 'success'
          });
          // 刷新列表
          this.loadVideos();
        },
        fail: () => {
          wx.hideLoading();
          wx.showToast({
            title: '提交失败',
            icon: 'none'
          });
        }
      });
    }
  }
});
