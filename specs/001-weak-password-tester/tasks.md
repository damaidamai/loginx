---

description: "Task list for feature implementation - 阶段1 AI分析功能"
---

# Tasks: Backend Weak Password Testing Platform (阶段1: AI分析功能)

**Input**: Design documents from `/specs/001-weak-password-tester/`
**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: TDD要求 - 90%+代码覆盖率，pytest后端测试，RTL前端测试

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story. 阶段1专注于AI分析功能，用户故事2-4为后续阶段。

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- **Web app**: `backend/src/`, `frontend/src/`
- **Data storage**: `data/screenshots/`, `data/analysis_results/`
- **Tests**: `backend/tests/unit/`, `backend/tests/integration/`, `frontend/tests/`

## Phase 1: Setup (共享基础设施)

**Purpose**: 项目初始化和基础结构

- [ ] T001 创建项目目录结构按实现计划
- [ ] T002 初始化Python项目使用uv依赖管理
- [ ] T003 [P] 配置Python代码质量工具（black, flake8, mypy）
- [ ] T004 [P] 创建pyproject.toml配置文件包含所有依赖
- [ ] T005 [P] 设置SQLite数据库连接和迁移脚本
- [ ] T006 [P] 安装和配置Playwright浏览器自动化
- [ ] T007 [P] 创建后端FastAPI应用结构
- [ ] T008 [P] 初始化Next.js前端项目
- [ ] T009 [P] 配置前端TypeScript和ESLint
- [ ] T010 [P] 创建数据目录结构（screenshots, analysis_results, temp）
- [ ] T011 [P] 设置开发环境配置文件（.env）
- [ ] T012 [P] 创建日志配置和基础异常处理

---

## Phase 2: 基础设施 (阻塞性先决条件)

**Purpose**: 所有用户故事都必须完成的核心基础设施

**⚠️ 关键**: 阶段2阻塞所有用户故事，必须先完成

- [ ] T020 [P] 实现数据库连接管理在backend/src/database/connection.py
- [ ] T021 [P] 创建数据库模型基类在backend/src/models/__init__.py
- [ ] T022 [P] 设置FastAPI应用依赖注入在backend/src/api/dependencies.py
- [ ] T023 [P] 实现中间件系统（CORS、异常处理、日志）
- [ ] T024 [P] 创建Playwright浏览器实例池管理
- [ ] T025 [P] 实现文件存储管理器用于截图和DOM快照
- [ ] T026 [P] 设置API路由结构在backend/src/api/endpoints/__init__.py
- [ ] T027 [P] 配置前端API客户端在frontend/src/services/api.ts
- [ ] T028 [P] 实现基础错误处理组件在前端
- [ ] T029 [P] 创建通用UI组件库
- [ ] T030 [P] 设置前端路由和页面结构

---

## Phase 3: User Story 1 - 提交登录页面分析 (优先级: P1) 🎯 MVP

**目标**: 提交登录页面URL进行AI分析，返回适合性判断

**独立测试**: 可以通过提交已知登录页面URL并验证系统返回适合/不适合分析判断来完整测试

### 用户故事1的测试（强制性 - TDD要求）⚠️

> **注意：首先编写这些测试，确保在实现之前失败**
> **宪法要求：采用90%+代码覆盖率的TDD方法**

- [ ] T040 [P] [US1] 在tests/contract/test_analysis.py中编写分析API契约测试
- [ ] T041 [P] [US1] 在tests/integration/test_page_analysis.py中编写端到端分析测试
- [ ] T042 [P] [US1] 在tests/unit/test_page_analyzer.py中编写Playwright分析器单元测试

### 用户故事1的实现

