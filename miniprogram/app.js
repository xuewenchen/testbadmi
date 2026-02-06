/**
 * 羽毛球视频分析小程序 - 主入口
 */
App({
  globalData: {
    userInfo: null,
    openid: null,
    token: null,
    baseUrl: 'http://localhost:8000/api', // 开发环境
    // baseUrl: 'https://your-api-domain.com/api', // 生产环境
  },

  onLaunch(options) {
    console.log('小程序启动', options);

    // 检查登录状态
    this.checkLogin();

    // 检查更新
    this.checkUpdate();
  },

  onShow(options) {
    console.log('小程序显示', options);
  },

  onHide() {
    console.log('小程序隐藏');
  },

  onError(msg) {
    console.error('小程序错误', msg);
    wx.showToast({
      title: '出错了，请重试',
      icon: 'none'
    });
  },

  /**
   * 检查登录状态
   */
  checkLogin() {
    const openid = wx.getStorageSync('openid');
    const token = wx.getStorageSync('token');
    const userInfo = wx.getStorageSync('userInfo');

    if (openid) {
      this.globalData.openid = openid;
    }
    if (token) {
      this.globalData.token = token;
    }
    if (userInfo) {
      this.globalData.userInfo = userInfo;
    }

    // 如果没有登录，进行静默登录
    if (!openid) {
      this.silentLogin();
    }
  },

  /**
   * 微信静默登录
   */
  silentLogin() {
    wx.login({
      success: (res) => {
        if (res.code) {
          // 调用后端登录接口
          this.request('/user/login', {
            method: 'POST',
            data: {
              code: res.code
            },
            success: (data) => {
              console.log('登录成功', data);

              // 保存用户信息
              this.globalData.openid = data.openid;
              this.globalData.userInfo = data;

              wx.setStorageSync('openid', data.openid);
              wx.setStorageSync('userInfo', data);
            },
            fail: (err) => {
              console.error('登录失败', err);
            }
          });
        } else {
          console.error('wx.login 失败', res.errMsg);
        }
      },
      fail: (err) => {
        console.error('wx.login 调用失败', err);
      }
    });
  },

  /**
   * 封装网络请求
   */
  request(url, options = {}) {
    const { method = 'GET', data = {}, success, fail, complete } = options;

    // 添加 token
    const header = {
      'content-type': 'application/json',
      ...options.header
    };

    if (this.globalData.token) {
      header['Authorization'] = `Bearer ${this.globalData.token}`;
    }

    return wx.request({
      url: this.globalData.baseUrl + url,
      method,
      data,
      header,
      success: (res) => {
        if (res.statusCode >= 200 && res.statusCode < 300) {
          success && success(res.data);
        } else {
          console.error('请求失败', res.statusCode, res.data);
          fail && fail(res.data);
          wx.showToast({
            title: res.data.detail || '请求失败',
            icon: 'none'
          });
        }
      },
      fail: (err) => {
        console.error('网络请求失败', err);
        fail && fail(err);
        wx.showToast({
          title: '网络错误',
          icon: 'none'
        });
      },
      complete: complete
    });
  },

  /**
   * 上传文件
   */
  uploadFile(filePath, options = {}) {
    const { name = 'file', success, fail, complete } = options;

    return wx.uploadFile({
      url: this.globalData.baseUrl + '/upload/video',
      filePath,
      name,
      header: {
        'Authorization': `Bearer ${this.globalData.token || '1'}` // 默认使用 user_id=1
      },
      success: (res) => {
        if (res.statusCode === 201) {
          const data = JSON.parse(res.data);
          success && success(data);
        } else {
          console.error('上传失败', res);
          fail && fail(res);
          wx.showToast({
            title: '上传失败',
            icon: 'none'
          });
        }
      },
      fail: (err) => {
        console.error('上传文件失败', err);
        fail && fail(err);
        wx.showToast({
          title: '上传失败',
          icon: 'none'
        });
      },
      complete: complete
    });
  },

  /**
   * 检查小程序更新
   */
  checkUpdate() {
    if (wx.canIUse('getUpdateManager')) {
      const updateManager = wx.getUpdateManager();

      updateManager.onCheckForUpdate((res) => {
        console.log('检查更新', res.hasUpdate);
      });

      updateManager.onUpdateReady(() => {
        wx.showModal({
          title: '更新提示',
          content: '新版本已准备好，是否重启应用？',
          success: (res) => {
            if (res.confirm) {
              updateManager.applyUpdate();
            }
          }
        });
      });

      updateManager.onUpdateFailed(() => {
        wx.showModal({
          title: '更新失败',
          content: '新版本下载失败，请检查网络后重试',
          showCancel: false
        });
      });
    }
  }
});
