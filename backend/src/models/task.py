"""
测试任务数据模型
"""
from pydantic import BaseModel, Field, validator
from typing import Optional
from datetime import datetime
from enum import Enum


class TaskStatus(str, Enum):
    """任务状态枚举"""
    PENDING = "pending"      # 等待中
    RUNNING = "running"      # 运行中
    COMPLETED = "completed"  # 已完成
    FAILED = "failed"        # 失败
    STOPPED = "stopped"      # 已停止


class TestTaskBase(BaseModel):
    """测试任务基础模型"""
    website_id: int = Field(..., gt=0, description="网站ID")
    dictionary_id: Optional[int] = Field(None, gt=0, description="密码字典ID")
    username: Optional[str] = Field(None, description="测试用户名")
    
    # 任务配置
    timeout_config: Optional[int] = Field(30, gt=0, le=300, description="超时时间（秒）")
    retry_count: Optional[int] = Field(3, ge=0, le=10, description="重试次数")
    delay_between_requests: Optional[float] = Field(1.0, ge=0.1, le=60.0, description="请求间延迟（秒）")
    max_concurrent_requests: Optional[int] = Field(1, ge=1, le=10, description="最大并发请求数")
    screenshot_on_success: Optional[bool] = Field(False, description="成功时是否截图")
    screenshot_on_failure: Optional[bool] = Field(True, description="失败时是否截图")


class TestTaskCreate(TestTaskBase):
    """创建测试任务的请求模型"""
    pass


class TestTaskUpdate(BaseModel):
    """更新测试任务的请求模型"""
    username: Optional[str] = Field(None, description="测试用户名")


class TestTask(TestTaskBase):
    """测试任务响应模型"""
    id: int
    status: TaskStatus
    progress: int = Field(0, ge=0, le=100, description="任务进度百分比")
    total_passwords: int = Field(0, ge=0, description="总密码数")
    successful_passwords: int = Field(0, ge=0, description="成功密码数")
    started_at: Optional[datetime] = Field(None, description="开始时间")
    completed_at: Optional[datetime] = Field(None, description="完成时间")
    created_at: datetime = Field(..., description="创建时间")
    
    # 关联信息
    website_name: Optional[str] = Field(None, description="网站名称")
    website_url: Optional[str] = Field(None, description="网站URL")
    dictionary_name: Optional[str] = Field(None, description="字典名称")
    
    # 任务配置
    config: Optional[dict] = Field(None, description="任务详细配置")
    
    class Config:
        from_attributes = True


class TestTaskList(BaseModel):
    """测试任务列表响应模型"""
    tasks: list[TestTask]
    total: int
    skip: int
    limit: int


class TestResult(BaseModel):
    """测试结果模型"""
    id: int
    task_id: int
    password: str = Field(..., description="测试密码")
    result: str = Field(..., pattern="^(success|failure)$", description="测试结果")
    screenshot_path: Optional[str] = Field(None, description="截图路径")
    response_time: Optional[float] = Field(None, ge=0, description="响应时间（毫秒）")
    error_message: Optional[str] = Field(None, description="错误信息")
    tested_at: datetime = Field(..., description="测试时间")
    
    class Config:
        from_attributes = True


class TestResultList(BaseModel):
    """测试结果列表响应模型"""
    task_id: int
    results: list[TestResult]
    total: int
    skip: int
    limit: int


class TaskStatistics(BaseModel):
    """任务统计模型"""
    success_count: int = Field(0, ge=0, description="成功次数")
    failure_count: int = Field(0, ge=0, description="失败次数")
    avg_response_time: Optional[float] = Field(None, ge=0, description="平均响应时间")
    min_response_time: Optional[float] = Field(None, ge=0, description="最小响应时间")
    max_response_time: Optional[float] = Field(None, ge=0, description="最大响应时间")


class TaskSummary(BaseModel):
    """任务摘要模型"""
    task_id: int
    website_name: Optional[str]
    dictionary_name: Optional[str]
    status: TaskStatus
    progress: int
    total_passwords: int
    successful_passwords: int
    tested_passwords: int
    success_count: int
    failure_count: int
    success_rate: float = Field(..., ge=0, le=100, description="成功率")
    execution_time_seconds: Optional[float] = Field(None, ge=0, description="执行时间")
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    result_statistics: dict[str, TaskStatistics]


class TaskConfig(BaseModel):
    """任务详细配置模型"""
    browser_config: str = Field(..., description="浏览器配置JSON")
    timeout_config: int = Field(..., gt=0, description="超时配置")
    retry_count: int = Field(..., ge=0, description="重试次数")
    delay_between_requests: float = Field(..., ge=0, description="请求间延迟")
    max_concurrent_requests: int = Field(..., ge=1, description="最大并发请求数")
    screenshot_on_success: bool = Field(..., description="成功时是否截图")
    screenshot_on_failure: bool = Field(..., description="失败时是否截图")