- [ ] T043 [P] [US1] 创建LoginTarget模型在backend/src/models/login_target.py（包含类型提示和中文文档字符串）
- [ ] T044 [P] [US1] 创建AnalysisResult模型在backend/src/models/analysis_result.py（包含类型提示和中文文档字符串）
- [ ] T045 [US1] 实现PageAnalyzer服务在backend/src/services/page_analyzer.py（依赖T043, T044，遵循最佳实践）
- [ ] T046 [US1] 实现页面分析API端点在backend/src/api/endpoints/analysis.py
- [ ] T047 [US1] 实现FormDetector表单检测服务在backend/src/services/form_detector.py
- [ ] T048 [US1] 实现CaptchaDetector验证码检测服务在backend/src/services/captcha_detector.py
- [ ] T049 [US1] 实现AI Classifier规则引擎在backend/src/services/ai_classifier.py
- [ ] T050 [US1] 创建URL输入组件在frontend/src/components/URLInput/
- [ ] T051 [US1] 创建分析结果展示组件在frontend/src/components/AnalysisResults/
- [T052] [US1] 创建截图查看器组件在frontend/src/components/ScreenshotViewer/
- [ ] T053 [US1] 创建字段映射确认组件在frontend/src/components/FormMapping/
- [ ] T054 [US1] 实现分析页面在frontend/src/pages/Analysis/
- [ ] T055 [US1] 集成分析API调用在用户故事1相关组件中
- [ ] T056 [US1] 实现分析任务状态管理和轮询
- [ ] T057 [US1] 添加分析历史记录功能
- [ ] T058 [US1] 实现错误处理和用户友好的中文错误消息

**检查点**: 此时用户故事1应该完全可用且独立测试

---

## Phase 4: 用户故事 2 - 配置和运行弱口令测试 (优先级: P1) - 阶段2

**目标**: 配置测试参数并运行自动化弱口令尝试（阶段2开发）

**注意**: 这是阶段2功能，标记为后续开发

- [ ] T070 创建PasswordDictionary模型在backend/src/models/password_dictionary.py
- [ ] T071 创建TestSession模型在backend/src/models/test_session.py
- [ ] T072 创建TestAttempt模型在backend/src/models/test_attempt.py
- [ ] T073 实现字典管理服务
- [ ] T074 实现弱口令测试引擎
- [ ] T075 实现并发控制和任务管理
- [ ] T076 创建字典上传组件
- [ ] T077 创建任务控制组件

---

## Phase 5: 用户故事 3 - 监控和分析测试结果 (优先级: P2) - 阶段2

**目标**: 实时监控测试进度并分析结果

**注意**: 这是阶段2功能，标记为后续开发

- [ ] T090 创建结果监控组件
- [ ] T091 创建报告查看器组件
- [ ] T092 实现实时进度WebSocket连接
- [ ] T093 创建统计和可视化组件

---

## Phase 6: 用户故事 4 - 管理字典和配置 (优先级: P3) - 阶段2

**目标**: 管理密码字典和保存配置模板

**注意**: 这是阶段2功能，标记为后续开发

- [ ] T100 创建字典管理界面
- [ ] T101 实现配置模板功能
- [ ] T102 添加导入/导出功能

---

## Phase 7: 完善与交叉关注点 (阶段1完成)

**Purpose**: 阶段1项目的完善工作

- [ ] T120 [P] 更新项目README.md包含完整使用说明
- [ ] T121 [P] 创建开发者文档目录和指南
- [ ] T122 [P] 添加中文注释和文档字符串到所有核心模块
- [ ] T123 [P] 实现API文档增强（中文描述和示例）
- [ ] T124 [P] 优化前端用户体验和中文本地化
- [ ] T125 [P] 添加性能监控和指标收集
- [ ] T126 [P] 实现系统健康检查端点
- [ ] T127 [P] 创建部署配置文件（Docker, systemd等）
- [ ] T128 [P] 运行完整测试套件并确保90%+覆盖率
- [ ] T129 [P] 代码质量检查和修复（black, flake8, mypy）
- [ ] T130 [P] 前端代码质量检查和优化

---

## 依赖关系与执行顺序

### 阶段依赖

- **Setup (Phase 1)**: 无依赖 - 可立即开始
- **Foundational (Phase 2)**: 依赖Setup完成 - 阻塞所有用户故事
- **User Stories (Phase 3+)**: 依赖Foundational阶段完成
  - User Story 1 (Phase 3): 可在Foundational完成后开始 - MVP核心功能
  - User Story 2 (Phase 4): 依赖User Story 1完成 - 阶段2功能
  - User Story 3 (Phase 5): 依赖User Story 2完成 - 阶段2功能  
  - User Story 4 (Phase 6): 依赖User Story 1-3 - 阶段2功能
