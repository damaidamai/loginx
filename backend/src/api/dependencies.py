"""
FastAPI应用依赖注入模块
提供数据库会话、认证、日志等通用依赖注入功能
"""

import logging
from typing import Optional, Generator, Dict, Any
from contextlib import contextmanager
from functools import lru_cache
import hashlib
import secrets
from datetime import datetime, timezone, timedelta

from fastapi import Depends, HTTPException, status, Header, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel

from ..database.connection import DatabaseConnection, get_db_connection, get_db_status, check_db_health
from ..core.config import get_settings
from ..core.logging import get_logger
from ..models import BaseModel as DBBaseModel

logger = get_logger(__name__)
settings = get_settings()

# 安全配置
security = HTTPBearer(auto_error=False)

class SessionInfo(BaseModel):
    """会话信息"""
    session_id: str
    user_id: Optional[str] = None
    created_at: datetime
    last_accessed: datetime
    expires_at: datetime
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    is_authenticated: bool = False

class UserInfo(BaseModel):
    """用户信息（简化版本，因为是单用户应用）"""
    user_id: str = "admin"
    username: str = "admin"
    role: str = "admin"
    permissions: list = ["all"]
    created_at: datetime

# 内存中的会话存储（生产环境应该使用Redis等）
_sessions: Dict[str, SessionInfo] = {}
_session_cleanup_interval = timedelta(hours=1)

class AuthManager:
    """认证管理器（简化版本，用于单用户应用）"""
    
    def __init__(self):
        self.admin_token = self._generate_admin_token()
        self.default_password_hash = self._hash_password("admin123")
        logger.info("认证管理器已初始化")
    
    def _generate_admin_token(self) -> str:
        """生成管理员令牌"""
        return secrets.token_urlsafe(32)
    
    def _hash_password(self, password: str) -> str:
        """密码哈希"""
        return hashlib.sha256(password.encode()).hexdigest()
    
    def verify_password(self, password: str, password_hash: str) -> bool:
        """验证密码"""
        return self._hash_password(password) == password_hash
    
    def create_session(self, request: Request, session_id: Optional[str] = None) -> SessionInfo:
        """创建会话"""
        if not session_id:
            session_id = secrets.token_urlsafe(32)
        
        now = datetime.now(timezone.utc)
        expires_at = now + timedelta(hours=24)  # 24小时过期
        
        session = SessionInfo(
            session_id=session_id,
            user_id="admin",
            created_at=now,
            last_accessed=now,
            expires_at=expires_at,
            ip_address=request.client.host if request.client else None,
            user_agent=request.headers.get("user-agent"),
            is_authenticated=True
        )
        
        _sessions[session_id] = session
        logger.info(f"创建新会话: {session_id}")
        
        return session
    
    def validate_session(self, session_id: str) -> Optional[SessionInfo]:
        """验证会话"""
        if session_id not in _sessions:
            return None
        
        session = _sessions[session_id]
        
        # 检查是否过期
        if datetime.now(timezone.utc) > session.expires_at:
            del _sessions[session_id]
            logger.info(f"会话已过期: {session_id}")
            return None
        
        # 更新最后访问时间
        session.last_accessed = datetime.now(timezone.utc)
        return session
    
    def invalidate_session(self, session_id: str) -> bool:
        """使会话失效"""
        if session_id in _sessions:
            del _sessions[session_id]
            logger.info(f"会话已失效: {session_id}")
            return True
        return False
    
    def cleanup_expired_sessions(self):
        """清理过期会话"""
        now = datetime.now(timezone.utc)
        expired_sessions = []
        
        for session_id, session in _sessions.items():
            if now > session.expires_at:
                expired_sessions.append(session_id)
        
        for session_id in expired_sessions:
            del _sessions[session_id]
        
        if expired_sessions:
            logger.info(f"清理了 {len(expired_sessions)} 个过期会话")

# 全局认证管理器实例
auth_manager = AuthManager()

def get_database() -> DatabaseConnection:
    """
    获取数据库连接依赖
    
    Returns:
        DatabaseConnection: 数据库连接实例
    """
    return get_db_connection()

@contextmanager
def get_db_session():
    """
    获取数据库会话上下文管理器
    
    Yields:
        DatabaseConnection: 数据库连接实例
    """
    db = get_db_connection()
    try:
        yield db
    except Exception as e:
        logger.error(f"数据库会话错误: {e}")
        raise

def verify_database_health():
    """
    验证数据库健康状态
    
    Raises:
        HTTPException: 如果数据库不健康
    """
    if not check_db_health():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="数据库连接异常，请稍后重试"
        )

