# 使用 uv 管理项目

## 快速开始

### 1. 安装 uv（如果还没有）

```bash
# macOS/Linux
curl -LsSf https://astral.sh/uv/install.sh | sh

# Windows
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"

# 使用 Homebrew
brew install uv
```

### 2. 同步依赖

```bash
cd backend
uv sync
```

这会自动：
- 创建虚拟环境（如果不存在）
- 安装所有依赖到虚拟环境
- Python 版本锁定在 3.11

### 3. 运行后端

```bash
# 方式1：使用 uv run
uv run python main.py

# 方式2：使用 uvicorn
uv run uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

## 常用命令

```bash
# 同步依赖（安装/更新）
uv sync

# 同步开发依赖
uv sync --all-extras

# 添加新依赖
uv add package-name

# 添加开发依赖
uv add --dev package-name

# 运行 Python 命令
uv run python main.py

# 运行测试
uv run pytest

# 进入虚拟环境
source .venv/bin/activate  # Linux/macOS
# 或
.venv\Scripts\activate     # Windows

# 退出虚拟环境
deactivate
```

## 开发依赖

安装开发依赖（包括测试、代码格式化等）：

```bash
uv sync --extra dev
```

## Python 版本说明

项目配置使用 Python 3.11，因为 MediaPipe 目前不支持 Python 3.13。

如果系统没有 Python 3.11，uv 会自动下载安装。

## 项目结构

```
backend/
├── .venv/              # uv 创建的虚拟环境
├── pyproject.toml       # 项目配置和依赖
├── .python-version      # 指定的 Python 版本
├── uv.lock             # 依赖锁定文件（自动生成）
└── ...
```

## 故障排查

### 如果 MediaPipe 安装失败

确保使用的是 Python 3.11：

```bash
uv run python --version
```

应该显示 `Python 3.11.x`

### 清理并重新安装

```bash
rm -rf .venv uv.lock
uv sync
```
