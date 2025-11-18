# 阶段1数据模型：AI分析功能

**创建时间**: 2025-11-17  
**目的**: 阶段1 AI分析功能的数据实体定义和关系

## 核心实体

### LoginTarget

表示待分析的登录页面信息。

**字段**:
- `id`: 主键 (UUID)
- `url`: 目标登录页面URL
- `status`: 分析状态 (pending, analyzing, completed, failed)
- `created_at`: 创建时间
- `updated_at`: 更新时间
- `last_analyzed_at`: 最后分析时间 (可为空)
- `analysis_count`: 分析次数 (用于缓存控制)

**验证规则**:
- URL必须是有效且可访问的
- status转换遵循业务规则
- analysis_count非负整数

### AnalysisResult

表示AI分析的结果和评估。

**字段**:
- `id`: 主键 (UUID)
- `login_target_id`: 外键关联LoginTarget
- `is_suitable_for_testing`: 布尔值，判断是否适合自动化测试
- `confidence_score`: 置信度分数 (0.0-1.0)
- `analysis_summary`: 分析总结文本
- `form_detected`: 是否检测到表单
- `captcha_type`: 验证码类型 (none, image_text, slider, behavior_verification, unknown)
- `analysis_reasoning`: 分析推理过程
- `screenshot_path`: 截图文件路径
- `dom_snapshot_path`: DOM快照文件路径
- `created_at`: 分析完成时间
- `analysis_version`: 分析引擎版本号

**验证规则**:
- confidence_score必须在0.0-1.0之间
- is_suitable_for_testing与captcha_type有逻辑关系
- 文件路径必须存在有效文件

### FormField

表示识别的表单字段详情。

**字段**:
- `id`: 主键 (UUID)
- `analysis_result_id`: 外键关联AnalysisResult
- `field_type`: 字段类型 (username, password, email, captcha, token, submit, other)
- `field_selector`: CSS选择器
- `field_name`: 字段name属性
- `field_id`: 字段id属性
- `field_placeholder`: 占位符文本
- `field_label`: 关联的标签文本
- `field_position`: 字段在表单中的位置
- `is_required`: 是否必填字段
- `detected_by`: 检测方法 (dom_analysis, pattern_matching, manual)
- `confidence`: 字段识别置信度 (0.0-1.0)

**验证规则**:
- field_type必须在预定义类型中
- confidence必须在0.0-1.0之间
- CSS选择器语法有效性检查

### ProbeAttempt

表示试探性交互的记录。

**字段**:
- `id`: 主键 (UUID)
- `analysis_result_id`: 外键关联AnalysisResult
- `test_username`: 使用的测试用户名
- `test_password`: 使用的测试密码
- `attempt_time`: 尝试时间
- `response_status`: 响应状态 (success, failed, error, redirected, blocked)
- `response_url`: 响应后的URL
- `error_type`: 错误类型分类 (password_error, captcha_error, account_locked, protection_triggered, unknown)
- `response_message`: 响应消息内容
- `response_time_ms`: 响应时间（毫秒）
- `screenshot_path`: 响应后截图路径

**验证规则**:
- response_time_ms必须为正整数
- response_status必须为预定义值之一
- error_type与response_status有逻辑关系

### Screenshot

表示页面截图的元数据。

**字段**:
- `id`: 主键 (UUID)
- `analysis_result_id`: 外键关联AnalysisResult (可为空，用于单独截图)
- `file_path`: 截图文件路径
- `file_size`: 文件大小（字节）
- `image_format`: 图片格式 (png, jpg)
- `capture_time`: 拍摄时间
- `capture_type`: 截图类型 (initial, after_probe, final)
- `viewport_width`: 视口宽度
- `viewport_height`: 视口高度
- `page_title`: 页面标题

**验证规则**:
- 文件路径必须指向存在的文件
- image_format为预定义格式之一
- capture_type为预定义类型之一

## 数据库关系图

