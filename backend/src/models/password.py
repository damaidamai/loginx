"""
密码字典数据模型
"""
from pydantic import BaseModel, Field, validator
from typing import Optional
from datetime import datetime


class PasswordDictionaryBase(BaseModel):
    """密码字典基础模型"""
    name: str = Field(..., min_length=1, max_length=100, description="字典名称")
    description: Optional[str] = Field(None, max_length=500, description="字典描述")
    source: Optional[str] = Field(None, max_length=200, description="字典来源")
    
    @validator('name')
    def validate_name(cls, v):
        """验证名称格式"""
        if not v.strip():
            raise ValueError('字典名称不能为空')
        return v.strip()


class PasswordDictionaryCreate(PasswordDictionaryBase):
    """创建密码字典的请求模型"""
    pass


class PasswordDictionary(PasswordDictionaryBase):
    """密码字典响应模型"""
    id: int
    password_count: int = Field(0, description="密码数量")
    created_at: datetime
    
    class Config:
        from_attributes = True


class PasswordDictionaryList(BaseModel):
    """密码字典列表响应模型"""
    dictionaries: list[PasswordDictionary]
    total: int
    skip: int
    limit: int


class Password(BaseModel):
    """密码模型"""
    id: int
    dictionary_id: int
    password: str = Field(..., description="密码内容")
    strength_score: Optional[float] = Field(None, ge=0, le=1, description="密码强度评分")
    common_rank: Optional[int] = Field(None, ge=1, description="常用密码排名")
    
    class Config:
        from_attributes = True


class PasswordList(BaseModel):
    """密码列表响应模型"""
    passwords: list[Password]
    total: int
    skip: int
    limit: int


class PasswordUploadResponse(BaseModel):
    """密码上传响应模型"""
    dictionary_id: int
    uploaded_passwords: int
    unique_passwords: int