"""
登录目标数据模型

此模块定义了LoginTarget数据模型，用于存储和管理待分析的登录页面信息。
包含URL、状态、分析结果等核心字段，支持完整的CRUD操作。

作者: LoginX开发团队
版本: 1.0.0
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional, Dict, Any
from enum import Enum

from sqlalchemy import String, Text, DateTime, Boolean, JSON, Integer, PrimaryKeyConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from pydantic import BaseModel, Field, validator

from . import Base, TimestampMixin, SoftDeleteMixin, SerializationMixin


class LoginTargetStatus(str, Enum):
    """登录目标状态枚举"""
    PENDING = "pending"          # 等待分析
    ANALYZING = "analyzing"      # 正在分析
    COMPLETED = "completed"      # 分析完成
    FAILED = "failed"           # 分析失败
    CANCELLED = "cancelled"      # 已取消


class LoginTargetPriority(str, Enum):
    """登录目标优先级枚举"""
    LOW = "low"                 # 低优先级
    NORMAL = "normal"           # 普通优先级
    HIGH = "high"              # 高优先级
    URGENT = "urgent"          # 紧急


class LoginTarget(Base, TimestampMixin, SoftDeleteMixin, SerializationMixin):
    """
    登录目标数据模型
    
    存储待分析的登录页面信息，包括URL、状态、优先级、
    分析结果配置等。支持任务队列管理和分析进度跟踪。
    """
    
    __tablename__ = "login_targets"
    
    # 主键
    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
        comment="主键ID"
    )
    
    # 基本信息
    url: Mapped[str] = mapped_column(
        String(2048), 
        nullable=False, 
        index=True,
        comment="登录页面的完整URL地址"
    )
    
    name: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
        comment="目标名称（可选）"
    )
    
    description: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="目标描述信息"
    )
    
    # 状态管理
    status: Mapped[LoginTargetStatus] = mapped_column(
        String(20),
        default=LoginTargetStatus.PENDING,
        nullable=False,
        index=True,
        comment="分析状态"
    )
    
    priority: Mapped[LoginTargetPriority] = mapped_column(
        String(10),
        default=LoginTargetPriority.NORMAL,
        nullable=False,
        comment="任务优先级"
    )
    
    # 分析配置
    enable_probe: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        comment="是否启用试探性交互"
    )
    
    custom_headers: Mapped[Optional[Dict[str, Any]]] = mapped_column(
        JSON,
        nullable=True,
        comment="自定义请求头信息"
    )
    
    viewport_width: Mapped[int] = mapped_column(
        Integer,
        default=1920,
        nullable=False,
        comment="浏览器视口宽度"
    )
    
    viewport_height: Mapped[int] = mapped_column(
        Integer,
        default=1080,
        nullable=False,
        comment="浏览器视口高度"
    )
    
    timeout_seconds: Mapped[int] = mapped_column(
        Integer,
        default=30,
        nullable=False,
        comment="分析超时时间（秒）"
    )
    
    retry_count: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
        comment="重试次数"
    )
    
    max_retries: Mapped[int] = mapped_column(
        Integer,
        default=3,
        nullable=False,
        comment="最大重试次数"
    )
    
    # 分析进度
    progress_percentage: Mapped[float] = mapped_column(
        default=0.0,
        nullable=False,
        comment="分析进度百分比（0-100）"
    )
    
    current_step: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
        comment="当前分析步骤描述"
    )
    
    # 时间戳
    started_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="开始分析时间"
    )
    
    completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="完成分析时间"
    )
    
    # 关联关系
    analysis_results = relationship(
        "AnalysisResult", 
        back_populates="login_target",
        cascade="all, delete-orphan",
        lazy="dynamic"
    )
    
    def __repr__(self) -> str:
        """字符串表示"""
        return f"<LoginTarget(id={self.id}, url={self.url}, status={self.status})>"
    
    def mark_as_analyzing(self) -> None:
        """标记为正在分析状态"""
        self.status = LoginTargetStatus.ANALYZING
        self.started_at = datetime.utcnow()
        self.progress_percentage = 0.0
        self.current_step = "开始分析"
    
    def mark_as_completed(self) -> None:
        """标记为完成状态"""
        self.status = LoginTargetStatus.COMPLETED
        self.completed_at = datetime.utcnow()
        self.progress_percentage = 100.0
        self.current_step = "分析完成"
    
    def mark_as_failed(self, error_message: str = "") -> None:
        """标记为失败状态"""
        self.status = LoginTargetStatus.FAILED
        self.completed_at = datetime.utcnow()
        self.current_step = f"分析失败: {error_message}"
    
    def update_progress(self, percentage: float, step: str) -> None:
        """更新分析进度"""
        self.progress_percentage = min(max(percentage, 0.0), 100.0)
        self.current_step = step
    
    def can_retry(self) -> bool:
        """检查是否可以重试"""
        return self.retry_count < self.max_retries and self.status == LoginTargetStatus.FAILED
    
    def increment_retry(self) -> None:
        """增加重试次数"""
        self.retry_count += 1
        self.status = LoginTargetStatus.PENDING


# Pydantic模型用于API序列化

class LoginTargetCreate(BaseModel):
    """创建登录目标的请求模型"""
    url: str = Field(..., min_length=1, max_length=2048, description="登录页面URL")
    name: Optional[str] = Field(None, max_length=255, description="目标名称")
    description: Optional[str] = Field(None, max_length=1000, description="目标描述")
    priority: LoginTargetPriority = Field(LoginTargetPriority.NORMAL, description="任务优先级")
    enable_probe: bool = Field(False, description="是否启用试探性交互")
    custom_headers: Optional[Dict[str, str]] = Field(None, description="自定义请求头")
    viewport_width: int = Field(1920, ge=800, le=3840, description="浏览器视口宽度")
    viewport_height: int = Field(1080, ge=600, le=2160, description="浏览器视口高度")
    timeout_seconds: int = Field(30, ge=5, le=300, description="超时时间（秒）")
    
    @validator('url')
    def validate_url(cls, v):
        """验证URL格式"""
        if not (v.startswith('http://') or v.startswith('https://')):
            raise ValueError('URL必须以http://或https://开头')
        return v


class LoginTargetUpdate(BaseModel):
    """更新登录目标的请求模型"""
    name: Optional[str] = Field(None, max_length=255, description="目标名称")
    description: Optional[str] = Field(None, max_length=1000, description="目标描述")
    priority: Optional[LoginTargetPriority] = Field(None, description="任务优先级")
    enable_probe: Optional[bool] = Field(None, description="是否启用试探性交互")
    custom_headers: Optional[Dict[str, str]] = Field(None, description="自定义请求头")
    timeout_seconds: Optional[int] = Field(None, ge=5, le=300, description="超时时间（秒）")
    max_retries: Optional[int] = Field(None, ge=0, le=10, description="最大重试次数")


class LoginTargetResponse(BaseModel):
    """登录目标响应模型"""
    id: int = Field(..., description="目标ID")
    url: str = Field(..., description="登录页面URL")
    name: Optional[str] = Field(None, description="目标名称")
    description: Optional[str] = Field(None, description="目标描述")
    status: LoginTargetStatus = Field(..., description="分析状态")
    priority: LoginTargetPriority = Field(..., description="任务优先级")
    enable_probe: bool = Field(..., description="是否启用试探性交互")
    progress_percentage: float = Field(..., description="分析进度百分比")
    current_step: Optional[str] = Field(None, description="当前分析步骤")
    created_at: datetime = Field(..., description="创建时间")
    updated_at: datetime = Field(..., description="更新时间")
    started_at: Optional[datetime] = Field(None, description="开始分析时间")
    completed_at: Optional[datetime] = Field(None, description="完成分析时间")
    retry_count: int = Field(..., description="重试次数")
    max_retries: int = Field(..., description="最大重试次数")
    
    class Config:
        from_attributes = True


class LoginTargetList(BaseModel):
    """登录目标列表响应模型"""
    items: list[LoginTargetResponse] = Field(..., description="目标列表")
    total: int = Field(..., description="总数量")
    page: int = Field(..., description="当前页码")
    size: int = Field(..., description="每页大小")
    pages: int = Field(..., description="总页数")