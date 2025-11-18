"""
Playwright浏览器自动化管理 - 增强版本，支持连接池管理
"""
import asyncio
import time
import threading
import weakref
from typing import Optional, Dict, Any, List, Set
from pathlib import Path
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from enum import Enum
import logging
from playwright.async_api import Browser, BrowserContext, Page, async_playwright, Playwright, BrowserType
import json
import uuid

from ..core.logging import get_logger
from ..core.config import get_settings

logger = get_logger(__name__)

class BrowserStatus(Enum):
    """浏览器状态枚举"""
    STARTING = "启动中"
    RUNNING = "运行中"
    STOPPING = "停止中"
    STOPPED = "已停止"
    ERROR = "错误"

@dataclass
class BrowserPoolConfig:
    """浏览器池配置"""
    pool_size: int = 5
    max_pool_size: int = 10
    min_pool_size: int = 2
    browser_idle_timeout: int = 300  # 5分钟
    context_idle_timeout: int = 120  # 2分钟
    page_idle_timeout: int = 60     # 1分钟
    cleanup_interval: int = 60      # 1分钟
    restart_on_crash: bool = True
    max_restarts: int = 3
    
    # 资源限制
    max_memory_mb: int = 2048
    max_cpu_percent: int = 80

class BrowserConfig:
    """浏览器配置类"""
    
    def __init__(self,
                 browser_type: str = "chromium",
                 headless: bool = True,
                 viewport: Dict[str, int] = None,
                 user_agent: str = None,
                 timeout: int = 30000,
                 ignore_https_errors: bool = True):
        """
        初始化浏览器配置
        
        Args:
            browser_type: 浏览器类型 (chromium, firefox, webkit)
            headless: 是否无头模式运行
            viewport: 视口大小 {"width": 1920, "height": 1080}
            user_agent: 用户代理字符串
            timeout: 超时时间（毫秒）
            ignore_https_errors: 是否忽略HTTPS错误
        """
        self.browser_type = browser_type
        self.headless = headless
        self.viewport = viewport or {"width": 1920, "height": 1080}
        self.user_agent = user_agent or "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        self.timeout = timeout
        self.ignore_https_errors = ignore_https_errors

@dataclass
class PooledBrowser:
    """池化的浏览器实例"""
    browser_id: str
    browser: Browser
    browser_type: str
    created_at: float
    last_used: float
    context_count: int = 0
    is_active: bool = True
    restart_count: int = 0
    
    def mark_used(self):
        """标记浏览器为已使用"""
        self.last_used = time.time()
    
    def is_expired(self, timeout: int) -> bool:
        """检查浏览器是否过期"""
        return (time.time() - self.last_used) > timeout

@dataclass
class PooledContext:
    """池化的浏览器上下文"""
    context_id: str
    browser_id: str
    context: BrowserContext
    created_at: float
    last_used: float
    page_count: int = 0
    is_active: bool = True
    
    def mark_used(self):
        """标记上下文为已使用"""
        self.last_used = time.time()
    
    def is_expired(self, timeout: int) -> bool:
        """检查上下文是否过期"""
        return (time.time() - self.last_used) > timeout

