/**
 * 上传视频页面
 */
Page({
  data: {
    videoUrl: '',
    duration: 0,
    size: 0,
    isUploading: false,
    uploadProgress: 0,
    uploadedVideoId: null,
    isAnalyzing: false,
    analysisProgress: 0
  },

  onLoad() {
  },

  /**
   * 选择或拍摄视频
   */
  onChooseVideo() {
    wx.chooseMedia({
      count: 1,
      mediaType: ['video'],
      sourceType: ['album', 'camera'],
      maxDuration: 60, // 最多60秒
      camera: 'back',
      success: (res) => {
        const tempFile = res.tempFiles[0];
        this.setData({
          videoUrl: tempFile.tempFilePath,
          duration: tempFile.duration || 0,
          size: tempFile.size || 0
        });
      },
      fail: (err) => {
        if (err.errMsg.includes('cancel')) {
          return; // 用户取消，不提示
        }
        wx.showToast({
          title: '选择视频失败',
          icon: 'none'
        });
      }
    });
  },

  /**
   * 删除视频
   */
  onDeleteVideo() {
    this.setData({
      videoUrl: '',
      duration: 0,
      size: 0
    });
  },

  /**
   * 上传视频
   */
  onUpload() {
    if (!this.data.videoUrl) {
      wx.showToast({
        title: '请先选择或拍摄视频',
        icon: 'none'
      });
      return;
    }

    // 检查文件大小（限制100MB）
    const maxSize = 100 * 1024 * 1024;
    if (this.data.size > maxSize) {
      wx.showModal({
        title: '提示',
        content: '视频文件过大，请选择100MB以内的视频',
        showCancel: false
      });
      return;
    }

    this.setData({
      isUploading: true,
      uploadProgress: 0
    });

    // 上传到服务器
    getApp().uploadFile(this.data.videoUrl, {
      name: 'file',
      success: (res) => {
        console.log('上传成功', res);
        this.setData({
          uploadedVideoId: res.video_id,
          uploadProgress: 100,
          isUploading: false
        });

        // 开始分析
        setTimeout(() => {
          this.startAnalysis(res.video_id);
        }, 500);
      },
      fail: (err) => {
        console.error('上传失败', err);
        this.setData({
          isUploading: false
        });
        wx.showToast({
          title: '上传失败，请重试',
          icon: 'none'
        });
      }
    });
  },

  /**
   * 开始分析
   */
  startAnalysis(videoId) {
    this.setData({
      isAnalyzing: true,
      analysisProgress: 0
    });

    // 请求开始分析
    getApp().request(`/analysis/analyze/${videoId}`, {
      method: 'POST',
      success: (res) => {
        console.log('分析请求成功', res);
        // 开始轮询分析状态
        this.pollAnalysisStatus(videoId);
      },
      fail: (err) => {
        console.error('分析请求失败', err);
        this.setData({
          isAnalyzing: false
        });
        wx.showToast({
          title: '分析请求失败',
          icon: 'none'
        });
      }
    });

    // 模拟进度
    this.simulateAnalysisProgress();
  },

  /**
   * 模拟分析进度
   */
  simulateAnalysisProgress() {
    const timer = setInterval(() => {
      if (!this.data.isAnalyzing) {
        clearInterval(timer);
        return;
      }

      let progress = this.data.analysisProgress + 10;
      if (progress >= 90) {
        progress = 90; // 等待实际完成
      }
      this.setData({ analysisProgress: progress });
    }, 1000);
  },

  /**
   * 轮询分析状态
   */
  pollAnalysisStatus(videoId) {
    const maxAttempts = 60; // 最多轮询60次（约60秒）
    let attempts = 0;

    const poll = () => {
      if (attempts >= maxAttempts) {
        this.setData({ isAnalyzing: false });
        wx.showToast({
          title: '分析超时，请稍后查看',
          icon: 'none'
        });
        return;
      }

      getApp().request(`/analysis/result/${videoId}`, {
        success: (res) => {
          attempts++;

          if (res.status === 'completed') {
            // 分析完成
            this.setData({
              isAnalyzing: false,
              analysisProgress: 100
            });

            // 跳转到结果页
            setTimeout(() => {
              wx.redirectTo({
                url: `/pages/result/result?videoId=${videoId}`
              });
            }, 500);
          } else if (res.status === 'failed') {
            // 分析失败
            this.setData({ isAnalyzing: false });
            wx.showModal({
              title: '分析失败',
              content: res.error_message || '视频分析失败，请重试',
              showCancel: false
            });
          } else {
            // 继续轮询
            setTimeout(poll, 1000);
          }
        },
        fail: () => {
          attempts++;
          setTimeout(poll, 1000);
        }
      });
    };

    poll();
  },

  /**
   * 预览视频
   */
  onPreviewVideo() {
    if (this.data.videoUrl) {
      wx.openVideoEditor({
        filePath: this.data.videoUrl,
        maxDuration: 60,
        success: (res) => {
          console.log('视频编辑成功', res);
        }
      });
    }
  },

  /**
   * 格式化文件大小
   */
  formatFileSize(size) {
    if (size < 1024) {
      return size + 'B';
    } else if (size < 1024 * 1024) {
      return (size / 1024).toFixed(1) + 'KB';
    } else {
      return (size / 1024 / 1024).toFixed(1) + 'MB';
    }
  }
});