```mermaid
erDiagram
    LoginTarget ||--o{ AnalysisResult : "has many"
    AnalysisResult ||--o{ FormField : "contains"
    AnalysisResult ||--o{ ProbeAttempt : "attempts"
    AnalysisResult ||--o{ Screenshot : "captures"
    
    LoginTarget {
        uuid id PK
        string url
        string status
        timestamp created_at
        timestamp updated_at
        timestamp last_analyzed_at
        integer analysis_count
    }
    
    AnalysisResult {
        uuid id PK
        uuid login_target_id FK
        boolean is_suitable_for_testing
        float confidence_score
        text analysis_summary
        boolean form_detected
        string captcha_type
        text analysis_reasoning
        string screenshot_path
        string dom_snapshot_path
        timestamp created_at
        string analysis_version
    }
    
    FormField {
        uuid id PK
        uuid analysis_result_id FK
        string field_type
        string field_selector
        string field_name
        string field_id
        string field_placeholder
        string field_label
        integer field_position
        boolean is_required
        string detected_by
        float confidence
    }
    
    ProbeAttempt {
        uuid id PK
        uuid analysis_result_id FK
        string test_username
        string test_password
        timestamp attempt_time
        string response_status
        string response_url
        string error_type
        text response_message
        integer response_time_ms
        string screenshot_path
    }
    
    Screenshot {
        uuid id PK
        uuid analysis_result_id FK
        string file_path
        integer file_size
        string image_format
        timestamp capture_time
        string capture_type
        integer viewport_width
        integer viewport_height
        string page_title
    }
```

## 索引和性能

### 主键索引
- 所有表使用UUID主键并自动索引

### 外键索引  
- AnalysisResult.login_target_id
- FormField.analysis_result_id
- ProbeAttempt.analysis_result_id
- Screenshot.analysis_result_id

### 查询优化索引
- LoginTarget.url (支持快速URL查找)
- LoginTarget.status (状态过滤)
- AnalysisResult.created_at (时间排序)
- AnalysisResult.is_suitable_for_testing (适合性过滤)
- FormField.field_type (字段类型过滤)
- ProbeAttempt.response_status (状态过滤)

### 复合索引
- (login_target_id, created_at) 用于目标分析历史查询
- (analysis_result_id, field_position) 用于字段排序
- (capture_time, capture_type) 用于截图管理

## 数据完整性

### 外键约束
- AnalysisResult必须关联有效的LoginTarget
- FormField必须关联有效的AnalysisResult
- ProbeAttempt必须关联有效的AnalysisResult
- Screenshot可以独立存在或关联AnalysisResult

### 检查约束
- confidence_score在0.0-1.0之间
- FormField.confidence在0.0-1.0之间
- response_time_ms为正整数
- analysis_count为非负整数

### 触发器
- 自动更新updated_at时间戳
- AnalysisResult创建时自动increment LoginTarget.analysis_count
- 创建AnalysisResult时自动设置last_analyzed_at

## 缓存策略

### 查询缓存
- LoginTarget按URL的缓存（避免重复分析）
- AnalysisResult置信度缓存

### 文件缓存
- 截图文件按URL和时间的缓存
- DOM快照缓存（检测页面变化）

### 缓存失效
- URL重新分析时清除缓存
- 定期清理超过30天的缓存文件

## 安全考虑

### 敏感数据保护
- ProbeAttempt中的test_password加密存储
- 截图文件权限控制
- 分析结果本地存储

### 访问控制
- 数据库文件权限限制
- API接口访问控制（后续阶段）

### 审计追踪
- 所有分析操作记录时间戳
- 文件操作日志记录
- 错误和异常详细记录

## 数据迁移

### 版本控制
- analysis_version字段记录分析引擎版本
- 支持多版本分析结果共存
- 版本升级时的数据迁移策略

### 清理策略
- 定期清理超过保留期的截图文件
- 压缩历史分析数据
- 保留分析统计信息

这个数据模型专为阶段1的AI分析功能设计，为后续阶段扩展弱口令测试功能预留了接口和扩展空间。