class BrowserInstancePool:
    """浏览器实例池管理器"""
    
    def __init__(self, pool_config: Optional[BrowserPoolConfig] = None):
        self.pool_config = pool_config or BrowserPoolConfig()
        self.playwright: Optional[Playwright] = None
        
        # 资源池
        self._browsers: Dict[str, PooledBrowser] = {}
        self._contexts: Dict[str, PooledContext] = {}
        self._available_browsers: asyncio.Queue = asyncio.Queue()
        
        # 状态管理
        self._status = BrowserStatus.STOPPED
        self._lock = asyncio.Lock()
        self._cleanup_task: Optional[asyncio.Task] = None
        self._browser_configs: Dict[str, BrowserConfig] = {}
        
        logger.info("浏览器实例池已初始化")
    
    async def initialize(self):
        """初始化浏览器池"""
        async with self._lock:
            if self._status != BrowserStatus.STOPPED:
                return
            
            self._status = BrowserStatus.STARTING
            logger.info("正在初始化浏览器实例池...")
            
            try:
                # 启动Playwright
                self.playwright = await async_playwright().start()
                
                # 创建最小数量的浏览器实例
                for i in range(self.pool_config.min_pool_size):
                    await self._create_browser_instance()
                
                # 启动清理任务
                if self._cleanup_task:
                    self._cleanup_task.cancel()
                
                self._cleanup_task = asyncio.create_task(self._cleanup_worker())
                
                self._status = BrowserStatus.RUNNING
                logger.info(f"浏览器实例池初始化完成，创建了 {len(self._browsers)} 个浏览器实例")
                
            except Exception as e:
                self._status = BrowserStatus.ERROR
                logger.error(f"浏览器池初始化失败: {e}")
                await self.cleanup()
                raise
    
    async def _create_browser_instance(self, config: Optional[BrowserConfig] = None) -> str:
        """创建新的浏览器实例"""
        if not self.playwright:
            raise RuntimeError("Playwright未初始化")
        
        browser_config = config or BrowserConfig()
        browser_id = str(uuid.uuid4())
        
        try:
            # 选择浏览器类型
            browser_type = self._get_browser_type(browser_config.browser_type)
            
            # 启动浏览器
            browser = await browser_type.launch(
                headless=browser_config.headless,
                ignore_https_errors=browser_config.ignore_https_errors,
                args=[
                    '--no-sandbox',
                    '--disable-setuid-sandbox',
                    '--disable-dev-shm-usage',
                    '--disable-gpu',
                    '--disable-background-timer-throttling',
                    '--disable-backgrounding-occluded-windows',
                    '--disable-renderer-backgrounding'
                ]
            )
            
            # 创建池化浏览器对象
            pooled_browser = PooledBrowser(
                browser_id=browser_id,
                browser=browser,
                browser_type=browser_config.browser_type,
                created_at=time.time(),
                last_used=time.time()
            )
            
            self._browsers[browser_id] = pooled_browser
            self._browser_configs[browser_id] = browser_config
            await self._available_browsers.put(browser_id)
            
            logger.debug(f"创建浏览器实例成功: {browser_id} ({browser_config.browser_type})")
            return browser_id
            
        except Exception as e:
            logger.error(f"创建浏览器实例失败: {e}")
            raise
    
    def _get_browser_type(self, browser_type: str) -> BrowserType:
        """获取浏览器类型"""
        if browser_type == "chromium":
            return self.playwright.chromium
        elif browser_type == "firefox":
            return self.playwright.firefox
        elif browser_type == "webkit":
            return self.playwright.webkit
        else:
            raise ValueError(f"不支持的浏览器类型: {browser_type}")
    
    @asynccontextmanager
    async def get_browser(self, config: Optional[BrowserConfig] = None):
        """
        获取浏览器实例的上下文管理器
        
        Args:
            config: 浏览器配置
            
        Yields:
            PooledBrowser: 池化的浏览器实例
        """
        if self._status != BrowserStatus.RUNNING:
            await self.initialize()
        
        browser_id = None
        try:
            # 尝试获取可用的浏览器
            try:
                browser_id = await asyncio.wait_for(
                    self._available_browsers.get(),
                    timeout=30.0
                )
            except asyncio.TimeoutError:
                # 如果没有可用浏览器且未达到最大数量，创建新浏览器
                if len(self._browsers) < self.pool_config.max_pool_size:
                    browser_id = await self._create_browser_instance(config)
                else:
                    raise RuntimeError("浏览器池已满且无可用实例")
            
            pooled_browser = self._browsers.get(browser_id)
            if not pooled_browser or not pooled_browser.is_active:
                # 浏览器无效，重新创建
                browser_id = await self._create_browser_instance(config)
                pooled_browser = self._browsers[browser_id]
            
            pooled_browser.mark_used()
            yield pooled_browser
            
        finally:
            if browser_id:
                try:
                    await self._available_browsers.put(browser_id)
                except Exception as e:
                    logger.warning(f"归还浏览器实例失败: {e}")
    
    @asynccontextmanager
    async def get_context(self, browser_config: Optional[BrowserConfig] = None):
        """
        获取浏览器上下文的上下文管理器
        
        Args:
            browser_config: 浏览器配置
            
        Yields:
            BrowserContext: 浏览器上下文
        """
        async with self.get_browser(browser_config) as pooled_browser:
            context_id = str(uuid.uuid4())
            context_config = browser_config or BrowserConfig()
            
            try:
                # 创建上下文
                context_options = {
                    "viewport": context_config.viewport,
                    "user_agent": context_config.user_agent,
                    "ignore_https_errors": context_config.ignore_https_errors,
                    "accept_downloads": False,
                    "java_script_enabled": True
                }
                
                context = await pooled_browser.browser.new_context(**context_options)
                context.set_default_timeout(context_config.timeout)
                
                # 创建池化上下文对象
                pooled_context = PooledContext(
                    context_id=context_id,
                    browser_id=pooled_browser.browser_id,
                    context=context,
                    created_at=time.time(),
                    last_used=time.time()
                )
                
                self._contexts[context_id] = pooled_context
                pooled_browser.context_count += 1
                
                yield context
                
            finally:
                # 清理上下文
                if context_id in self._contexts:
                    pooled_context = self._contexts[context_id]
                    try:
                        await pooled_context.context.close()
                    except Exception as e:
                        logger.warning(f"关闭上下文失败: {e}")
                    finally:
                        del self._contexts[context_id]
                        pooled_browser.context_count = max(0, pooled_browser.context_count - 1)
    
    async def _cleanup_worker(self):
        """清理工作协程"""
        logger.info("浏览器池清理任务已启动")
        
        while self._status == BrowserStatus.RUNNING:
            try:
                await asyncio.sleep(self.pool_config.cleanup_interval)
                await self._cleanup_expired_resources()
                await self._check_browser_health()
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"浏览器池清理任务异常: {e}")
        
        logger.info("浏览器池清理任务已停止")
    
    async def _cleanup_expired_resources(self):
        """清理过期的资源"""
        current_time = time.time()
        
        # 清理过期上下文
        expired_contexts = []
        for context_id, pooled_context in self._contexts.items():
            if pooled_context.is_expired(self.pool_config.context_idle_timeout):
                expired_contexts.append(context_id)
        
        for context_id in expired_contexts:
            try:
                pooled_context = self._contexts[context_id]
                await pooled_context.context.close()
                del self._contexts[context_id]
                logger.debug(f"清理过期上下文: {context_id}")
            except Exception as e:
                logger.warning(f"清理过期上下文失败 {context_id}: {e}")
        
        # 清理过期浏览器（保持最小数量）
        if len(self._browsers) > self.pool_config.min_pool_size:
            expired_browsers = []
            for browser_id, pooled_browser in self._browsers.items():
                if (pooled_browser.is_expired(self.pool_config.browser_idle_timeout) and
                    pooled_browser.context_count == 0):
                    expired_browsers.append(browser_id)
            
            # 只清理部分浏览器，保持最小数量
            max_to_remove = len(self._browsers) - self.pool_config.min_pool_size
            for browser_id in expired_browsers[:max_to_remove]:
                try:
                    await self._remove_browser(browser_id)
                    logger.debug(f"清理过期浏览器: {browser_id}")
                except Exception as e:
                    logger.warning(f"清理过期浏览器失败 {browser_id}: {e}")
    
    async def _check_browser_health(self):
        """检查浏览器健康状态"""
        unhealthy_browsers = []
        
        for browser_id, pooled_browser in self._browsers.items():
            try:
                # 检查浏览器连接状态
                if pooled_browser.browser.is_connected():
                    pooled_browser.mark_used()
                else:
                    unhealthy_browsers.append(browser_id)
                    logger.warning(f"浏览器实例失去连接: {browser_id}")
            except Exception as e:
                unhealthy_browsers.append(browser_id)
                logger.warning(f"浏览器健康检查失败 {browser_id}: {e}")
        
        # 重启不健康的浏览器
        for browser_id in unhealthy_browsers:
            if self.pool_config.restart_on_crash:
                await self._restart_browser(browser_id)
    
    async def _restart_browser(self, browser_id: str):
        """重启浏览器实例"""
        if browser_id not in self._browsers:
            return
        
        pooled_browser = self._browsers[browser_id]
        
        # 检查重启次数
        if pooled_browser.restart_count >= self.pool_config.max_restarts:
            logger.error(f"浏览器 {browser_id} 重启次数已达上限，永久移除")
            await self._remove_browser(browser_id)
            return
        
        try:
            logger.info(f"正在重启浏览器实例: {browser_id}")
            
            # 关闭旧浏览器
            try:
                await pooled_browser.browser.close()
            except:
                pass
            
            # 获取配置并创建新浏览器
            config = self._browser_configs.get(browser_id, BrowserConfig())
            new_browser_id = await self._create_browser_instance(config)
            
            # 更新重启计数
            if new_browser_id in self._browsers:
                self._browsers[new_browser_id].restart_count = pooled_browser.restart_count + 1
            
            # 移除旧浏览器记录
            del self._browsers[browser_id]
            del self._browser_configs[browser_id]
            
            logger.info(f"浏览器实例重启成功: {browser_id} -> {new_browser_id}")
            
        except Exception as e:
            logger.error(f"重启浏览器失败 {browser_id}: {e}")
            await self._remove_browser(browser_id)
    
    async def _remove_browser(self, browser_id: str):
        """移除浏览器实例"""
        if browser_id in self._browsers:
            pooled_browser = self._browsers[browser_id]
            try:
                await pooled_browser.browser.close()
            except Exception as e:
                logger.warning(f"关闭浏览器失败 {browser_id}: {e}")
            finally:
                del self._browsers[browser_id]
                if browser_id in self._browser_configs:
                    del self._browser_configs[browser_id]
    
    def get_status(self) -> Dict[str, Any]:
        """获取浏览器池状态"""
        return {
            "status": self._status.value,
            "total_browsers": len(self._browsers),
            "active_contexts": len(self._contexts),
            "available_browsers": self._available_browsers.qsize(),
            "config": {
                "min_pool_size": self.pool_config.min_pool_size,
                "max_pool_size": self.pool_config.max_pool_size,
                "browser_idle_timeout": self.pool_config.browser_idle_timeout
            }
        }
    
    async def cleanup(self):
        """清理所有资源"""
        logger.info("正在清理浏览器池资源...")
        
        self._status = BrowserStatus.STOPPING
        
        # 停止清理任务
        if self._cleanup_task:
            self._cleanup_task.cancel()
            try:
                await self._cleanup_task
            except asyncio.CancelledError:
                pass
        
        # 关闭所有上下文
        for context_id, pooled_context in list(self._contexts.items()):
            try:
                await pooled_context.context.close()
            except Exception as e:
                logger.warning(f"关闭上下文失败 {context_id}: {e}")
        
        self._contexts.clear()
        
        # 关闭所有浏览器
        for browser_id, pooled_browser in list(self._browsers.items()):
            try:
                await pooled_browser.browser.close()
            except Exception as e:
                logger.warning(f"关闭浏览器失败 {browser_id}: {e}")
        
        self._browsers.clear()
        self._browser_configs.clear()
        
        # 停止Playwright
        if self.playwright:
            try:
                await self.playwright.stop()
            except Exception as e:
                logger.warning(f"停止Playwright失败: {e}")
            finally:
                self.playwright = None
        
        # 清空队列
        while not self._available_browsers.empty():
            try:
                self._available_browsers.get_nowait()
            except asyncio.QueueEmpty:
                break
        
        self._status = BrowserStatus.STOPPED
        logger.info("浏览器池资源清理完成")

