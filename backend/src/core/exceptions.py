"""
异常处理和错误响应
"""
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)

class LoginXException(Exception):
    """LoginX应用基础异常"""
    
    def __init__(self, message: str, error_code: str = None, details: Dict[str, Any] = None):
        self.message = message
        self.error_code = error_code or "UNKNOWN_ERROR"
        self.details = details or {}
        super().__init__(self.message)

class DatabaseException(LoginXException):
    """数据库异常"""
    
    def __init__(self, message: str, details: Dict[str, Any] = None):
        super().__init__(message, "DATABASE_ERROR", details)

class BrowserException(LoginXException):
    """浏览器自动化异常"""
    
    def __init__(self, message: str, details: Dict[str, Any] = None):
        super().__init__(message, "BROWSER_ERROR", details)

class ValidationException(LoginXException):
    """数据验证异常"""
    
    def __init__(self, message: str, details: Dict[str, Any] = None):
        super().__init__(message, "VALIDATION_ERROR", details)

class TaskException(LoginXException):
    """任务执行异常"""
    
    def __init__(self, message: str, details: Dict[str, Any] = None):
        super().__init__(message, "TASK_ERROR", details)

class ResourceNotFoundException(LoginXException):
    """资源未找到异常"""
    
    def __init__(self, resource_type: str, resource_id: str):
        message = f"{resource_type} '{resource_id}' 未找到"
        super().__init__(message, "RESOURCE_NOT_FOUND")

class ResourceConflictException(LoginXException):
    """资源冲突异常"""
    
    def __init__(self, resource_type: str, conflict_details: str):
        message = f"{resource_type} 存在冲突: {conflict_details}"
        super().__init__(message, "RESOURCE_CONFLICT")

class RateLimitException(LoginXException):
    """频率限制异常"""
    
    def __init__(self, message: str = "请求频率过高，请稍后重试"):
        super().__init__(message, "RATE_LIMIT_EXCEEDED")

async def loginx_exception_handler(request: Request, exc: LoginXException):
    """LoginX异常处理器"""
    logger.error(f"LoginX异常: {exc.error_code} - {exc.message}")
    
    if exc.details:
        logger.error(f"异常详情: {exc.details}")
    
    return JSONResponse(
        status_code=400,
        content={
            "success": False,
            "error": {
                "code": exc.error_code,
                "message": exc.message,
                "details": exc.details
            }
        }
    )

async def http_exception_handler(request: Request, exc: HTTPException):
    """HTTP异常处理器"""
    logger.warning(f"HTTP异常: {exc.status_code} - {exc.detail}")
    
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "error": {
                "code": f"HTTP_{exc.status_code}",
                "message": exc.detail
            }
        }
    )

async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """请求验证异常处理器"""
    logger.warning(f"请求验证错误: {exc.errors()}")
    
    errors = []
    for error in exc.errors():
        field = ".".join(str(loc) for loc in error["loc"])
        errors.append({
            "field": field,
            "message": error["msg"],
            "type": error["type"]
        })
    
    return JSONResponse(
        status_code=422,
        content={
            "success": False,
            "error": {
                "code": "VALIDATION_ERROR",
                "message": "请求参数验证失败",
                "details": {"errors": errors}
            }
        }
    )

async def general_exception_handler(request: Request, exc: Exception):
    """通用异常处理器"""
    logger.error(f"未处理的异常: {type(exc).__name__} - {str(exc)}", exc_info=True)
    
    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "error": {
                "code": "INTERNAL_SERVER_ERROR",
                "message": "服务器内部错误，请联系管理员"
            }
        }
    )

def setup_exception_handlers(app: FastAPI):
    """设置异常处理器"""
    
    # 自定义异常处理器
    app.add_exception_handler(LoginXException, loginx_exception_handler)
    
    # FastAPI内置异常处理器
    app.add_exception_handler(HTTPException, http_exception_handler)
    app.add_exception_handler(StarletteHTTPException, http_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    
    # 通用异常处理器（最后注册）
    app.add_exception_handler(Exception, general_exception_handler)

def create_error_response(error_code: str, message: str, status_code: int = 400, details: Dict[str, Any] = None) -> JSONResponse:
    """
    创建标准错误响应
    
    Args:
        error_code: 错误代码
        message: 错误消息
        status_code: HTTP状态码
        details: 错误详情
        
    Returns:
        JSONResponse: 错误响应
    """
    return JSONResponse(
        status_code=status_code,
        content={
            "success": False,
            "error": {
                "code": error_code,
                "message": message,
                "details": details or {}
            }
        }
    )

def create_success_response(data: Any = None, message: str = "操作成功") -> Dict[str, Any]:
    """
    创建标准成功响应
    
    Args:
        data: 响应数据
        message: 成功消息
        
    Returns:
        Dict: 成功响应
    """
    return {
        "success": True,
        "message": message,
        "data": data
    }