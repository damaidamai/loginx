# LoginX 弱密码测试平台

## 项目概述

LoginX是一个基于AI的弱密码测试平台，能够自动分析登录页面并识别安全风险。

## 技术栈

- **后端**: Python 3.11+, FastAPI, Playwright, SQLite, SQLAlchemy
- **前端**: Next.js, TypeScript, TailwindCSS
- **工具**: uv (Python包管理), black, flake8, mypy, pytest

## 项目结构

```
LoginX/
├── backend/                     # 后端API服务
│   ├── src/
│   │   ├── models/             # 数据模型
│   │   │   ├── __init__.py
│   │   │   └── login_target.py # 登录页面分析结果模型
│   │   ├── services/           # 服务层
│   │   │   └── __init__.py
│   │   ├── api/                # API接口层
│   │   │   ├── __init__.py
│   │   │   ├── main.py         # FastAPI应用入口
│   │   │   └── endpoints/
│   │   │       └── __init__.py
│   │   └── database/           # 数据库相关
│   │       ├── __init__.py
│   │       └── migrations/
│   │           └── __init__.py
│   ├── tests/                  # 测试目录
│   │   ├── contract/
│   │   ├── integration/
│   │   └── unit/
│   └── pyproject.toml         # Python项目配置
├── frontend/                   # 前端应用
│   ├── src/
│   │   ├── components/         # React组件
│   │   ├── pages/             # 页面组件
│   │   ├── services/          # API客户端
│   │   └── utils/
│   ├── package.json           # Node.js项目配置
│   └── next.config.js         # Next.js配置
├── data/                      # 数据存储
│   ├── screenshots/          # 页面截图
│   ├── analysis_results/     # 分析结果缓存
│   └── temp/                 # 临时文件
└── README.md                 # 项目说明文档
```

## 快速开始

### 后端设置

```bash
cd backend
uv sync  # 安装依赖
uv run uvicorn src.api.main:app --reload  # 启动开发服务器
```

### 前端设置

```bash
cd frontend
npm install  # 安装依赖
npm run dev  # 启动开发服务器
```

## 开发工具

### 代码格式化和检查

```bash
cd backend
uv run black src/          # 代码格式化
uv run flake8 src/         # 代码质量检查
uv run mypy src/           # 类型检查
uv run pytest              # 运行测试
```

## API文档

启动后端服务后，访问 `http://localhost:8000/docs` 查看API文档。

## 贡献

1. 所有代码必须通过black、flake8、mypy检查
2. 新功能需要编写单元测试，测试覆盖率需达到90%+
3. 遵循项目的代码规范和类型注解要求

## 许可证

MIT License