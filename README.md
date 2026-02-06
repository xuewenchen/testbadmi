# 羽毛球视频分析系统

基于 AI 的羽毛球技术分析平台，使用微信小程序作为前端，Python FastAPI 作为后端，MediaPipe Pose 作为姿态检测引擎。

## 技术栈

### 后端
- **框架**: Python + FastAPI
- **姿态检测**: MediaPipe Pose
- **轨迹分析**: Kalman Filter + SciPy
- **数据库**: SQLite (开发) / MySQL (生产)
- **对象存储**: 腾讯云 COS
- **缓存**: Redis

### 前端
- **平台**: 微信小程序
- **框架**: 微信小程序原生

## 项目结构

```
testbadmi/
├── backend/                      # 后端服务
│   ├── app/
│   │   ├── api/                  # API 路由
│   │   │   ├── upload.py         # 上传接口
│   │   │   ├── analysis.py       # 分析接口
│   │   │   └── user.py           # 用户接口
│   │   ├── models/               # 数据模型
│   │   ├── services/             # 业务逻辑
│   │   │   ├── cos_service.py    # COS 服务
│   │   │   └── wechat_service.py # 微信服务
│   │   ├── analysis/             # 视频分析引擎
│   │   │   ├── pose_detector.py       # 姿态检测
│   │   │   ├── trajectory_analyzer.py # 轨迹分析
│   │   │   ├── badminton_rules.py    # 羽毛球规则引擎
│   │   │   ├── diagnosis.py          # 问题诊断
│   │   │   └── suggestion_gen.py     # 建议生成
│   │   └── database/             # 数据库配置
│   ├── main.py                  # 应用入口
│   ├── pyproject.toml          # 项目配置（uv）
│   ├── requirements.txt         # 依赖清单（兼容 pip）
│   ├── .python-version         # Python 版本锁定
│   ├── .env.example            # 环境变量模板
│   └── uv.lock                # 依赖锁定文件（uv 生成）
│
├── miniprogram/                  # 微信小程序
│   ├── pages/
│   │   ├── index/               # 首页
│   │   ├── upload/              # 上传页面
│   │   ├── result/              # 结果展示
│   │   ├── training/            # 训练计划
│   │   ├── history/             # 历史记录
│   │   └── profile/             # 个人中心
│   ├── app.json                 # 小程序配置
│   ├── app.js                   # 小程序入口
│   └── app.wxss                 # 全局样式
│
└── README.md                     # 项目说明
```

## 核心功能

### 1. 视频上传与分析
- 支持从相册选择或录制视频
- 上传到腾讯云 COS 存储
- 后台异步分析处理

### 2. AI 姿态检测
- 使用 MediaPipe Pose 提取 33 个身体关键点
- Kalman 滤波平滑轨迹
- 计算速度、加速度、角度等指标

### 3. 羽毛球专项分析
- **握拍分析**: 判断握拍方式和角度
- **挥拍分析**: 弧度、发力顺序、击球点高度
- **姿态分析**: 膝盖弯曲、转体幅度、平衡稳定性
- **时机分析**: 准备时机、击球时机、动作衔接

### 4. 问题诊断
- 基于规则引擎的问题检测
- 详细的问题解释和原因分析
- 严重程度评估

### 5. 训练计划生成
- 个性化训练方案
- 分阶段训练计划
- 针对性练习建议

## 安装与运行

### 后端安装（使用 uv，推荐）

```bash
cd backend

# 同步依赖（uv 会自动创建虚拟环境并安装）
uv sync

# 配置环境变量
cp .env.example .env
# 编辑 .env 文件，填入相关配置

# 运行服务
uv run uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

> **注意**: 项目使用 Python 3.11，uv 会自动下载并安装。MediaPipe 暂不支持 Python 3.13。

**常见 uv 命令**:
```bash
uv sync                    # 同步依赖
uv run python main.py       # 运行 Python 脚本
uv add package-name         # 添加新依赖
uv run pytest             # 运行测试
```

详细说明请查看 [backend/README_UV.md](backend/README_UV.md)

### 后端安装（传统 pip 方式）

```bash
cd backend