def get_current_session(
    request: Request,
    authorization: Optional[HTTPAuthorizationCredentials] = Depends(security),
    x_session_id: Optional[str] = Header(None, description="会话ID")
) -> SessionInfo:
    """
    获取当前会话信息
    
    Args:
        request: FastAPI请求对象
        authorization: HTTP授权凭据
        x_session_id: 会话ID头部
        
    Returns:
        SessionInfo: 会话信息
        
    Raises:
        HTTPException: 认证失败时抛出异常
    """
    # 对于开发和测试环境，可以跳过认证
    if settings.debug and settings.skip_auth:
        return auth_manager.create_session(request, "debug-session")
    
    # 尝试从会话ID获取会话
    session_id = x_session_id
    if session_id:
        session = auth_manager.validate_session(session_id)
        if session:
            return session
    
    # 尝试从Bearer token获取会话
    if authorization and authorization.credentials:
        token = authorization.credentials
        
        # 如果是管理员令牌，创建新会话
        if token == auth_manager.admin_token:
            return auth_manager.create_session(request)
        
        # 如果是会话ID，验证会话
        session = auth_manager.validate_session(token)
        if session:
            return session
        
        # 令牌无效
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="无效的认证令牌",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # 没有认证信息，在开发环境下创建临时会话
    if settings.debug:
        return auth_manager.create_session(request, "temp-session")
    
    # 生产环境要求认证
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="需要提供认证信息",
        headers={"WWW-Authenticate": "Bearer"},
    )

def get_current_user(
    session: SessionInfo = Depends(get_current_session)
) -> UserInfo:
    """
    获取当前用户信息
    
    Args:
        session: 会话信息
        
    Returns:
        UserInfo: 用户信息
    """
    if not session.is_authenticated:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户未认证"
        )
    
    return UserInfo(
        user_id=session.user_id or "admin",
        username="admin",
        role="admin",
        permissions=["all"],
        created_at=session.created_at
    )

def require_permissions(required_permissions: list):
    """
    权限检查装饰器工厂
    
    Args:
        required_permissions: 需要的权限列表
        
    Returns:
        依赖注入函数
    """
    def permission_checker(
        user: UserInfo = Depends(get_current_user)
    ) -> UserInfo:
        """
        检查用户权限
        
        Args:
            user: 用户信息
            
        Returns:
            UserInfo: 用户信息
            
        Raises:
            HTTPException: 权限不足时抛出异常
        """
        # 如果用户拥有所有权限
        if "all" in user.permissions:
            return user
        
        # 检查是否具有所需权限
        for permission in required_permissions:
            if permission not in user.permissions:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"权限不足，需要权限: {permission}"
                )
        
        return user
    
    return permission_checker

def get_logger_dependency():
    """
    获取日志记录器依赖
    
    Returns:
        logging.Logger: 日志记录器
    """
    return get_logger(__name__)

def get_request_context(
    request: Request,
    session: Optional[SessionInfo] = Depends(get_current_session)
) -> Dict[str, Any]:
    """
    获取请求上下文信息
    
    Args:
        request: FastAPI请求对象
        session: 会话信息
        
    Returns:
        Dict[str, Any]: 请求上下文信息
    """
    return {
        "request_id": getattr(request.state, "request_id", None),
        "method": request.method,
        "url": str(request.url),
        "headers": dict(request.headers),
        "client_ip": request.client.host if request.client else None,
        "user_agent": request.headers.get("user-agent"),
        "session_id": session.session_id if session else None,
        "user_id": session.user_id if session else None,
        "timestamp": datetime.now(timezone.utc).isoformat()
    }

class PaginationParams(BaseModel):
    """分页参数"""
    skip: int = 0
    limit: int = 50
    
    @property
    def offset(self) -> int:
        return self.skip
    
    @property
    def page_size(self) -> int:
        return min(self.limit, 100)  # 最大100条

def get_pagination_params(
    skip: int = 0,
    limit: int = 50
) -> PaginationParams:
    """
    获取分页参数
    
    Args:
        skip: 跳过的记录数
        limit: 返回的记录数
        
    Returns:
        PaginationParams: 分页参数
    """
    return PaginationParams(skip=skip, limit=limit)

class QueryParams(BaseModel):
    """查询参数"""
    search: Optional[str] = None
    sort_by: Optional[str] = None
    sort_order: str = "asc"
    
    def validate_sort_order(self):
        """验证排序方向"""
        if self.sort_order not in ["asc", "desc"]:
            self.sort_order = "asc"

def get_query_params(
    search: Optional[str] = None,
    sort_by: Optional[str] = None,
    sort_order: str = "asc"
) -> QueryParams:
    """
    获取查询参数
    
    Args:
        search: 搜索关键字
        sort_by: 排序字段
        sort_order: 排序方向
        
    Returns:
        QueryParams: 查询参数
    """
    params = QueryParams(search=search, sort_by=sort_by, sort_order=sort_order)
    params.validate_sort_order()
    return params

def get_system_status() -> Dict[str, Any]:
    """
    获取系统状态信息
    
    Returns:
        Dict[str, Any]: 系统状态信息
    """
    try:
        db_status = get_db_status()
        
        return {
            "status": "运行中",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "version": settings.app_version,
            "environment": "development" if settings.debug else "production",
            "database": db_status,
            "sessions": {
                "active_count": len(_sessions),
                "cleanup_interval": str(_session_cleanup_interval)
            }
        }
    except Exception as e:
        logger.error(f"获取系统状态失败: {e}")
        return {
            "status": "错误",
            "error": str(e),
            "timestamp": datetime.now(timezone.utc).isoformat()
        }

# 依赖注入别名，便于使用
DatabaseDep = Depends(get_database)
SessionDep = Depends(get_current_session)
UserDep = Depends(get_current_user)
LoggerDep = Depends(get_logger_dependency)
PaginationDep = Depends(get_pagination_params)
QueryDep = Depends(get_query_params)
RequestContextDep = Depends(get_request_context)