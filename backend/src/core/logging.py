"""
日志配置模块
"""
import logging
import logging.handlers
import sys
from pathlib import Path
from typing import Optional
from datetime import datetime


class ColoredFormatter(logging.Formatter):
    """彩色日志格式化器"""
    
    # ANSI颜色代码
    COLORS = {
        'DEBUG': '\033[36m',    # 青色
        'INFO': '\033[32m',     # 绿色
        'WARNING': '\033[33m',  # 黄色
        'ERROR': '\033[31m',    # 红色
        'CRITICAL': '\033[35m', # 紫色
        'RESET': '\033[0m'      # 重置
    }
    
    def format(self, record):
        # 添加颜色
        if hasattr(record, 'levelname'):
            color = self.COLORS.get(record.levelname, self.COLORS['RESET'])
            record.levelname = f"{color}{record.levelname}{self.COLORS['RESET']}"
        
        return super().format(record)


def setup_logging(
    log_level: str = "INFO",
    log_file: Optional[str] = None,
    enable_console: bool = True,
    max_file_size: int = 10 * 1024 * 1024,  # 10MB
    backup_count: int = 5
):
    """
    设置日志配置
    
    Args:
        log_level: 日志级别 (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_file: 日志文件路径，None表示不写入文件
        enable_console: 是否启用控制台输出
        max_file_size: 日志文件最大大小（字节）
        backup_count: 日志文件备份数量
    """
    # 清除现有的处理器
    root_logger = logging.getLogger()
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)
    
    # 设置日志级别
    level = getattr(logging, log_level.upper(), logging.INFO)
    root_logger.setLevel(level)
    
    # 定义日志格式
    detailed_format = (
        '%(asctime)s - %(name)s - %(levelname)s - '
        '%(filename)s:%(lineno)d - %(funcName)s - %(message)s'
    )
    
    simple_format = '%(asctime)s - %(levelname)s - %(message)s'
    
    # 控制台处理器
    if enable_console:
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(level)
        
        # 根据是否为开发环境选择格式化器
        if log_level == "DEBUG":
            console_formatter = ColoredFormatter(detailed_format)
        else:
            console_formatter = ColoredFormatter(simple_format)
        
        console_handler.setFormatter(console_formatter)
        root_logger.addHandler(console_handler)
    
    # 文件处理器
    if log_file:
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        
        # 创建RotatingFileHandler
        file_handler = logging.handlers.RotatingFileHandler(
            filename=log_path,
            maxBytes=max_file_size,
            backupCount=backup_count,
            encoding='utf-8'
        )
        file_handler.setLevel(level)
        
        # 文件使用详细格式
        file_formatter = logging.Formatter(detailed_format)
        file_handler.setFormatter(file_formatter)
        root_logger.addHandler(file_handler)
    
    # 设置特定模块的日志级别
    configure_module_loggers()


def configure_module_loggers():
    """配置特定模块的日志级别"""
    
    # 减少第三方库的日志输出
    third_party_loggers = [
        'urllib3.connectionpool',
        'requests.packages.urllib3',
        'httpcore',
        'httpx',
        'asyncio',
        'playwright',
        'multipart',
        'watchfiles'
    ]
    
    for logger_name in third_party_loggers:
        logger = logging.getLogger(logger_name)
        logger.setLevel(logging.WARNING)
    
    # 设置应用相关模块的日志级别
    app_loggers = [
        'src',
        'src.api',
        'src.browser',
        'src.database',
        'src.services',
        'src.models'
    ]
    
    for logger_name in app_loggers:
        logger = logging.getLogger(logger_name)
        logger.setLevel(logging.DEBUG)


class LoggerMixin:
    """日志记录器混入类"""
    
    @property
    def logger(self):
        """获取当前类的日志记录器"""
        if not hasattr(self, '_logger'):
            self._logger = logging.getLogger(self.__class__.__module__ + '.' + self.__class__.__name__)
        return self._logger


def get_logger(name: str) -> logging.Logger:
    """
    获取指定名称的日志记录器
    
    Args:
        name: 日志记录器名称
        
    Returns:
        logging.Logger: 日志记录器实例
    """
    return logging.getLogger(name)


def log_function_call(func):
    """函数调用日志装饰器"""
    def wrapper(*args, **kwargs):
        logger = logging.getLogger(func.__module__)
        func_name = f"{func.__module__}.{func.__name__}"
        
        logger.debug(f"开始执行函数: {func_name}")
        start_time = datetime.now()
        
        try:
            result = func(*args, **kwargs)
            execution_time = (datetime.now() - start_time).total_seconds()
            logger.debug(f"函数执行完成: {func_name}, 耗时: {execution_time:.3f}秒")
            return result
        except Exception as e:
            execution_time = (datetime.now() - start_time).total_seconds()
            logger.error(f"函数执行失败: {func_name}, 耗时: {execution_time:.3f}秒, 错误: {e}")
            raise
    
    return wrapper


def log_async_function_call(func):
    """异步函数调用日志装饰器"""
    async def wrapper(*args, **kwargs):
        logger = logging.getLogger(func.__module__)
        func_name = f"{func.__module__}.{func.__name__}"
        
        logger.debug(f"开始执行异步函数: {func_name}")
        start_time = datetime.now()
        
        try:
            result = await func(*args, **kwargs)
            execution_time = (datetime.now() - start_time).total_seconds()
            logger.debug(f"异步函数执行完成: {func_name}, 耗时: {execution_time:.3f}秒")
            return result
        except Exception as e:
            execution_time = (datetime.now() - start_time).total_seconds()
            logger.error(f"异步函数执行失败: {func_name}, 耗时: {execution_time:.3f}秒, 错误: {e}")
            raise
    
    return wrapper


class StructuredLogger:
    """结构化日志记录器"""
    
    def __init__(self, name: str):
        self.logger = logging.getLogger(name)
    
    def info(self, message: str, **kwargs):
        """记录信息级别日志"""
        extra_info = " | ".join([f"{k}={v}" for k, v in kwargs.items()])
        log_message = f"{message} | {extra_info}" if extra_info else message
        self.logger.info(log_message)
    
    def debug(self, message: str, **kwargs):
        """记录调试级别日志"""
        extra_info = " | ".join([f"{k}={v}" for k, v in kwargs.items()])
        log_message = f"{message} | {extra_info}" if extra_info else message
        self.logger.debug(log_message)
    
    def warning(self, message: str, **kwargs):
        """记录警告级别日志"""
        extra_info = " | ".join([f"{k}={v}" for k, v in kwargs.items()])
        log_message = f"{message} | {extra_info}" if extra_info else message
        self.logger.warning(log_message)
    
    def error(self, message: str, **kwargs):
        """记录错误级别日志"""
        extra_info = " | ".join([f"{k}={v}" for k, v in kwargs.items()])
        log_message = f"{message} | {extra_info}" if extra_info else message
        self.logger.error(log_message)
    
    def critical(self, message: str, **kwargs):
        """记录严重错误级别日志"""
        extra_info = " | ".join([f"{k}={v}" for k, v in kwargs.items()])
        log_message = f"{message} | {extra_info}" if extra_info else message
        self.logger.critical(log_message)


def get_structured_logger(name: str) -> StructuredLogger:
    """
    获取结构化日志记录器
    
    Args:
        name: 日志记录器名称
        
    Returns:
        StructuredLogger: 结构化日志记录器实例
    """
    return StructuredLogger(name)