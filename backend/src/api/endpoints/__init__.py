"""
API端点模块 - 组织化端点结构和健康检查
包含系统健康检查、状态监控、版本信息等接口
"""

from datetime import datetime, timezone
from typing import Dict, Any, Optional
from fastapi import APIRouter, HTTPException, Depends, status, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from ..dependencies import (
    get_database,
    get_current_user,
    get_logger_dependency,
    get_system_status,
    require_permissions
)
from ...database.connection import check_db_health, get_db_status
from ...browser.playwright_manager import get_browser_pool
from ...storage.file_manager import get_file_storage_manager
from ...core.config import get_settings
from ...core.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()

# 创建路由器
router = APIRouter(prefix="/system", tags=["系统管理"])

# 响应模型
class HealthCheckResponse(BaseModel):
    """健康检查响应"""
    status: str = Field(..., description="系统状态")
    timestamp: datetime = Field(..., description="检查时间")
    version: str = Field(..., description="应用版本")
    uptime: str = Field(..., description="运行时间")
    services: Dict[str, Any] = Field(..., description="服务状态")

class SystemStatusResponse(BaseModel):
    """系统状态响应"""
    system: Dict[str, Any] = Field(..., description="系统信息")
    database: Dict[str, Any] = Field(..., description="数据库状态")
    browser: Dict[str, Any] = Field(..., description="浏览器池状态")
    storage: Dict[str, Any] = Field(..., description="文件存储状态")
    resources: Dict[str, Any] = Field(..., description="资源使用情况")

class MetricsResponse(BaseModel):
    """指标响应"""
    timestamp: datetime = Field(..., description="时间戳")
    metrics: Dict[str, Any] = Field(..., description="系统指标")

# 启动时间记录
start_time = datetime.now(timezone.utc)

def get_uptime() -> str:
    """获取系统运行时间"""
    uptime = datetime.now(timezone.utc) - start_time
    days = uptime.days
    hours, remainder = divmod(uptime.seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    
    if days > 0:
        return f"{days}天 {hours}小时 {minutes}分钟"
    elif hours > 0:
        return f"{hours}小时 {minutes}分钟"
    elif minutes > 0:
        return f"{minutes}分钟 {seconds}秒"
    else:
        return f"{seconds}秒"

@router.get("/health", response_model=HealthCheckResponse)
async def health_check(
    detailed: bool = Query(False, description="是否返回详细信息"),
    db = Depends(get_database),
    log = Depends(get_logger_dependency)
):
    """
    系统健康检查
    
    Args:
        detailed: 是否返回详细信息
        db: 数据库连接
        log: 日志记录器
        
    Returns:
        HealthCheckResponse: 健康检查结果
    """
    try:
        log.info("执行系统健康检查")
        
        # 检查各个服务
        services = {}
        
        # 数据库健康检查
        try:
            db_healthy = check_db_health()
            services["database"] = {
                "status": "健康" if db_healthy else "异常",
                "response_time": "快速" if db_healthy else "超时"
            }
        except Exception as e:
            log.error(f"数据库健康检查失败: {e}")
            services["database"] = {
                "status": "错误",
                "error": str(e)
            }
        
        # 浏览器池健康检查
        try:
            browser_pool = get_browser_pool()
            browser_status = browser_pool.get_status()
            services["browser_pool"] = {
                "status": "运行中" if browser_status["status"] == "运行中" else "异常",
                "total_browsers": browser_status["total_browsers"],
                "available_browsers": browser_status["available_browsers"]
            }
        except Exception as e:
            log.error(f"浏览器池健康检查失败: {e}")
            services["browser_pool"] = {
                "status": "错误",
                "error": str(e)
            }
        
        # 文件存储健康检查
        try:
            storage_manager = get_file_storage_manager()
            storage_stats = storage_manager.get_storage_stats()
            services["storage"] = {
                "status": "正常",
                "total_files": storage_stats.get("total_files", 0),
                "total_size_mb": storage_stats.get("total_size_mb", 0)
            }
        except Exception as e:
            log.error(f"文件存储健康检查失败: {e}")
            services["storage"] = {
                "status": "错误",
                "error": str(e)
            }
        
        # 确定整体状态
        overall_status = "健康"
        for service in services.values():
            if service["status"] in ["异常", "错误"]:
                overall_status = "异常"
                break
        
        response = HealthCheckResponse(
            status=overall_status,
            timestamp=datetime.now(timezone.utc),
            version=settings.app_version,
            uptime=get_uptime(),
            services=services if detailed else {k: v["status"] for k, v in services.items()}
        )
        
        # 如果系统异常，返回503状态码
        if overall_status != "健康":
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=response.dict()
            )
        
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        log.error(f"健康检查异常: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="健康检查失败"
        )

