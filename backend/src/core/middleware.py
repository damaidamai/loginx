"""
FastAPI中间件系统
提供CORS、异常处理、日志、请求追踪等功能
"""

import time
import uuid
import gzip
import json
from typing import Dict, Any, Optional, Callable, List
from datetime import datetime, timezone

from fastapi import FastAPI, Request, Response, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp
from starlette.responses import StreamingResponse

from ..core.config import get_settings
from ..core.logging import get_logger, get_structured_logger
from ..core.exceptions import LoginXException, create_error_response
from ..api.dependencies import get_system_status

logger = get_logger(__name__)
structured_logger = get_structured_logger(__name__)
settings = get_settings()

class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """请求日志中间件"""
    
    def __init__(self, app: ASGIApp, log_requests: bool = True, log_responses: bool = True):
        super().__init__(app)
        self.log_requests = log_requests
        self.log_responses = log_responses
        self._excluded_paths = {"/health", "/metrics", "/favicon.ico"}
        self._max_body_size = 10 * 1024  # 10KB
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """处理请求并记录日志"""
        
        # 跳过健康检查等路径
        if request.url.path in self._excluded_paths:
            return await call_next(request)
        
        # 生成请求ID
        request_id = str(uuid.uuid4())
        request.state.request_id = request_id
        
        # 记录请求开始时间
        start_time = time.time()
        
        # 获取请求信息
        request_info = await self._get_request_info(request)
        request_info["request_id"] = request_id
        
        # 记录请求日志
        if self.log_requests:
            structured_logger.info(
                "收到HTTP请求",
                method=request_info["method"],
                url=request_info["url"],
                user_agent=request_info["user_agent"],
                client_ip=request_info["client_ip"],
                request_id=request_id
            )
        
        # 处理请求
        try:
            response = await call_next(request)
            
            # 计算处理时间
            process_time = time.time() - start_time
            
            # 记录响应日志
            if self.log_responses:
                response_info = await self._get_response_info(response, process_time)
                response_info["request_id"] = request_id
                
                log_level = "warning" if response.status_code >= 400 else "info"
                getattr(structured_logger, log_level)(
                    "HTTP请求处理完成",
                    status_code=response_info["status_code"],
                    process_time=response_info["process_time"],
                    content_length=response_info["content_length"],
                    request_id=request_id
                )
            
            # 添加响应头
            response.headers["X-Request-ID"] = request_id
            response.headers["X-Process-Time"] = str(round(process_time, 3))
            
            return response
            
        except Exception as e:
            process_time = time.time() - start_time
            
            structured_logger.error(
                "HTTP请求处理异常",
                error=str(e),
                error_type=type(e).__name__,
                process_time=round(process_time, 3),
                request_id=request_id,
                exc_info=True
            )
            
            # 重新抛出异常，让异常处理器处理
            raise
    
    async def _get_request_info(self, request: Request) -> Dict[str, Any]:
        """获取请求信息"""
        info = {
            "method": request.method,
            "url": str(request.url),
            "path": request.url.path,
            "query_params": str(request.query_params) if request.query_params else None,
            "client_ip": self._get_client_ip(request),
            "user_agent": request.headers.get("user-agent"),
            "content_type": request.headers.get("content-type"),
            "content_length": request.headers.get("content-length"),
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        
        # 尝试获取请求体（仅对小请求）
        try:
            if "content-length" in request.headers:
                content_length = int(request.headers["content-length"])
                if content_length <= self._max_body_size:
                    body = await request.body()
                    if body:
                        # 尝试解析JSON
                        try:
                            body_data = json.loads(body.decode())
                            info["body"] = json.dumps(body_data, ensure_ascii=False)[:500]
                        except:
                            info["body"] = body.decode(errors="ignore")[:500]
        except Exception:
            pass
        
        return info
    
    async def _get_response_info(self, response: Response, process_time: float) -> Dict[str, Any]:
        """获取响应信息"""
        info = {
            "status_code": response.status_code,
            "content_type": response.headers.get("content-type"),
            "content_length": response.headers.get("content-length"),
            "process_time": round(process_time, 3),
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        
        return info
    
    def _get_client_ip(self, request: Request) -> str:
        """获取客户端IP地址"""
        # 检查代理头
        forwarded_for = request.headers.get("x-forwarded-for")
        if forwarded_for:
            return forwarded_for.split(",")[0].strip()
        
        real_ip = request.headers.get("x-real-ip")
        if real_ip:
            return real_ip
        
        # 返回直连IP
        return request.client.host if request.client else "unknown"

class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """安全头中间件"""
    
    def __init__(self, app: ASGIApp):
        super().__init__(app)
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """添加安全响应头"""
        response = await call_next(request)
        
        # 添加安全头
        security_headers = {
            "X-Content-Type-Options": "nosniff",
            "X-Frame-Options": "DENY",
            "X-XSS-Protection": "1; mode=block",
            "Referrer-Policy": "strict-origin-when-cross-origin",
            "Content-Security-Policy": (
                "default-src 'self'; "
                "script-src 'self' 'unsafe-inline' 'unsafe-eval'; "
                "style-src 'self' 'unsafe-inline'; "
                "img-src 'self' data: https:; "
                "connect-src 'self' ws: wss:; "
                "font-src 'self' data:; "
                "object-src 'none'; "
                "base-uri 'self'; "
                "form-action 'self'"
            ),
        }
        
        # 在开发环境中放宽一些安全限制
        if settings.debug:
            security_headers.pop("Content-Security-Policy", None)
        
        for header, value in security_headers.items():
            response.headers[header] = value
        
        return response

class RateLimitMiddleware(BaseHTTPMiddleware):
    """频率限制中间件"""
    
    def __init__(self, app: ASGIApp, requests_per_minute: int = 60, burst_size: int = 10):
        super().__init__(app)
        self.requests_per_minute = requests_per_minute
        self.burst_size = burst_size
        self._client_requests: Dict[str, List[float]] = {}
        self._cleanup_interval = 300  # 5分钟
        self._last_cleanup = time.time()
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """检查并执行频率限制"""
        client_ip = self._get_client_ip(request)
        
        # 清理过期记录
        self._cleanup_expired_records()
        
        # 检查频率限制
        if not self._check_rate_limit(client_ip):
            raise HTTPException(
                status_code=429,
                detail="请求频率过高，请稍后重试",
                headers={
                    "Retry-After": "60",
                    "X-RateLimit-Limit": str(self.requests_per_minute),
                    "X-RateLimit-Remaining": "0",
                    "X-RateLimit-Reset": str(int(time.time()) + 60)
                }
            )
        
        response = await call_next(request)
        
        # 添加频率限制响应头
        current_count = len(self._client_requests.get(client_ip, []))
        remaining = max(0, self.requests_per_minute - current_count)
        
        response.headers["X-RateLimit-Limit"] = str(self.requests_per_minute)
        response.headers["X-RateLimit-Remaining"] = str(remaining)
        response.headers["X-RateLimit-Reset"] = str(int(time.time()) + 60)
        
        return response
    
    def _get_client_ip(self, request: Request) -> str:
        """获取客户端IP地址"""
        forwarded_for = request.headers.get("x-forwarded-for")
        if forwarded_for:
            return forwarded_for.split(",")[0].strip()
        
        real_ip = request.headers.get("x-real-ip")
        if real_ip:
            return real_ip
        
        return request.client.host if request.client else "unknown"
    
    def _check_rate_limit(self, client_ip: str) -> bool:
        """检查是否超过频率限制"""
        now = time.time()
        
        if client_ip not in self._client_requests:
            self._client_requests[client_ip] = []
        
        # 移除一分钟前的请求
        minute_ago = now - 60
        self._client_requests[client_ip] = [
            req_time for req_time in self._client_requests[client_ip]
            if req_time > minute_ago
        ]
        
        # 检查当前请求数量
        if len(self._client_requests[client_ip]) >= self.requests_per_minute:
            return False
        
        # 记录当前请求
        self._client_requests[client_ip].append(now)
        return True
    
    def _cleanup_expired_records(self):
        """清理过期的请求记录"""
        now = time.time()
        
        if now - self._last_cleanup < self._cleanup_interval:
            return
        
        expired_clients = []
        for client_ip, requests in self._client_requests.items():
            # 移除5分钟前的记录
            five_minutes_ago = now - 300
            self._client_requests[client_ip] = [
                req_time for req_time in requests
                if req_time > five_minutes_ago
            ]
            
            # 如果客户端没有近期请求，标记为过期
            if not self._client_requests[client_ip]:
                expired_clients.append(client_ip)
        
        # 清理过期的客户端
        for client_ip in expired_clients:
            del self._client_requests[client_ip]
        
        self._last_cleanup = now

class CompressionMiddleware(BaseHTTPMiddleware):
    """响应压缩中间件"""
    
    def __init__(self, app: ASGIApp, minimum_size: int = 1024):
        super().__init__(app)
        self.minimum_size = minimum_size
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """根据请求决定是否压缩响应"""
        response = await call_next(request)
        
        # 检查客户端是否支持压缩
        accept_encoding = request.headers.get("accept-encoding", "")
        if "gzip" not in accept_encoding.lower():
            return response
        
        # 检查响应大小
        content_length = response.headers.get("content-length")
        if content_length and int(content_length) < self.minimum_size:
            return response
        
        # 检查响应类型
        content_type = response.headers.get("content-type", "")
        compressible_types = [
            "application/json",
            "text/html",
            "text/css",
            "text/javascript",
            "application/javascript",
            "text/plain"
        ]
        
        if not any(compressible_type in content_type for compressible_type in compressible_types):
            return response
        
        # 执行压缩
        return self._compress_response(response)
    
    def _compress_response(self, response: Response) -> Response:
        """压缩响应内容"""
        try:
            # 读取响应体
            if hasattr(response, "body"):
                body = response.body
            else:
                # 对于流式响应，暂不压缩
                return response
            
            # 压缩内容
            compressed_body = gzip.compress(body)
            
            # 更新响应
            response.body = compressed_body
            response.headers["content-encoding"] = "gzip"
            response.headers["content-length"] = str(len(compressed_body))
            
            return response
            
        except Exception as e:
            logger.warning(f"响应压缩失败: {e}")
            return response

class ErrorHandlingMiddleware(BaseHTTPMiddleware):
    """统一错误处理中间件"""
    
    def __init__(self, app: ASGIApp, include_details: bool = False):
        super().__init__(app)
        self.include_details = include_details
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """统一处理应用异常"""
        try:
            return await call_next(request)
            
        except LoginXException as e:
            # 处理应用自定义异常
            logger.error(f"应用异常: {e.error_code} - {e.message}", exc_info=True)
            
            return create_error_response(
                error_code=e.error_code,
                message=e.message,
                status_code=400,
                details=e.details if self.include_details else None
            )
            
        except HTTPException as e:
            # 处理HTTP异常
            logger.warning(f"HTTP异常: {e.status_code} - {e.detail}")
            
            return create_error_response(
                error_code=f"HTTP_{e.status_code}",
                message=e.detail,
                status_code=e.status_code
            )
            
        except Exception as e:
            # 处理未预期的异常
            logger.error(f"未处理的异常: {type(e).__name__} - {str(e)}", exc_info=True)
            
            error_message = "服务器内部错误，请联系管理员"
            if settings.debug and self.include_details:
                error_message = f"{type(e).__name__}: {str(e)}"
            
            return create_error_response(
                error_code="INTERNAL_SERVER_ERROR",
                message=error_message,
                status_code=500
            )

def setup_middleware(app: FastAPI) -> None:
    """
    设置应用中间件
    
    Args:
        app: FastAPI应用实例
    """
    # CORS中间件（最先设置）
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # 受信任主机中间件
    if not settings.debug:
        app.add_middleware(
            TrustedHostMiddleware,
            allowed_hosts=["localhost", "127.0.0.1", "*.loginx.com"]
        )
    
    # 安全头中间件
    app.add_middleware(SecurityHeadersMiddleware)
    
    # 频率限制中间件
    if settings.enable_rate_limit:
        app.add_middleware(
            RateLimitMiddleware,
            requests_per_minute=getattr(settings, 'rate_limit_per_minute', 60),
            burst_size=getattr(settings, 'rate_limit_burst_size', 10)
        )
    
    # 请求日志中间件
    app.add_middleware(
        RequestLoggingMiddleware,
        log_requests=True,
        log_responses=True
    )
    
    # 压缩中间件
    app.add_middleware(GZipMiddleware, minimum_size=1000)
    
    # 错误处理中间件（最后设置，最外层）
    app.add_middleware(
        ErrorHandlingMiddleware,
        include_details=settings.debug
    )
    
    logger.info("中间件系统设置完成")

# 导出中间件类
__all__ = [
    'RequestLoggingMiddleware',
    'SecurityHeadersMiddleware', 
    'RateLimitMiddleware',
    'CompressionMiddleware',
    'ErrorHandlingMiddleware',
    'setup_middleware'
]