# LoginX 阶段1 快速开始指南：AI分析功能

**创建时间**: 2025-11-17  
**目的**: LoginX AI分析平台阶段1的快速部署和使用指南

## 系统要求

### 硬件要求
- **操作系统**: Linux, macOS, 或 Windows 10+
- **内存**: 最少4GB RAM，推荐8GB+
- **存储**: 至少5GB可用空间
- **网络**: 需要互联网连接（用于分析外部网站）

### 软件要求
- **Python**: 3.11+ （后端核心）
- **Node.js**: 18+ （前端界面）
- **uv**: Python包管理器
- **Git**: 版本控制
- **现代浏览器**: Chrome/Chromium（Playwright依赖）

## 安装步骤

### 1. 环境准备

```bash
# 安装uv Python包管理器
curl -LsSf https://astral.sh/uv/install.sh | sh

# 下载并安装Node.js
# 访问 https://nodejs.org 下载LTS版本

# 验证安装
python --version  # 应该显示 3.11+
uv --version
node --version   # 应该显示 18+
```

### 2. 获取源码

```bash
# 克隆项目仓库
git clone <repository-url>
cd loginx

# 切换到开发分支
git checkout 001-weak-password-tester
```

### 3. 后端设置

```bash
# 进入后端目录
cd backend

# 创建Python虚拟环境
uv venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# 安装依赖
uv pip install -r requirements.txt

# 安装Playwright浏览器
playwright install chromium

# 初始化数据库
python -m src.database.migrations.init_db
```

### 4. 前端设置

```bash
# 进入前端目录（从项目根目录）
cd frontend

# 安装Node.js依赖
npm install

# 构建开发版本
npm run dev
```

## 配置

### 后端配置

在`backend`目录创建`.env`文件：

```env
# 数据库配置
DATABASE_URL=sqlite:///./data/loginx.db

# 安全配置
SECRET_KEY=your-secret-key-change-this-in-production

# 应用设置
DEBUG=true
CORS_ORIGINS=http://localhost:3000

# 性能配置
MAX_CONCURRENT_ANALYSES=3
DEFAULT_CACHE_TTL=86400

# 文件存储
SCREENSHOT_DIRECTORY=./data/screenshots
DOM_SNAPSHOT_DIRECTORY=./data/dom_snapshots
TEMP_DIRECTORY=./data/temp

# Playwright配置
BROWSER_POOL_SIZE=2
DEFAULT_VIEWPORT_WIDTH=1920
DEFAULT_VIEWPORT_HEIGHT=1080
```

### 前端配置

在`frontend`目录创建`.env.local`文件：

```env
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
NEXT_PUBLIC_APP_NAME=LoginX AI分析平台
NEXT_PUBLIC_APP_DESCRIPTION=AI驱动的登录页面分析工具
```

## 开发环境启动

### 1. 启动后端服务

```bash
cd backend
source .venv/bin/activate

# 启动FastAPI开发服务器
uvicorn src.api.main:app --reload --host 0.0.0.0 --port 8000
```

### 2. 启动前端开发服务器

```bash
cd frontend
npm run dev
```

### 3. 验证安装

1. **后端API文档**: http://localhost:8000/docs
2. **前端界面**: http://localhost:3000
3. **健康检查**: http://localhost:8000/api/v1/health

## 基础使用指南

### 1. 提交分析请求

```bash
# 使用curl测试API
curl -X POST "http://localhost:8000/api/v1/analysis/submit" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://example.com/login",
    "enable_probe": true,
    "viewport_width": 1920,
    "viewport_height": 1080
  }'
```

### 2. 查询分析结果

```bash
# 使用返回的task_id查询结果
curl "http://localhost:8000/api/v1/analysis/{task_id}"
```

### 3. 获取表单字段信息

```bash
# 获取识别的表单字段
curl "http://localhost:8000/api/v1/analysis/{task_id}/fields"
```

### 4. 查看分析截图

```bash
# 获取分析截图
curl "http://localhost:8000/api/v1/analysis/{task_id}/screenshot" \
  --output screenshot.png
```

## 开发测试

### 后端测试

```bash
cd backend
source .venv/bin/activate

# 运行所有测试
pytest

# 运行特定测试
pytest tests/unit/test_page_analyzer.py
pytest tests/integration/test_analysis_api.py

# 检查代码覆盖率
pytest --cov=src --cov-report=html
```

### 前端测试

```bash
cd frontend

# 运行单元测试
npm test

# 运行端到端测试
npm run test:e2e

# 检查代码质量
npm run lint
```

## 故障排除

### 常见问题

#### 后端启动失败
```bash
# 检查Python版本
python --version  # 应该是3.11+

# 检查uv安装
uv --version

# 重新安装依赖
uv pip install -r requirements.txt

# 检查Playwright安装
playwright install --force
```

#### 前端构建错误
```bash
# 清理Node模块
rm -rf node_modules package-lock.json
npm install

# 检查Node.js版本
node --version  # 应该是18+
```

#### 分析任务失败
```bash
# 检查浏览器权限
playwright install --force

# 查看后端日志
tail -f backend/logs/app.log

# 检查网络连接
curl -I "https://example.com"
```

### 性能优化

#### 后端优化
- 调整并发数量（环境变量`MAX_CONCURRENT_ANALYSES`）
- 增加浏览器实例池（`BROWSER_POOL_SIZE`）
- 启用缓存机制（`DEFAULT_CACHE_TTL`）

#### 前端优化
- 启用生产模式：`npm run build && npm start`
- 配置适当的缓存策略
- 监控bundle大小和加载时间

## 部署指南

### Docker部署

```bash
# 构建Docker镜像
docker-compose build

# 启动服务
docker-compose up -d

# 查看日志
docker-compose logs -f
```

### 手动部署

```bash
# 后端部署
cd backend
source .venv/bin/activate
gunicorn src.api.main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000

# 前端部署
cd frontend
npm run build
npm start
```

## API使用示例

### JavaScript示例

```javascript
// 提交分析请求
const submitAnalysis = async (url) => {
  const response = await fetch('http://localhost:8000/api/v1/analysis/submit', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      url: url,
      enable_probe: true,
      viewport_width: 1920,
      viewport_height: 1080
    })
  });
  
  const task = await response.json();
  return task;
};

// 查询分析结果
const getAnalysisResult = async (taskId) => {
  const response = await fetch(`http://localhost:8000/api/v1/analysis/${taskId}`);
  const result = await response.json();
  return result;
};
```

### Python示例

```python
import requests
import asyncio

async def analyze_login_page(url):
    # 提交分析任务
    response = requests.post(
        "http://localhost:8000/api/v1/analysis/submit",
        json={
            "url": url,
            "enable_probe": True,
            "viewport_width": 1920,
            "viewport_height": 1080
        }
    )
    
    task = response.json()
    task_id = task["id"]
    
    # 轮询分析结果
    while task["status"] in ["pending", "analyzing"]:
        await asyncio.sleep(2)
        response = requests.get(f"http://localhost:8000/api/v1/analysis/{task_id}")
        task = response.json()
    
    return task
```

## 下一步

1. **熟悉API文档**: 访问 http://localhost:8000/docs 了解完整的API接口
2. **查看测试案例**: 参考 `backend/tests/` 目录中的测试用例
3. **开发自定义规则**: 参考 `backend/src/services/` 目录中的分析服务
4. **贡献代码**: 遵循项目宪法中的中文文档和代码规范要求

遇到问题时，请查看日志文件或联系开发团队获取支持。