# 使用 Python 3.11 创建虚拟环境
python3.11 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt

# 运行服务
python main.py
```

后端服务将运行在 `http://localhost:8000`

API 文档: `http://localhost:8000/docs`

### 小程序安装

1. 打开微信开发者工具
2. 导入项目，选择 `miniprogram` 目录
3. 填入 AppID
4. 修改 `app.js` 中的 `baseUrl` 为你的后端地址
5. 点击编译运行

## API 接口

### 上传相关
- `POST /api/upload/video` - 上传视频
- `GET /api/upload/status/{video_id}` - 查询上传状态
- `DELETE /api/upload/video/{video_id}` - 删除视频

### 分析相关
- `POST /api/analysis/analyze/{video_id}` - 开始分析
- `GET /api/analysis/result/{video_id}` - 获取分析结果
- `GET /api/analysis/result/{video_id}/summary` - 获取分析摘要
- `GET /api/analysis/result/{video_id}/diagnoses` - 获取详细诊断
- `GET /api/analysis/result/{video_id}/training` - 获取训练计划

### 用户相关
- `POST /api/user/login` - 微信登录
- `GET /api/user/profile` - 获取用户信息
- `PUT /api/user/profile` - 更新用户信息
- `POST /api/user/feedback` - 提交反馈
- `GET /api/user/stats/{user_id}` - 获取用户统计

## 分析引擎说明

### MediaPipe 关键点
```
主要关键点:
- 11, 12: 肩膀 (左/右)
- 13, 14: 手肘 (左/右)
- 15, 16: 手腕 (左/右)
- 23, 24: 臀部 (左/右)
- 25, 26: 膝盖 (左/右)
- 27, 28: 脚踝 (左/右)
```

### 分析阈值
```python
# 握拍角度
grip_angle_standard = 15°
grip_angle_needs_improvement = 30°

# 挥拍弧度
swing_arc_min_standard = 120°
swing_arc_min_improvement = 90°

# 膝盖角度
knee_angle_optimal_min = 130°
knee_angle_optimal_max = 150°
knee_angle_too_high = 160°
knee_angle_too_low = 120°

# 转体幅度
body_rotation_min = 30°
body_rotation_max = 60°
```

## 开发计划

### Phase 1: 基础架构 ✅
- [x] 后端 FastAPI 项目初始化
- [x] 数据库模型设计
- [x] 微信小程序基础页面
- [x] 视频上传功能

### Phase 2: 视频分析引擎 ✅
- [x] MediaPipe Pose 集成
- [x] 轨迹分析（卡尔曼滤波）
- [x] 羽毛球规则引擎
- [x] 问题诊断算法

### Phase 3: 业务逻辑 ✅
- [x] 分析任务处理
- [x] 结果存储与查询
- [x] 建议生成系统

### Phase 4: 前端开发 ✅
- [x] 视频上传页面
- [x] 分析结果展示
- [x] 训练计划页面
- [x] 历史记录页面

### Phase 5: 测试与优化
- [ ] 单元测试
- [ ] 集成测试
- [ ] 性能优化
- [ ] 准确率优化

### Phase 6: 数据收集与迭代
- [ ] 用户反馈机制
- [ ] 数据集构建
- [ ] 规则迭代优化
- [ ] A/B 测试

## 注意事项

1. **视频拍摄建议**
   - 从侧后方 45 度角拍摄
   - 保持相机稳定
   - 光线充足，背景简洁
   - 拍摄完整动作（准备-挥拍-随挥）

2. **性能优化**
   - 视频采样率建议 10-15 fps
   - 限制分析帧数（约 150 帧）
   - 使用异步处理

3. **部署建议**
   - 生产环境使用 MySQL
   - 配置 Redis 缓存
   - 使用 Celery 处理异步任务
   - 配置 CDN 加速

## 许可证

MIT License
