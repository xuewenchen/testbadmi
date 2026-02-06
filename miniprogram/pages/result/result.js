/**
 * 分析结果页面
 */
Page({
  data: {
    videoId: null,
    result: null,
    loading: true,
    feedback: {
      show: false,
      rating: 5,
      accurate: true,
      comment: ''
    }
  },

  onLoad(options) {
    if (options.videoId) {
      this.setData({ videoId: parseInt(options.videoId) });
      this.loadResult();
    } else {
      wx.showToast({
        title: '缺少视频ID',
        icon: 'none'
      });
      setTimeout(() => {
        wx.navigateBack();
      }, 1500);
    }
  },

  /**
   * 加载分析结果
   */
  loadResult() {
    wx.showLoading({ title: '加载中...' });

    getApp().request(`/analysis/result/${this.data.videoId}`, {
      success: (res) => {
        wx.hideLoading();

        if (res.status !== 'completed') {
          wx.showModal({
            title: '提示',
            content: '分析尚未完成，请稍后再来查看',
            showCancel: false,
            success: () => {
              wx.navigateBack();
            }
          });
          return;
        }

        this.setData({
          result: res,
          loading: false
        });
      },
      fail: (err) => {
        wx.hideLoading();
        wx.showToast({
          title: '加载失败',
          icon: 'none'
        });
      }
    });
  },

  /**
   * 获取评分等级
   */
  getScoreLevel(score) {
    if (score >= 85) return { text: '优秀', color: '#52c41a', class: 'score-high' };
    if (score >= 70) return { text: '良好', color: '#1890ff', class: 'score-medium' };
    if (score >= 55) return { text: '一般', color: '#faad14', class: 'score-medium' };
    return { text: '需改进', color: '#ff4d4f', class: 'score-low' };
  },

  /**
   * 获取问题标签样式
   */
  getIssueTagClass(severity) {
    switch (severity) {
      case 'high': return 'issue-tag-high';
      case 'medium': return 'issue-tag-medium';
      case 'low': return 'issue-tag-low';
      default: return '';
    }
  },

  /**
   * 查看训练计划
   */
  onViewTraining() {
    wx.navigateTo({
      url: `/pages/training/training?videoId=${this.data.videoId}`
    });
  },

  /**
   * 显示反馈弹窗
   */
  onShowFeedback() {
    this.setData({
      'feedback.show': true
    });
  },

  /**
   * 隐藏反馈弹窗
   */
  onHideFeedback() {
    this.setData({
      'feedback.show': false
    });
  },

  /**
   * 评分改变
   */
  onRatingChange(e) {
    this.setData({
      'feedback.rating': e.detail.value
    });
  },

  /**
   * 准确性改变
   */
  onAccurateChange(e) {
    this.setData({
      'feedback.accurate': e.detail.value
    });
  },

  /**
   * 评论输入
   */
  onCommentInput(e) {
    this.setData({
      'feedback.comment': e.detail.value
    });
  },

  /**
   * 提交反馈
   */
  onSubmitFeedback() {
    const { rating, accurate, comment } = this.data.feedback;

    wx.showLoading({ title: '提交中...' });

    getApp().request('/user/feedback', {
      method: 'POST',
      data: {
        video_id: this.data.videoId,
        rating,
        is_accurate: accurate,
        comments: comment
      },
      success: () => {
        wx.hideLoading();
        wx.showToast({
          title: '感谢您的反馈！',
          icon: 'success'
        });
        this.onHideFeedback();
      },
      fail: () => {
        wx.hideLoading();
        wx.showToast({
          title: '提交失败',
          icon: 'none'
        });
      }
    });
  },

  /**
   * 分享结果
   */
  onShare() {
    const result = this.data.result;
    const score = result.overall_score || 0;
    const feedback = result.analysis_data?.feedback || {};

    wx.showShareMenu({
      withShareTicket: true
    });

    // 可以自定义分享内容
    return {
      title: `我的羽毛球技术评分：${score}分`,
      path: `/pages/result/result?videoId=${this.data.videoId}`,
      imageUrl: '' // 可以设置分享图片
    };
  },

  /**
   * 保存报告图片
   */
  onSaveReport() {
    wx.showToast({
      title: '功能开发中',
      icon: 'none'
    });
  },

  /**
   * 重新分析
   */
  onReanalyze() {
    wx.showModal({
      title: '重新分析',
      content: '确定要重新分析这个视频吗？',
      success: (res) => {
        if (res.confirm) {
          wx.showLoading({ title: '提交中...' });

          getApp().request(`/analysis/analyze/${this.data.videoId}`, {
            method: 'POST',
            success: () => {
              wx.hideLoading();
              wx.showToast({
                title: '已提交重新分析',
                icon: 'success'
              });
              setTimeout(() => {
                wx.navigateBack();
              }, 1500);
            },
            fail: () => {
              wx.hideLoading();
            }
          });
        }
      }
    });
  }
});
