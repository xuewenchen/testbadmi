# MediaPipe 安装问题解决方案

## 问题原因

你使用的 Python 版本是 **3.13.0**，但 MediaPipe 目前还没有为 Python 3.13 发布预编译的 wheel 包。

MediaPipe 官方当前支持的 Python 版本：
- Python 3.8 ~ 3.12 ✅
- Python 3.13 ❌ （暂不支持）

## 解决方案

### 方案 1：降级 Python 到 3.11 或 3.12（推荐）

#### 使用 pyenv（推荐）

```bash
# 安装 pyenv
brew install pyenv

# 安装 Python 3.11
pyenv install 3.11.9

# 在项目中使用 Python 3.11
cd /Users/chenxuewen/testbadmi/backend
pyenv local 3.11.9

# 验证版本
python --version  # 应该显示 3.11.9

# 安装依赖
pip install -r requirements.txt
```

#### 使用 conda

```bash
# 创建新环境
conda create -n badminton python=3.11

# 激活环境
conda activate badminton

# 安装依赖
cd /Users/chenxuewen/testbadmi/backend
pip install -r requirements.txt
```

### 方案 2：使用 requirements-dev.txt（临时方案）

如果暂时无法更改 Python 版本，可以先安装不含 MediaPipe 的依赖：

```bash
cd /Users/chenxuewen/testbadmi/backend
pip install -r requirements-dev.txt
```

注意：这将无法运行视频分析功能，但可以运行后端 API 和小程序。

### 方案 3：从源码编译（不推荐，复杂度高）

需要编译 C++ 代码，需要安装 Xcode Command Line Tools、protobuf 等，非常复杂。

## 验证安装

安装成功后验证：

```bash
python -c "import mediapipe; print(mediapipe.__version__)"
```

应该显示类似 `0.10.x` 的版本号。

## 当前系统信息

```
Python 版本: 3.13.0
操作系统: macOS (Darwin)
架构: arm64 (Apple Silicon)
```

MediaPipe 对 macOS arm64 + Python 3.11/3.12 有良好支持。
