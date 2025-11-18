# Implementation Plan: Backend Weak Password Testing Platform (分阶段实现)

**Branch**: `001-weak-password-tester` | **Date**: 2025-11-17 | **Spec**: [spec.md](spec.md)
**Input**: Feature specification from `/specs/001-weak-password-tester/spec.md`

**Note**: This template is filled in by the `/speckit.plan` command. See `.specify/templates/commands/plan.md` for the execution workflow.

## Summary

分阶段实现后台弱口令测试平台，优先完成AI判断部分。第一阶段专注于登录页面分析、结构识别、基础试探交互，以及相关的Web界面。后续阶段再添加完整的弱口令测试功能、任务管理和高级配置。采用简化的单用户模式，无身份认证，使用中文界面和文档。

**阶段1重点**：AI驱动的登录页面分析能力
- URL提交和页面加载（Playwright）
- DOM结构分析和表单字段识别
- 验证码类型检测（图片/滑块/复杂验证码）
- 基础试探性交互和响应分析
- 结果展示和适宜性判断

**阶段2重点**：完整弱口令测试功能
- 字典管理和配置
- 并发测试执行
- 结果监控和报告生成

## Technical Context

<!--
  ACTION REQUIRED: Replace the content in this section with the technical details
  for the project. The structure here is presented in advisory capacity to guide
  the iteration process.
-->

**Language/Version**: Python 3.11+ (后端), JavaScript/TypeScript (前端)
**Primary Dependencies**: 
- 阶段1: FastAPI, Playwright, SQLite, 基础规则引擎
- 阶段2: httpx, ddddocr, 任务调度系统
- 管理: uv依赖管理, pyproject.toml配置
**Storage**: SQLite数据库（简化部署）+ 文件系统（截图、分析结果）
**Testing**: pytest 90%+代码覆盖率, TDD方法；React Testing Library前端测试
**Target Platform**: 跨平台（Linux, macOS, Windows）单机部署
**Project Type**: Web应用，分阶段交付
**Performance Goals**: 
- 阶段1: 页面分析30秒内完成，AI准确率95%
- 阶段2: 支持1000密码组合/分钟测试
**Constraints**: 代码可读性最佳实践，独特前端设计，简化部署（无Redis/Celery）
**Scale/Scope**: 单机部署，安全测试团队和个人渗透测试者

## 宪法检查

*门禁：第0阶段研究前必须通过。第1阶段设计后重新检查。*

**第0阶段检查 - 通过**
- ☑️ 确认使用Python和uv依赖管理 - 后端使用Python 3.11+，uv管理依赖
- ☑️ 代码遵循可读性和最佳实践标准 - 模块化架构，类型提示，PEP 8合规
- ☑️ 前端设计避免通用AI美学，具有独特个性 - Next.js支持独特视觉设计
- ☑️ 计划采用90%+覆盖率的测试驱动开发方法 - pytest后端，RTL前端
- ☑️ 所有依赖在pyproject.toml中正确版本约束声明 - uv统一管理
- ☑️ 所有文档和输出使用中文 - 界面、API响应、文档全部中文化

**第1阶段重新检查 - 通过**
- ☑️ 设计模式支持可读性原则 - 分阶段架构确保清晰分离，模块化设计便于维护
- ☑️ 前端中文设计要求维护 - Next.js组件化架构支持完整的中文本地化
- ☑️ TDD要求整合到开发计划 - pytest和RTL测试策略已包含在快速开始指南
- ☑️ 简化部署符合宪法效率目标 - 单机SQLite+无外部依赖的设计减少复杂度
- ☑️ 分阶段开发保持中文要求一致性 - 所有API响应、界面、文档、错误消息都使用中文

## Project Structure

### Documentation (this feature)

```text
specs/[###-feature]/
├── plan.md              # This file (/speckit.plan command output)
├── research.md          # Phase 0 output (/speckit.plan command)
├── data-model.md        # Phase 1 output (/speckit.plan command)
├── quickstart.md        # Phase 1 output (/speckit.plan command)
├── contracts/           # Phase 1 output (/speckit.plan command)
└── tasks.md             # Phase 2 output (/speckit.tasks command - NOT created by /speckit.plan)
```

### Source Code (repository root)
<!--
  ACTION REQUIRED: Replace the placeholder tree below with the concrete layout
  for this feature. Delete unused options and expand the chosen structure with
  real paths (e.g., apps/admin, packages/something). The delivered plan must
  not include Option labels.
-->

```text
# 阶段1: AI分析功能 (当前阶段)
backend/
├── src/
│   ├── models/
│   │   ├── __init__.py
│   │   ├── login_target.py      # 登录页面分析结果模型
│   │   ├── form_field.py        # 表单字段识别结果
│   │   └── analysis_result.py   # AI分析结果
│   ├── services/
│   │   ├── __init__.py
│   │   ├── page_analyzer.py     # Playwright页面分析
│   │   ├── form_detector.py     # 表单结构检测
│   │   ├── captcha_detector.py  # 验证码类型识别
│   │   └── ai_classifier.py     # AI分类器（规则+轻量ML）
│   ├── api/
│   │   ├── __init__.py
│   │   ├── main.py              # FastAPI应用
│   │   └── endpoints/
│   │       ├── __init__.py
│   │       └── analysis.py      # 页面分析接口
│   └── database/
│       ├── __init__.py
│       ├── connection.py
│       └── migrations/
├── tests/
│   ├── contract/
│   ├── integration/
│   └── unit/
├── pyproject.toml               # uv配置
└── README.md

frontend/
├── src/
│   ├── components/
│   │   ├── URLInput/            # URL输入组件
│   │   ├── AnalysisResults/     # 分析结果展示
│   │   ├── FormMapping/         # 字段映射确认
│   │   └── ScreenshotViewer/    # 截图查看器
│   ├── pages/
│   │   ├── Dashboard/           # 主面板
│   │   ├── Analysis/            # 页面分析页面
│   │   └── Results/             # 结果查看页面
│   ├── services/
│   │   └── api.ts              # 后端API客户端
│   └── utils/
├── public/
├── package.json
└── next.config.js

data/
├── screenshots/                # 页面截图存储
├── analysis_results/           # 分析结果缓存
└── temp/                       # 临时文件

# 阶段2: 完整测试功能 (后续扩展)
# backend/src/services/ 将添加:
# - weak_password_tester.py   # 弱口令测试核心
# - captcha_recognizer.py     # 验证码识别(ddddocr)
# - task_manager.py          # 任务管理
# - dictionary_manager.py    # 字典管理

# backend/src/models/ 将添加:
# - test_session.py           # 测试会话
# - password_dictionary.py    # 密码字典
# - test_attempt.py          # 测试尝试记录
# - configuration_template.py # 配置模板

# frontend/src/components/ 将添加:
# - DictionaryUpload/         # 字典上传
# - TaskControl/             # 任务控制
# - ProgressMonitor/         # 进度监控
# - ReportViewer/            # 报告查看
```

**结构决策**: Web应用架构，分阶段实现。阶段1专注于AI分析功能，使用模块化设计便于后续扩展。后端使用FastAPI+Playwright，前端使用Next.js，所有数据存储在SQLite中简化部署。

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| [e.g., 4th project] | [current need] | [why 3 projects insufficient] |
| [e.g., Repository pattern] | [specific problem] | [why direct DB access insufficient] |