class PlaywrightManager:
    """基础Playwright管理器"""
    
    def __init__(self, config: Optional[BrowserConfig] = None):
        """
        初始化Playwright管理器
        
        Args:
            config: 浏览器配置
        """
        self.config = config or BrowserConfig()
        self.playwright: Optional[Playwright] = None
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None
        self._is_initialized = False
    
    async def initialize(self):
        """初始化Playwright"""
        if self._is_initialized:
            return
        
        try:
            logger.info("正在初始化Playwright...")
            self.playwright = await async_playwright().start()
            
            # 根据配置选择浏览器类型
            if self.config.browser_type == "chromium":
                self.browser = await self.playwright.chromium.launch(
                    headless=self.config.headless,
                    ignore_https_errors=self.config.ignore_https_errors
                )
            elif self.config.browser_type == "firefox":
                self.browser = await self.playwright.firefox.launch(
                    headless=self.config.headless,
                    ignore_https_errors=self.config.ignore_https_errors
                )
            elif self.config.browser_type == "webkit":
                self.browser = await self.playwright.webkit.launch(
                    headless=self.config.headless,
                    ignore_https_errors=self.config.ignore_https_errors
                )
            else:
                raise ValueError(f"不支持的浏览器类型: {self.config.browser_type}")
            
            # 创建浏览器上下文
            context_options = {
                "viewport": self.config.viewport,
                "user_agent": self.config.user_agent,
                "ignore_https_errors": self.config.ignore_https_errors,
                "accept_downloads": False
            }
            
            self.context = await self.browser.new_context(**context_options)
            
            # 设置默认超时
            self.context.set_default_timeout(self.config.timeout)
            
            logger.info(f"Playwright初始化完成，使用浏览器: {self.config.browser_type}")
            self._is_initialized = True
            
        except Exception as e:
            logger.error(f"Playwright初始化失败: {e}")
            await self.cleanup()
            raise
    
    async def new_page(self) -> Page:
        """
        创建新页面
        
        Returns:
            Page: 新创建的页面对象
        """
        if not self._is_initialized:
            await self.initialize()
        
        try:
            self.page = await self.context.new_page()
            
            # 设置页面事件监听
            self.page.on("console", lambda msg: logger.debug(f"浏览器控制台: {msg.text}"))
            self.page.on("pageerror", lambda error: logger.warning(f"页面错误: {error}"))
            
            return self.page
            
        except Exception as e:
            logger.error(f"创建新页面失败: {e}")
            raise
    
    async def navigate_to(self, url: str, wait_until: str = "domcontentloaded") -> bool:
        """
        导航到指定URL
        
        Args:
            url: 目标URL
            wait_until: 等待条件 (domcontentloaded, load, networkidle)
            
        Returns:
            bool: 导航是否成功
        """
        if not self.page:
            await self.new_page()
        
        try:
            logger.info(f"正在导航到: {url}")
            response = await self.page.goto(url, wait_until=wait_until, timeout=self.config.timeout)
            
            if response and response.ok:
                logger.info(f"导航成功，状态码: {response.status}")
                return True
            else:
                logger.warning(f"导航完成但状态异常: {response.status if response else '无响应'}")
                return False
                
        except Exception as e:
            logger.error(f"导航失败: {e}")
            return False
    
    async def take_screenshot(self, path: str, full_page: bool = True) -> bool:
        """
        截图
        
        Args:
            path: 截图保存路径
            full_page: 是否截取整个页面
            
        Returns:
            bool: 截图是否成功
        """
        if not self.page:
            logger.error("页面未初始化，无法截图")
            return False
        
        try:
            # 确保目录存在
            Path(path).parent.mkdir(parents=True, exist_ok=True)
            
            await self.page.screenshot(path=path, full_page=full_page)
            logger.info(f"截图已保存到: {path}")
            return True
            
        except Exception as e:
            logger.error(f"截图失败: {e}")
            return False
    
    async def wait_for_element(self, selector: str, timeout: Optional[int] = None) -> bool:
        """
        等待元素出现
        
        Args:
            selector: 元素选择器
            timeout: 超时时间（毫秒）
            
        Returns:
            bool: 元素是否出现
        """
        if not self.page:
            logger.error("页面未初始化")
            return False
        
        try:
            await self.page.wait_for_selector(selector, timeout=timeout or self.config.timeout)
            return True
            
        except Exception as e:
            logger.debug(f"等待元素超时: {selector}, 错误: {e}")
            return False
    
    async def fill_input(self, selector: str, value: str) -> bool:
        """
        填充输入框
        
        Args:
            selector: 输入框选择器
            value: 要填充的值
            
        Returns:
            bool: 填充是否成功
        """
        if not self.page:
            logger.error("页面未初始化")
            return False
        
        try:
            # 等待元素出现
            if not await self.wait_for_element(selector):
                return False
            
            # 清空并填充
            await self.page.fill(selector, "")
            await self.page.fill(selector, value)
            
            logger.debug(f"已填充输入框 {selector}: {value}")
            return True
            
        except Exception as e:
            logger.error(f"填充输入框失败 {selector}: {e}")
            return False
    
    async def click_button(self, selector: str) -> bool:
        """
        点击按钮
        
        Args:
            selector: 按钮选择器
            
        Returns:
            bool: 点击是否成功
        """
        if not self.page:
            logger.error("页面未初始化")
            return False
        
        try:
            # 等待元素出现
            if not await self.wait_for_element(selector):
                return False
            
            # 点击按钮
            await self.page.click(selector)
            
            logger.debug(f"已点击按钮: {selector}")
            return True
            
        except Exception as e:
            logger.error(f"点击按钮失败 {selector}: {e}")
            return False
    
    async def check_element_exists(self, selector: str) -> bool:
        """
        检查元素是否存在
        
        Args:
            selector: 元素选择器
            
        Returns:
            bool: 元素是否存在
        """
        if not self.page:
            return False
        
        try:
            element = await self.page.query_selector(selector)
            return element is not None
            
        except Exception as e:
            logger.debug(f"检查元素存在失败 {selector}: {e}")
            return False
    
    async def get_page_content(self) -> str:
        """
        获取页面内容
        
        Returns:
            str: 页面HTML内容
        """
        if not self.page:
            return ""
        
        try:
            return await self.page.content()
        except Exception as e:
            logger.error(f"获取页面内容失败: {e}")
            return ""
    
    async def close_page(self):
        """关闭当前页面"""
        if self.page:
            await self.page.close()
            self.page = None
            logger.debug("页面已关闭")
    
    async def cleanup(self):
        """清理资源"""
        try:
            if self.page:
                await self.page.close()
                self.page = None
            
            if self.context:
                await self.context.close()
                self.context = None
            
            if self.browser:
                await self.browser.close()
                self.browser = None
            
            if self.playwright:
                await self.playwright.stop()
                self.playwright = None
            
            self._is_initialized = False
            logger.info("Playwright资源已清理")
            
        except Exception as e:
            logger.error(f"清理Playwright资源失败: {e}")
    
    async def __aenter__(self):
        """异步上下文管理器入口"""
        await self.initialize()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """异步上下文管理器出口"""
        await self.cleanup()

