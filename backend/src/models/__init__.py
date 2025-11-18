"""
数据模型模块初始化

此模块定义了基础数据模型类和所有数据模型的统一访问接口。

作者: LoginX开发团队
版本: 1.0.0
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict

from sqlalchemy import DateTime, Boolean, String
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import Mapped, mapped_column
from pydantic import BaseModel


# 声明式基类
Base = declarative_base()


class TimestampMixin:
    """时间戳混入类 - 为模型提供创建和更新时间戳"""
    
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=datetime.utcnow,
        nullable=False,
        comment="创建时间"
    )
    
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False,
        comment="更新时间"
    )


class SoftDeleteMixin:
    """软删除混入类 - 为模型提供软删除功能"""
    
    deleted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="删除时间"
    )
    
    is_deleted: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        comment="是否已删除"
    )


class SerializationMixin:
    """序列化混入类 - 为模型提供序列化功能"""
    
    def to_dict(self, exclude: set[str] | None = None) -> Dict[str, Any]:
        """转换为字典"""
        exclude = exclude or set()
        result = {}
        
        for column in self.__table__.columns:
            if column.name not in exclude:
                value = getattr(self, column.name)
                if isinstance(value, datetime):
                    value = value.isoformat()
                result[column.name] = value
        
        return result
    
    def to_response_dict(self) -> Dict[str, Any]:
        """转换为API响应字典"""
        exclude = {"deleted_at"}
        return self.to_dict(exclude=exclude)


# 现在导入具体的模型类
from .login_target import (
    LoginTarget,
    LoginTargetStatus,
    LoginTargetPriority,
    LoginTargetCreate,
    LoginTargetUpdate,
    LoginTargetResponse,
    LoginTargetList,
)

from .analysis_result import (
    AnalysisResult,
    FormFieldType,
    CaptchaType,
    AnalysisSuitability,
    FormFieldInfo,
    CaptchaInfo,
    AnalysisResultCreate,
    AnalysisResultResponse,
    AnalysisSummary,
)

__all__ = [
    # 基础类
    "Base",
    "TimestampMixin",
    "SoftDeleteMixin", 
    "SerializationMixin",
    
    # LoginTarget相关
    "LoginTarget",
    "LoginTargetStatus", 
    "LoginTargetPriority",
    "LoginTargetCreate",
    "LoginTargetUpdate",
    "LoginTargetResponse",
    "LoginTargetList",
    
    # AnalysisResult相关
    "AnalysisResult",
    "FormFieldType",
    "CaptchaType",
    "AnalysisSuitability",
    "FormFieldInfo",
    "CaptchaInfo",
    "AnalysisResultCreate",
    "AnalysisResultResponse",
    "AnalysisSummary",
]