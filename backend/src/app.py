"""
LoginX 弱密码测试平台 - FastAPI 主应用
"""
from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
import logging
import uvicorn

from .api import websites, passwords, tasks, analysis
from .api.endpoints import router as system_router
from .database.connection import get_db_connection, DatabaseConnection
from .core.config import get_settings
from .core.exceptions import setup_exception_handlers
from .core.logging import setup_logging
from .core.middleware import setup_middleware
from .browser.playwright_manager import get_enhanced_playwright_manager
from .storage.file_manager import get_file_storage_manager

logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时执行
    logger.info("正在启动LoginX弱密码测试平台...")
    
    try:
        # 初始化数据库
        db_connection = get_db_connection()
        db_connection.initialize_database()
        logger.info("数据库初始化完成")
        
        # 初始化浏览器池
        try:
            browser_manager = get_enhanced_playwright_manager()
            await browser_manager.initialize()
            logger.info("浏览器池初始化完成")
        except Exception as e:
            logger.warning(f"浏览器池初始化失败（某些功能可能不可用）: {e}")
        
        # 初始化文件存储管理器
        try:
            storage_manager = get_file_storage_manager()
            storage_manager.initialize()
            logger.info("文件存储管理器初始化完成")
        except Exception as e:
            logger.warning(f"文件存储管理器初始化失败: {e}")
        
        logger.info("LoginX弱密码测试平台启动完成")
        yield
        
    except Exception as e:
        logger.error(f"应用启动失败: {e}")
        raise
    finally:
        # 关闭时执行
        logger.info("正在关闭LoginX弱密码测试平台...")
        
        # 清理浏览器池
        try:
            browser_manager = get_enhanced_playwright_manager()
            await browser_manager.cleanup()
            logger.info("浏览器池已清理")
        except Exception as e:
            logger.warning(f"清理浏览器池失败: {e}")
        
        # 清理文件存储管理器
        try:
            storage_manager = get_file_storage_manager()
            storage_manager.stop()
            logger.info("文件存储管理器已停止")
        except Exception as e:
            logger.warning(f"停止文件存储管理器失败: {e}")
        
        logger.info("LoginX弱密码测试平台已关闭")

def create_app() -> FastAPI:
    """
    创建FastAPI应用实例
    
    Returns:
        FastAPI: 配置好的应用实例
    """
    # 获取配置
    settings = get_settings()
    
    # 设置日志
    setup_logging(log_level=settings.log_level)
    
    # 创建FastAPI应用
    app = FastAPI(
        title=settings.app_name,
        description=settings.app_description,
        version=settings.app_version,
        debug=settings.debug,
        lifespan=lifespan
    )
    
    # 设置中间件系统
    setup_middleware(app)
    
    # 设置异常处理器
    setup_exception_handlers(app)
    
    # 注册路由
    app.include_router(
        websites.router,
        prefix="/api/v1/websites",
        tags=["网站管理"]
    )
    
    app.include_router(
        passwords.router,
        prefix="/api/v1/passwords",
        tags=["密码管理"]
    )
    
    app.include_router(
        tasks.router,
        prefix="/api/v1/tasks",
        tags=["测试任务"]
    )
    
    app.include_router(
        analysis.router,
        prefix="/api/v1/analysis",
        tags=["结果分析"]
    )
    
    # 系统管理路由
    app.include_router(
        system_router,
        prefix="/api/v1"
    )
    
    # 根路径
    @app.get("/")
    async def root():
        """根路径端点"""
        return {
            "message": "LoginX 弱密码测试平台",
            "version": settings.app_version,
            "status": "运行中"
        }
    
    # 健康检查
    @app.get("/health")
    async def health_check(db: DatabaseConnection = Depends(get_db_connection)):
        """健康检查端点"""
        try:
            # 测试数据库连接
            result = db.execute_query("SELECT 1")
            if result:
                return {
                    "status": "健康",
                    "database": "连接正常",
                    "version": settings.app_version
                }
        except Exception as e:
            logger.error(f"健康检查失败: {e}")
            raise HTTPException(status_code=503, detail="服务不可用")
    
    return app

# 创建应用实例
app = create_app()

if __name__ == "__main__":
    # 开发模式启动
    settings = get_settings()
    uvicorn.run(
        "src.app:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        log_level=settings.log_level.lower()
    )