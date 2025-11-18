"""
应用配置管理
"""
from pydantic_settings import BaseSettings
from typing import List, Optional
import os
from pathlib import Path

class Settings(BaseSettings):
    """应用配置类"""
    
    # 应用基础配置
    app_name: str = "LoginX 弱密码测试平台"
    app_description: str = "用于网站登录安全性测试的弱密码检测工具"
    app_version: str = "1.0.0"
    debug: bool = False
    
    # 服务器配置
    host: str = "0.0.0.0"
    port: int = 8000
    
    # 数据库配置
    database_url: str = "sqlite:///data/loginx.db"
    
    # 日志配置
    log_level: str = "INFO"
    log_file: Optional[str] = None
    
    # CORS配置
    cors_origins: List[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:5173",  # Vite开发服务器
        "http://127.0.0.1:5173",
    ]
    
    # 安全配置
    secret_key: str = "your-secret-key-change-in-production"
    access_token_expire_minutes: int = 30
    
    # 文件存储配置
    data_dir: str = "data"
    screenshots_dir: str = "data/screenshots"
    analysis_results_dir: str = "data/analysis_results"
    temp_dir: str = "data/temp"
    
    # 测试配置
    default_timeout: int = 30
    default_retry_count: int = 3
    default_delay_between_requests: float = 1.0
    max_concurrent_tasks: int = 5
    
    # Playwright配置
    playwright_browser_type: str = "chromium"
    playwright_headless: bool = True
    playwright_timeout: int = 30000
    
    # 任务配置
    max_passwords_per_task: int = 10000
    task_result_retention_days: int = 30
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # 确保目录存在
        self._ensure_directories()
    
    def _ensure_directories(self):
        """确保必要的目录存在"""
        directories = [
            self.data_dir,
            self.screenshots_dir,
            self.analysis_results_dir,
            self.temp_dir
        ]
        
        for directory in directories:
            Path(directory).mkdir(parents=True, exist_ok=True)

# 全局设置实例
_settings: Optional[Settings] = None

def get_settings() -> Settings:
    """
    获取全局设置实例
    
    Returns:
        Settings: 设置实例
    """
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings

def reload_settings():
    """重新加载设置"""
    global _settings
    _settings = Settings()