@router.get("/status", response_model=SystemStatusResponse)
async def get_system_status_endpoint(
    include_resources: bool = Query(True, description="是否包含资源使用情况"),
    user = Depends(require_permissions(["system:read"]))
):
    """
    获取详细系统状态
    
    Args:
        include_resources: 是否包含资源使用情况
        user: 当前用户
        
    Returns:
        SystemStatusResponse: 系统状态信息
    """
    try:
        # 获取系统基本信息
        system_info = get_system_status()
        system_info["uptime"] = get_uptime()
        
        # 获取数据库详细状态
        db_status = get_db_status()
        
        # 获取浏览器池详细状态
        try:
            browser_pool = get_browser_pool()
            browser_status = browser_pool.get_status()
        except Exception as e:
            browser_status = {"error": str(e)}
        
        # 获取文件存储详细状态
        try:
            storage_manager = get_file_storage_manager()
            storage_status = storage_manager.get_storage_stats()
        except Exception as e:
            storage_status = {"error": str(e)}
        
        # 资源使用情况
        resources = {}
        if include_resources:
            try:
                import psutil
                
                # CPU使用率
                resources["cpu"] = {
                    "usage_percent": psutil.cpu_percent(interval=1),
                    "core_count": psutil.cpu_count(),
                    "frequency_mhz": psutil.cpu_freq()._asdict() if psutil.cpu_freq() else None
                }
                
                # 内存使用情况
                memory = psutil.virtual_memory()
                resources["memory"] = {
                    "total_gb": round(memory.total / 1024 / 1024 / 1024, 2),
                    "available_gb": round(memory.available / 1024 / 1024 / 1024, 2),
                    "used_gb": round(memory.used / 1024 / 1024 / 1024, 2),
                    "usage_percent": memory.percent
                }
                
                # 磁盘使用情况
                disk = psutil.disk_usage('/')
                resources["disk"] = {
                    "total_gb": round(disk.total / 1024 / 1024 / 1024, 2),
                    "used_gb": round(disk.used / 1024 / 1024 / 1024, 2),
                    "free_gb": round(disk.free / 1024 / 1024 / 1024, 2),
                    "usage_percent": round((disk.used / disk.total) * 100, 2)
                }
                
            except ImportError:
                resources["error"] = "需要安装psutil库"
            except Exception as e:
                resources["error"] = str(e)
        
        return SystemStatusResponse(
            system=system_info,
            database=db_status,
            browser=browser_status,
            storage=storage_status,
            resources=resources
        )
        
    except Exception as e:
        logger.error(f"获取系统状态失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="获取系统状态失败"
        )

@router.get("/version")
async def get_version():
    """
    获取应用版本信息
    
    Returns:
        Dict: 版本信息
    """
    return {
        "app_name": settings.app_name,
        "version": settings.app_version,
        "build_info": {
            "environment": "development" if settings.debug else "production",
            "python_version": "3.11+",
            "framework": "FastAPI"
        },
        "api_version": "v1",
        "timestamp": datetime.now(timezone.utc).isoformat()
    }

@router.get("/config", response_model=Dict[str, Any])
async def get_public_config(
    user = Depends(require_permissions(["system:read"]))
):
    """
    获取公开配置信息（不包含敏感信息）
    
    Args:
        user: 当前用户
        
    Returns:
        Dict: 配置信息
    """
    return {
        "app_name": settings.app_name,
        "app_description": settings.app_description,
        "debug": settings.debug,
        "cors_origins": settings.cors_origins,
        "features": {
            "rate_limit_enabled": getattr(settings, 'enable_rate_limit', False),
            "file_compression": True,
            "browser_pool": True,
            "auto_cleanup": True
        },
        "limits": {
            "max_file_size_mb": getattr(settings, 'max_file_size_mb', 100),
            "max_tasks_per_user": getattr(settings, 'max_tasks_per_user', 10),
            "rate_limit_per_minute": getattr(settings, 'rate_limit_per_minute', 60)
        }
    }