- **Polish (Final Phase)**: 依赖所有主要功能完成

### 用户故事内依赖

- **User Story 1**: Tests → Models → Services → API → Frontend Integration
- Tests must be written first (TDD要求)
- Models (T043, T044) before Services (T045-T049)
- Services before API endpoints (T046)
- API endpoints before Frontend integration (T050-T058)

### 并行执行机会

### Setup阶段 (Phase 1) 并行任务:
```bash
# 所有Setup任务可以并行执行:
Task: "T002 初始化Python项目使用uv依赖管理"
Task: "T003 配置Python代码质量工具"
Task: "T004 创建pyproject.toml配置文件"
Task: "T008 初始化Next.js前端项目"
Task: "T009 配置前端TypeScript和ESLint"
```

### Foundational阶段 (Phase 2) 并行任务:
```bash
# 所有Foundational任务可以并行执行:
Task: "T020 实现数据库连接管理"
Task: "T022 设置FastAPI应用依赖注入"
Task: "T024 创建Playwright浏览器实例池管理"
Task: "T025 实现文件存储管理器"
Task: "T027 实现基础错误处理组件在前端"
Task: "T028 创建通用UI组件库"
Task: "T030 设置前端路由和页面结构"
```

### User Story 1 (Phase 3) 并行任务:
```bash
# Tests阶段 (必须先运行):
Task: "T040 在tests/contract/test_analysis.py中编写分析API契约测试"
Task: "T041 在tests/integration/test_page_analysis.py中编写端到端分析测试"
Task: "T042 在tests/unit/test_page_analyzer.py中编写Playwright分析器单元测试"

# Models阶段:
Task: "T043 创建LoginTarget模型在backend/src/models/login_target.py"
Task: "T044 创建AnalysisResult模型在backend/src/models/analysis_result.py"

# Services阶段:
Task: "T045 实现PageAnalyzer服务在backend/src/services/page_analyzer.py"
Task: "T047 实现FormDetector表单检测服务在backend/src/services/form_detector.py"
Task: "T048 实现CaptchaDetector验证码检测服务在backend/src/services/captcha_detector.py"
Task: "T049 实现AI Classifier规则引擎在backend/src/services/ai_classifier.py"

# Frontend阶段:
Task: "T050 创建URL输入组件在frontend/src/components/URLInput/"
Task: "T051 创建分析结果展示组件在frontend/src/components/AnalysisResults/"
Task: "T052 创建截图查看器组件在frontend/src/components/ScreenshotViewer/"
Task: "T053 创建字段映射确认组件在frontend/src/components/FormMapping/"
```

---

## 实现策略

### MVP优先策略 (User Story 1 Only)

1. **完成Setup阶段** → **建立开发基础**
2. **完成Foundational阶段** → **建立架构基础**
3. **完成User Story 1** → **核心AI分析功能**  
4. **停止并验证**: 独立测试用户故事1
5. **部署演示**: 如果准备就绪可以部署用户故事1版本

### 增量交付策略

1. **完成Setup + Foundational** → **建立完整基础设施**
2. **添加User Story 1** → **测试独立功能** → **部署/演示**
3. **后续用户故事** → **每完成一个故事测试独立功能** → **部署/演示**
4. 每个故事都能独立完成和测试，不会破坏之前的功能

### 并行团队策略

如果有多个开发人员：

1. **团队共同完成**Setup和Foundational阶段
2. **一旦Foundational完成**：
   - 开发者A: 核心AI分析服务 (后端)
   - 开发者B: 前端界面和用户交互
   - 开发者C: 测试和质量保证
3. **完成User Story 1后并行开发阶段2功能** (如果资源允许)

## 注意事项

- [P] 任务 = 不同文件，无依赖关系，可并行执行
- [Story] 标签将任务映射到特定用户故事
- 每个任务必须包含精确的文件路径
- 用户故事应该独立完成、独立测试、独立部署
- 验证测试在实现前编写并确保失败
- 遵循宪法要求：所有代码使用中文注释和文档
- 优先实现用户故事1（P1）作为MVP
- 后续用户故事按优先级（P1, P2, P3）顺序实现