class EnhancedPlaywrightManager:
    """增强版Playwright管理器 - 使用浏览器池"""
    
    def __init__(self, config: Optional[BrowserConfig] = None, pool_config: Optional[BrowserPoolConfig] = None):
        """
        初始化Playwright管理器
        
        Args:
            config: 浏览器配置
            pool_config: 浏览器池配置
        """
        self.config = config or BrowserConfig()
        self.browser_pool = BrowserInstancePool(pool_config)
        self._current_page: Optional[Page] = None
    
    async def initialize(self):
        """初始化Playwright管理器"""
        await self.browser_pool.initialize()
        logger.info("增强版Playwright管理器初始化完成")
    
    async def new_page(self) -> Page:
        """
        创建新页面
        
        Returns:
            Page: 新创建的页面对象
        """
        try:
            async with self.browser_pool.get_context(self.config) as context:
                page = await context.new_page()
                
                # 设置页面事件监听
                page.on("console", lambda msg: logger.debug(f"浏览器控制台: {msg.text}"))
                page.on("pageerror", lambda error: logger.warning(f"页面错误: {error}"))
                page.on("close", lambda: logger.debug("页面已关闭"))
                
                self._current_page = page
                logger.debug("创建新页面成功")
                return page
                
        except Exception as e:
            logger.error(f"创建新页面失败: {e}")
            raise
    
    async def navigate_to(self, url: str, wait_until: str = "domcontentloaded") -> bool:
        """
        导航到指定URL
        
        Args:
            url: 目标URL
            wait_until: 等待条件 (domcontentloaded, load, networkidle)
            
        Returns:
            bool: 导航是否成功
        """
        if not self._current_page:
            await self.new_page()
        
        try:
            logger.info(f"正在导航到: {url}")
            response = await self._current_page.goto(url, wait_until=wait_until, timeout=self.config.timeout)
            
            if response and response.ok:
                logger.info(f"导航成功，状态码: {response.status}")
                return True
            else:
                logger.warning(f"导航完成但状态异常: {response.status if response else '无响应'}")
                return False
                
        except Exception as e:
            logger.error(f"导航失败: {e}")
            return False
    
    async def take_screenshot(self, path: str, full_page: bool = True) -> bool:
        """
        截图
        
        Args:
            path: 截图保存路径
            full_page: 是否截取整个页面
            
        Returns:
            bool: 截图是否成功
        """
        if not self._current_page:
            logger.error("页面未初始化，无法截图")
            return False
        
        try:
            # 确保目录存在
            Path(path).parent.mkdir(parents=True, exist_ok=True)
            
            await self._current_page.screenshot(path=path, full_page=full_page)
            logger.info(f"截图已保存到: {path}")
            return True
            
        except Exception as e:
            logger.error(f"截图失败: {e}")
            return False
    
    async def wait_for_element(self, selector: str, timeout: Optional[int] = None) -> bool:
        """
        等待元素出现
        
        Args:
            selector: 元素选择器
            timeout: 超时时间（毫秒）
            
        Returns:
            bool: 元素是否出现
        """
        if not self._current_page:
            logger.error("页面未初始化")
            return False
        
        try:
            await self._current_page.wait_for_selector(selector, timeout=timeout or self.config.timeout)
            return True
            
        except Exception as e:
            logger.debug(f"等待元素超时: {selector}, 错误: {e}")
            return False
    
    async def fill_input(self, selector: str, value: str) -> bool:
        """
        填充输入框
        
        Args:
            selector: 输入框选择器
            value: 要填充的值
            
        Returns:
            bool: 填充是否成功
        """
        if not self._current_page:
            logger.error("页面未初始化")
            return False
        
        try:
            # 等待元素出现
            if not await self.wait_for_element(selector):
                return False
            
            # 清空并填充
            await self._current_page.fill(selector, "")
            await self._current_page.fill(selector, value)
            
            logger.debug(f"已填充输入框 {selector}: {value}")
            return True
            
        except Exception as e:
            logger.error(f"填充输入框失败 {selector}: {e}")
            return False
    
    async def click_button(self, selector: str) -> bool:
        """
        点击按钮
        
        Args:
            selector: 按钮选择器
            
        Returns:
            bool: 点击是否成功
        """
        if not self._current_page:
            logger.error("页面未初始化")
            return False
        
        try:
            # 等待元素出现
            if not await self.wait_for_element(selector):
                return False
            
            # 点击按钮
            await self._current_page.click(selector)
            
            logger.debug(f"已点击按钮: {selector}")
            return True
            
        except Exception as e:
            logger.error(f"点击按钮失败 {selector}: {e}")
            return False
    
    async def check_element_exists(self, selector: str) -> bool:
        """
        检查元素是否存在
        
        Args:
            selector: 元素选择器
            
        Returns:
            bool: 元素是否存在
        """
        if not self._current_page:
            return False
        
        try:
            element = await self._current_page.query_selector(selector)
            return element is not None
            
        except Exception as e:
            logger.debug(f"检查元素存在失败 {selector}: {e}")
            return False
    
    async def get_page_content(self) -> str:
        """
        获取页面内容
        
        Returns:
            str: 页面HTML内容
        """
        if not self._current_page:
            return ""
        
        try:
            return await self._current_page.content()
        except Exception as e:
            logger.error(f"获取页面内容失败: {e}")
            return ""
    
    async def close_page(self):
        """关闭当前页面"""
        if self._current_page:
            try:
                await self._current_page.close()
                self._current_page = None
                logger.debug("页面已关闭")
            except Exception as e:
                logger.warning(f"关闭页面失败: {e}")
    
    def get_pool_status(self) -> Dict[str, Any]:
        """获取浏览器池状态"""
        return self.browser_pool.get_status()
    
    async def cleanup(self):
        """清理资源"""
        try:
            await self.close_page()
            await self.browser_pool.cleanup()
            logger.info("增强版Playwright管理器资源清理完成")
        except Exception as e:
            logger.error(f"清理Playwright管理器资源失败: {e}")
    
    async def __aenter__(self):
        """异步上下文管理器入口"""
        await self.initialize()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """异步上下文管理器出口"""
        await self.cleanup()

# 全局Playwright管理器实例
playwright_manager = PlaywrightManager()
enhanced_playwright_manager = EnhancedPlaywrightManager()

async def get_playwright_manager() -> PlaywrightManager:
    """获取Playwright管理器实例（兼容性）"""
    return playwright_manager

async def get_enhanced_playwright_manager() -> EnhancedPlaywrightManager:
    """获取增强版Playwright管理器实例"""
    return enhanced_playwright_manager

def get_browser_pool() -> BrowserInstancePool:
    """获取浏览器池实例"""
    return enhanced_playwright_manager.browser_pool