@router.post("/cleanup")
async def trigger_cleanup(
    cleanup_type: str = Query("all", description="清理类型: all, old_files, temp_files"),
    user = Depends(require_permissions(["system:write"]))
):
    """
    触发系统清理
    
    Args:
        cleanup_type: 清理类型
        user: 当前用户
        
    Returns:
        Dict: 清理结果
    """
    try:
        logger.info(f"用户 {user.username} 触发系统清理，类型: {cleanup_type}")
        
        results = {}
        
        if cleanup_type in ["all", "temp_files"]:
            # 清理临时文件
            try:
                storage_manager = get_file_storage_manager()
                temp_files = storage_manager.list_files(file_type="temp")
                cleaned_count = 0
                
                for file_info in temp_files:
                    if await storage_manager.delete_file(file_info.file_id, permanent=True):
                        cleaned_count += 1
                
                results["temp_files"] = {
                    "cleaned": cleaned_count,
                    "total": len(temp_files)
                }
            except Exception as e:
                results["temp_files"] = {"error": str(e)}
        
        if cleanup_type in ["all", "old_files"]:
            # 清理过期文件
            try:
                storage_manager = get_file_storage_manager()
                await storage_manager.cleanup_old_files()
                results["old_files"] = {"status": "completed"}
            except Exception as e:
                results["old_files"] = {"error": str(e)}
        
        return {
            "success": True,
            "cleanup_type": cleanup_type,
            "results": results,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        
    except Exception as e:
        logger.error(f"系统清理失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="系统清理失败"
        )

@router.get("/logs")
async def get_system_logs(
    level: str = Query("info", description="日志级别"),
    lines: int = Query(100, description="返回行数", le=1000),
    user = Depends(require_permissions(["system:read"]))
):
    """
    获取系统日志
    
    Args:
        level: 日志级别
        lines: 返回行数
        user: 当前用户
        
    Returns:
        Dict: 日志内容
    """
    try:
        # 这里应该从实际的日志文件读取
        # 简化版本，返回最近的日志条目
        log_entries = [
            {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "level": "INFO",
                "message": "系统运行正常",
                "module": "system"
            }
        ]
        
        return {
            "logs": log_entries[-lines:],
            "level": level.upper(),
            "total_lines": len(log_entries),
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        
    except Exception as e:
        logger.error(f"获取系统日志失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="获取系统日志失败"
        )

@router.get("/metrics", response_model=MetricsResponse)
async def get_system_metrics(
    duration: int = Query(3600, description="时间范围（秒）"),
    user = Depends(require_permissions(["system:read"]))
):
    """
    获取系统指标
    
    Args:
        duration: 时间范围（秒）
        user: 当前用户
        
    Returns:
        MetricsResponse: 系统指标
    """
    try:
        # 这里应该收集实际的系统指标
        # 简化版本，返回基本指标
        metrics = {
            "requests_per_minute": 15,
            "average_response_time_ms": 120,
            "error_rate_percent": 0.5,
            "active_tasks": 3,
            "completed_tasks_today": 25,
            "database_connections": 2,
            "browser_instances": 3,
            "storage_used_gb": 1.2
        }
        
        return MetricsResponse(
            timestamp=datetime.now(timezone.utc),
            metrics=metrics
        )
        
    except Exception as e:
        logger.error(f"获取系统指标失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="获取系统指标失败"
        )

# 错误处理器
@router.exception_handler(HTTPException)
async def http_exception_handler(request, exc: HTTPException):
    """HTTP异常处理器"""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "error": {
                "code": f"HTTP_{exc.status_code}",
                "message": exc.detail,
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
        }
    )

@router.exception_handler(Exception)
async def general_exception_handler(request, exc: Exception):
    """通用异常处理器"""
    logger.error(f"系统端点未处理异常: {type(exc).__name__} - {str(exc)}", exc_info=True)
    
    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "error": {
                "code": "INTERNAL_SERVER_ERROR",
                "message": "系统内部错误",
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
        }
    )
