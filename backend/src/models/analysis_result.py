"""
分析结果数据模型

此模块定义了AnalysisResult数据模型，用于存储登录页面AI分析的详细结果。
包含表单字段信息、验证码类型、适合性判断、置信度评分等核心分析数据。

作者: LoginX开发团队
版本: 1.0.0
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional, Dict, Any, List
from enum import Enum

from sqlalchemy import String, Text, DateTime, Boolean, JSON, Integer, Float, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from pydantic import BaseModel, Field, validator

from . import Base, TimestampMixin, SoftDeleteMixin, SerializationMixin


class FormFieldType(str, Enum):
    """表单字段类型枚举"""
    USERNAME = "username"           # 用户名字段
    EMAIL = "email"                # 邮箱字段
    PASSWORD = "password"          # 密码字段
    CONFIRM_PASSWORD = "confirm_password"  # 确认密码字段
    CAPTCHA_TEXT = "captcha_text"  # 文本验证码字段
    CAPTCHA_IMAGE = "captcha_image" # 图片验证码字段
    SUBMIT = "submit"              # 提交按钮
    HIDDEN = "hidden"              # 隐藏字段
    TEXT = "text"                  # 文本字段
    SELECT = "select"              # 下拉选择框
    CHECKBOX = "checkbox"          # 复选框
    RADIO = "radio"                # 单选按钮
    UNKNOWN = "unknown"            # 未知类型


class CaptchaType(str, Enum):
    """验证码类型枚举"""
    NONE = "none"                  # 无验证码
    TEXT_IMAGE = "text_image"      # 文本图片验证码
    RECAPTCHA_V2 = "recaptcha_v2"  # reCAPTCHA v2
    RECAPTCHA_V3 = "recaptcha_v3"  # reCAPTCHA v3
    SLIDER = "slider"              # 滑块验证码
    PUZZLE = "puzzle"              # 拼图验证码
    CLICK = "click"                # 点击验证码
    SMS = "sms"                    # 短信验证码
    EMAIL = "email"                # 邮箱验证码
    BEHAVIOR = "behavior"          # 行为验证码
    UNKNOWN = "unknown"            # 未知类型


class AnalysisSuitability(str, Enum):
    """分析适合性枚举"""
    SUITABLE = "suitable"          # 适合自动化测试
    UNSUITABLE = "unsuitable"      # 不适合自动化测试
    UNCERTAIN = "uncertain"        # 不确定，需要人工判断


class AnalysisResult(Base, TimestampMixin, SoftDeleteMixin, SerializationMixin):
    """
    分析结果数据模型
    
    存储登录页面AI分析的详细结果，包括表单结构、验证码类型、
    适合性判断、置信度评分等信息。支持分析历史记录和结果对比。
    """
    
    __tablename__ = "analysis_results"
    
    # 主键
    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
        comment="主键ID"
    )
    
    # 外键关联
    login_target_id: Mapped[int] = mapped_column(
        ForeignKey("login_targets.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="关联的登录目标ID"
    )
    
    # 分析基本信息
    analysis_version: Mapped[str] = mapped_column(
        String(50),
        default="1.0.0",
        nullable=False,
        comment="分析引擎版本号"
    )
    
    analysis_duration_ms: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        comment="分析耗时（毫秒）"
    )
    
    # 页面基本信息
    page_title: Mapped[Optional[str]] = mapped_column(
        String(500),
        nullable=True,
        comment="页面标题"
    )
    
    page_description: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="页面描述"
    )
    
    # 表单检测结果
    form_count: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
        comment="检测到的表单数量"
    )
    
    has_login_form: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        comment="是否检测到登录表单"
    )
    
    form_details: Mapped[Optional[Dict[str, Any]]] = mapped_column(
        JSON,
        nullable=True,
        comment="表单详细信息（JSON格式）"
    )
    
    # 字段检测结果
    detected_fields: Mapped[List[Dict[str, Any]]] = mapped_column(
        JSON,
        default=list,
        nullable=False,
        comment="检测到的表单字段列表"
    )
    
    field_mappings: Mapped[Optional[Dict[str, str]]] = mapped_column(
        JSON,
        nullable=True,
        comment="字段映射关系（字段名 -> 字段类型）"
    )
    
    # 验证码检测结果
    captcha_type: Mapped[CaptchaType] = mapped_column(
        String(20),
        default=CaptchaType.NONE,
        nullable=False,
        comment="验证码类型"
    )
    
    captcha_details: Mapped[Optional[Dict[str, Any]]] = mapped_column(
        JSON,
        nullable=True,
        comment="验证码详细信息"
    )
    
    # AI分析结果
    suitability: Mapped[AnalysisSuitability] = mapped_column(
        String(15),
        default=AnalysisSuitability.UNCERTAIN,
        nullable=False,
        comment="自动化测试适合性"
    )
    
    confidence_score: Mapped[float] = mapped_column(
        Float,
        default=0.0,
        nullable=False,
        comment="置信度评分（0-1）"
    )
    
    risk_level: Mapped[str] = mapped_column(
        String(10),
        default="unknown",
        nullable=False,
        comment="风险等级：low/medium/high/unknown"
    )
    
    # 不适合原因
    unsuitability_reasons: Mapped[List[str]] = mapped_column(
        JSON,
        default=list,
        nullable=False,
        comment="不适合自动化测试的原因列表"
    )
    
    # 技术特征
    detected_technologies: Mapped[List[str]] = mapped_column(
        JSON,
        default=list,
        nullable=False,
        comment="检测到的技术栈列表"
    )
    
    security_headers: Mapped[Optional[Dict[str, str]]] = mapped_column(
        JSON,
        nullable=True,
        comment="安全头信息"
    )
    
    # 探测性交互结果
    probe_enabled: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        comment="是否启用了探测性交互"
    )
    
    probe_results: Mapped[Optional[Dict[str, Any]]] = mapped_column(
        JSON,
        nullable=True,
        comment="探测性交互结果"
    )
    
    # 文件路径
    screenshot_path: Mapped[Optional[str]] = mapped_column(
        String(500),
        nullable=True,
        comment="截图文件相对路径"
    )
    
    dom_snapshot_path: Mapped[Optional[str]] = mapped_column(
        String(500),
        nullable=True,
        comment="DOM快照文件相对路径"
    )
    
    # 元数据
    analysis_metadata: Mapped[Optional[Dict[str, Any]]] = mapped_column(
        JSON,
        nullable=True,
        comment="分析元数据（环境、配置等）"
    )
    
    # 关联关系
    login_target: Mapped["LoginTarget"] = relationship(
        "LoginTarget",
        back_populates="analysis_results"
    )
    
    def __repr__(self) -> str:
        """字符串表示"""
        return f"<AnalysisResult(id={self.id}, target_id={self.login_target_id}, suitability={self.suitability})>"
    
    def add_field(self, field_type: FormFieldType, selector: str, name: str, **kwargs) -> None:
        """添加检测到的字段"""
        field = {
            "type": field_type,
            "selector": selector,
            "name": name,
            "confidence": kwargs.get("confidence", 0.5),
            **kwargs
        }
        self.detected_fields.append(field)
    
    def add_unsuitability_reason(self, reason: str) -> None:
        """添加不适合原因"""
        if reason not in self.unsuitability_reasons:
            self.unsuitability_reasons.append(reason)
    
    def get_fields_by_type(self, field_type: FormFieldType) -> List[Dict[str, Any]]:
        """根据类型获取字段"""
        return [field for field in self.detected_fields if field.get("type") == field_type]
    
    def has_captcha(self) -> bool:
        """检查是否有验证码"""
        return self.captcha_type != CaptchaType.NONE
    
    def is_suitable(self) -> bool:
        """检查是否适合自动化测试"""
        return self.suitability == AnalysisSuitability.SUITABLE
    
    def get_primary_username_field(self) -> Optional[Dict[str, Any]]:
        """获取主要的用户名字段"""
        for field_type in [FormFieldType.USERNAME, FormFieldType.EMAIL]:
            fields = self.get_fields_by_type(field_type)
            if fields:
                return max(fields, key=lambda f: f.get("confidence", 0))
        return None
    
    def get_primary_password_field(self) -> Optional[Dict[str, Any]]:
        """获取主要的密码字段"""
        fields = self.get_fields_by_type(FormFieldType.PASSWORD)
        if fields:
            return max(fields, key=lambda f: f.get("confidence", 0))
        return None
    
    def calculate_overall_confidence(self) -> float:
        """计算总体置信度"""
        if not self.detected_fields:
            return 0.0
        
        field_confidences = [field.get("confidence", 0.5) for field in self.detected_fields]
        avg_field_confidence = sum(field_confidences) / len(field_confidences)
        
        # 结合其他因素调整置信度
        if self.has_login_form:
            avg_field_confidence += 0.1
        
        if not self.has_captcha():
            avg_field_confidence += 0.1
        
        return min(max(avg_field_confidence, 0.0), 1.0)


# Pydantic模型用于API序列化

class FormFieldInfo(BaseModel):
    """表单字段信息模型"""
    type: FormFieldType = Field(..., description="字段类型")
    selector: str = Field(..., description="CSS选择器")
    name: Optional[str] = Field(None, description="字段名称")
    id: Optional[str] = Field(None, description="字段ID")
    placeholder: Optional[str] = Field(None, description="占位符文本")
    required: bool = Field(False, description="是否必填")
    confidence: float = Field(0.5, ge=0.0, le=1.0, description="检测置信度")
    attributes: Dict[str, Any] = Field(default_factory=dict, description="其他属性")


class CaptchaInfo(BaseModel):
    """验证码信息模型"""
    type: CaptchaType = Field(..., description="验证码类型")
    selector: Optional[str] = Field(None, description="验证码元素选择器")
    provider: Optional[str] = Field(None, description="验证码提供商")
    difficulty: str = Field("unknown", description="难度等级")
    confidence: float = Field(0.5, ge=0.0, le=1.0, description="检测置信度")
    details: Dict[str, Any] = Field(default_factory=dict, description="详细信息")


class AnalysisResultCreate(BaseModel):
    """创建分析结果的请求模型"""
    login_target_id: int = Field(..., description="登录目标ID")
    analysis_version: str = Field("1.0.0", description="分析引擎版本")
    analysis_duration_ms: int = Field(..., ge=0, description="分析耗时（毫秒）")
    page_title: Optional[str] = Field(None, description="页面标题")
    form_count: int = Field(0, ge=0, description="表单数量")
    has_login_form: bool = Field(False, description="是否有登录表单")
    captcha_type: CaptchaType = Field(CaptchaType.NONE, description="验证码类型")
    suitability: AnalysisSuitability = Field(AnalysisSuitability.UNCERTAIN, description="适合性")
    confidence_score: float = Field(0.0, ge=0.0, le=1.0, description="置信度")
    risk_level: str = Field("unknown", description="风险等级")
    detected_fields: List[FormFieldInfo] = Field(default_factory=list, description="检测到的字段")
    unsuitability_reasons: List[str] = Field(default_factory=list, description="不适合原因")
    detected_technologies: List[str] = Field(default_factory=list, description="检测到的技术")
    probe_enabled: bool = Field(False, description="是否启用探测")
    
    class Config:
        from_attributes = True


class AnalysisResultResponse(BaseModel):
    """分析结果响应模型"""
    id: int = Field(..., description="结果ID")
    login_target_id: int = Field(..., description="登录目标ID")
    analysis_version: str = Field(..., description="分析引擎版本")
    analysis_duration_ms: int = Field(..., description="分析耗时（毫秒）")
    page_title: Optional[str] = Field(None, description="页面标题")
    page_description: Optional[str] = Field(None, description="页面描述")
    form_count: int = Field(..., description="表单数量")
    has_login_form: bool = Field(..., description="是否有登录表单")
    detected_fields: List[FormFieldInfo] = Field(..., description="检测到的字段")
    field_mappings: Optional[Dict[str, str]] = Field(None, description="字段映射")
    captcha_type: CaptchaType = Field(..., description="验证码类型")
    captcha_details: Optional[CaptchaInfo] = Field(None, description="验证码详情")
    suitability: AnalysisSuitability = Field(..., description="适合性")
    confidence_score: float = Field(..., description="置信度评分")
    risk_level: str = Field(..., description="风险等级")
    unsuitability_reasons: List[str] = Field(..., description="不适合原因")
    detected_technologies: List[str] = Field(..., description="检测到的技术")
    security_headers: Optional[Dict[str, str]] = Field(None, description="安全头")
    probe_enabled: bool = Field(..., description="是否启用探测")
    probe_results: Optional[Dict[str, Any]] = Field(None, description="探测结果")
    screenshot_path: Optional[str] = Field(None, description="截图路径")
    dom_snapshot_path: Optional[str] = Field(None, description="DOM快照路径")
    created_at: datetime = Field(..., description="创建时间")
    updated_at: datetime = Field(..., description="更新时间")
    
    class Config:
        from_attributes = True


class AnalysisSummary(BaseModel):
    """分析摘要模型"""
    login_target_id: int = Field(..., description="登录目标ID")
    url: str = Field(..., description="页面URL")
    suitability: AnalysisSuitability = Field(..., description="适合性")
    confidence_score: float = Field(..., description="置信度")
    has_login_form: bool = Field(..., description="是否有登录表单")
    captcha_type: CaptchaType = Field(..., description="验证码类型")
    field_count: int = Field(..., description="字段数量")
    analysis_duration_ms: int = Field(..., description="分析耗时")
    created_at: datetime = Field(..., description="分析时间")