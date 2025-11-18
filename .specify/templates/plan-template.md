# Implementation Plan: [FEATURE]

**Branch**: `[###-feature-name]` | **Date**: [DATE] | **Spec**: [link]
**Input**: Feature specification from `/specs/[###-feature-name]/spec.md`

**Note**: This template is filled in by the `/speckit.plan` command. See `.specify/templates/commands/plan.md` for the execution workflow.

## Summary

[Extract from feature spec: primary requirement + technical approach from research]

## Technical Context

<!--
  ACTION REQUIRED: Replace the content in this section with the technical details
  for the project. The structure here is presented in advisory capacity to guide
  the iteration process.
-->

**Language/Version**: Python 3.11+ (backend), JavaScript/TypeScript (frontend)
**Primary Dependencies**: 
- Backend: uv for dependency management, pyproject.toml configuration
- Frontend: pnpm for dependency management, package.json and pnpm-lock.yaml configuration  
**Storage**: [if applicable, e.g., PostgreSQL, SQLite, files or N/A]  
**Testing**: pytest with minimum 90% code coverage, TDD methodology  
**Target Platform**: [e.g., Linux server, WASM or NEEDS CLARIFICATION]
**Project Type**: [single/web - determines source structure]  
**Performance Goals**: [domain-specific, e.g., 1000 req/s, or NEEDS CLARIFICATION]  
**Constraints**: Code readability and best practices compliance, distinctive frontend design  
**Scale/Scope**: [domain-specific, e.g., 10k users, or NEEDS CLARIFICATION]

## 宪法检查

*门禁：第0阶段研究前必须通过。第1阶段设计后重新检查。*

- ☐ 确认使用Python和uv依赖管理
- ☐ 确认使用pnpm进行前端依赖管理
- ☐ 代码遵循可读性和最佳实践标准
- ☐ 前端设计避免通用AI美学，具有独特个性
- ☐ 计划采用90%+覆盖率的测试驱动开发方法
- ☐ 所有依赖在pyproject.toml中正确版本约束声明
- ☐ 所有前端依赖在package.json中正确声明并使用pnpm-lock.yaml锁定
- ☐ 所有文档和输出使用中文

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
# [REMOVE IF UNUSED] Option 1: Single project (DEFAULT)
src/
├── models/
├── services/
├── cli/
└── lib/

tests/
├── contract/
├── integration/
└── unit/

# [REMOVE IF UNUSED] Option 2: Web application (when "frontend" + "backend" detected)
backend/
├── src/
│   ├── models/
│   ├── services/
│   └── api/
└── tests/

frontend/
├── src/
│   ├── components/
│   ├── pages/
│   └── services/
└── tests/

# [REMOVE IF UNUSED] Option 3: Mobile + API (when "iOS/Android" detected)
api/
└── [same as backend above]

ios/ or android/
└── [platform-specific structure: feature modules, UI flows, platform tests]
```

**Structure Decision**: [Document the selected structure and reference the real
directories captured above]

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| [e.g., 4th project] | [current need] | [why 3 projects insufficient] |
| [e.g., Repository pattern] | [specific problem] | [why direct DB access insufficient] |
