/**
 * 训练计划页面
 */
Page({
  data: {
    videoId: null,
    trainingPlan: null,
    currentPhase: 0,
    loading: true
  },

  onLoad(options) {
    if (options.videoId) {
      this.setData({ videoId: parseInt(options.videoId) });
      this.loadTrainingPlan();
    }
  },

  /**
   * 加载训练计划
   */
  loadTrainingPlan() {
    wx.showLoading({ title: '加载中...' });

    getApp().request(`/analysis/result/${this.data.videoId}/training`, {
      success: (res) => {
        wx.hideLoading();
        this.setData({
          trainingPlan: res,
          loading: false
        });
      },
      fail: () => {
        wx.hideLoading();
        wx.showToast({
          title: '加载失败',
          icon: 'none'
        });
      }
    });
  },

  /**
   * 切换阶段
   */
  onPhaseChange(e) {
    const index = e.currentTarget.dataset.index;
    this.setData({ currentPhase: index });
  },

  /**
   * 获取阶段标题样式
   */
  getPhaseClass(index) {
    if (index === this.data.currentPhase) {
      return 'phase-tab phase-tab-active';
    } else if (index < this.data.currentPhase) {
      return 'phase-tab phase-tab-completed';
    }
    return 'phase-tab';
  },

  /**
   * 查看训练日详情
   */
  onViewDay(e) {
    const dayIndex = e.currentTarget.dataset.index;
    const phase = this.data.trainingPlan?.phases?.[this.data.currentPhase];
    const day = phase?.days?.[dayIndex];

    if (day) {
      wx.showModal({
        title: day.title,
        content: this.formatDayContent(day),
        showCancel: false
      });
    }
  },

  /**
   * 格式化训练日内容
   */
  formatDayContent(day) {
    let content = `总时长：${day.total_duration}\n\n`;

    if (day.exercises && day.exercises.length > 0) {
      day.exercises.forEach((ex, index) => {
        content += `${index + 1}. ${ex.name}\n`;
        content += `   ${ex.description}\n`;
        content += `   时长：${ex.duration}\n`;
        if (ex.reps) {
          content += `   次数：${ex.reps}次\n`;
        }
        content += '\n';
      });
    }

    return content;
  },

  /**
   * 获取练习类型图标
   */
  getExerciseIcon(type) {
    const icons = {
      'technique': '🎯',
      'drill': '🏸',
      'physical': '💪',
      'mental': '🧠',
      'video': '📹'
    };
    return icons[type] || '📋';
  },

  /**
   * 获取练习类型名称
   */
  getExerciseTypeName(type) {
    const names = {
      'technique': '技术',
      'drill': '练习',
      'physical': '体能',
      'mental': '心理',
      'video': '视频'
    };
    return names[type] || type;
  }
});
