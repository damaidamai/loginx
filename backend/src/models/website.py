"""
网站配置数据模型
"""
from pydantic import BaseModel, Field, validator
from typing import Optional
from datetime import datetime


class WebsiteBase(BaseModel):
    """网站基础模型"""
    name: str = Field(..., min_length=1, max_length=100, description="网站名称")
    url: str = Field(..., description="网站URL")
    login_selector: str = Field(..., description="登录输入框选择器")
    password_selector: str = Field(..., description="密码输入框选择器")
    submit_selector: str = Field(..., description="提交按钮选择器")
    success_indicator: Optional[str] = Field(None, description="登录成功指示器选择器")
    failure_indicator: Optional[str] = Field(None, description="登录失败指示器选择器")
    
    @validator('url')
    def validate_url(cls, v):
        """验证URL格式"""
        if not v.startswith(('http://', 'https://')):
            raise ValueError('URL必须以http://或https://开头')
        return v
    
    @validator('name')
    def validate_name(cls, v):
        """验证名称格式"""
        if not v.strip():
            raise ValueError('网站名称不能为空')
        return v.strip()


class WebsiteCreate(WebsiteBase):
    """创建网站配置的请求模型"""
    pass


class WebsiteUpdate(BaseModel):
    """更新网站配置的请求模型"""
    name: Optional[str] = Field(None, min_length=1, max_length=100, description="网站名称")
    url: Optional[str] = Field(None, description="网站URL")
    login_selector: Optional[str] = Field(None, description="登录输入框选择器")
    password_selector: Optional[str] = Field(None, description="密码输入框选择器")
    submit_selector: Optional[str] = Field(None, description="提交按钮选择器")
    success_indicator: Optional[str] = Field(None, description="登录成功指示器选择器")
    failure_indicator: Optional[str] = Field(None, description="登录失败指示器选择器")
    
    @validator('url')
    def validate_url(cls, v):
        """验证URL格式"""
        if v and not v.startswith(('http://', 'https://')):
            raise ValueError('URL必须以http://或https://开头')
        return v
    
    @validator('name')
    def validate_name(cls, v):
        """验证名称格式"""
        if v and not v.strip():
            raise ValueError('网站名称不能为空')
        return v.strip() if v else v


class Website(WebsiteBase):
    """网站配置响应模型"""
    id: int
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class WebsiteList(BaseModel):
    """网站列表响应模型"""
    websites: list[Website]
    total: int
    skip: int
    limit: int