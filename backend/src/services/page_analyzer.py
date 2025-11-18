"""
PageAnalyzer服务 - T045 [US1]

页面分析的核心服务，负责协调整个分析流程。
使用Playwright加载页面，截图，检测表单，并调用其他服务进行综合分析。
"""

import asyncio
import time
import uuid
from datetime import datetime
from typing import Optional, Dict, Any, List, Tuple
from pathlib import Path

from ..core.logging import get_logger
from ..core.config import get_settings
from ..browser.playwright_manager import EnhancedPlaywrightManager, BrowserConfig
from ..storage.file_manager import FileManager
from ..models.login_target import LoginTarget, LoginForm, FormField
from .form_detector import FormDetector
from .captcha_detector import CaptchaDetector
from .ai_classifier import AIClassifier

logger = get_logger(__name__)

class PageAnalysisError(Exception):
    """页面分析错误"""
    pass

class PageAnalyzer:
    """
    页面分析器 - 协调登录页面分析的核心服务
    
    主要功能：
    1. 使用Playwright加载和分析网页
    2. 截图和DOM快照生成
    3. 调用FormDetector和CaptchaDetector
    4. 协调整个分析流程
    5. 处理浏览器异常和超时
    """
    
    def __init__(self, 
                 form_detector: Optional[FormDetector] = None,
                 captcha_detector: Optional[CaptchaDetector] = None,
                 ai_classifier: Optional[AIClassifier] = None):
        """
        初始化页面分析器
        
        Args:
            form_detector: 表单检测器实例
            captcha_detector: 验证码检测器实例
            ai_classifier: AI分类器实例
        """
        self.settings = get_settings()
        self.file_manager = FileManager()
        
        # 初始化Playwright管理器
        browser_config = BrowserConfig(
            browser_type=self.settings.playwright_browser_type,
            headless=self.settings.playwright_headless,
            timeout=self.settings.playwright_timeout
        )
        self.playwright_manager = EnhancedPlaywrightManager(browser_config)
        
        # 初始化子服务
        self.form_detector = form_detector or FormDetector()
        self.captcha_detector = captcha_detector or CaptchaDetector()
        self.ai_classifier = ai_classifier or AIClassifier()
        
        self._current_page = None
        
        logger.info("PageAnalyzer服务已初始化")
    
    async def analyze_page(self, 
                          url: str, 
                          custom_headers: Optional[Dict[str, str]] = None,
                          user_agent: Optional[str] = None,
                          viewport_width: Optional[int] = None,
                          viewport_height: Optional[int] = None,
                          enable_probe: bool = True,
                          cache_ttl: int = 86400) -> Dict[str, Any]:
        """
        分析登录页面
        
        Args:
            url: 目标URL
            custom_headers: 自定义请求头
            user_agent: 自定义用户代理
            viewport_width: 视口宽度
            viewport_height: 视口高度
            enable_probe: 是否启用试探性交互
            cache_ttl: 缓存生存时间
            
        Returns:
            Dict[str, Any]: 分析结果
        """
        start_time = time.time()
        analysis_id = str(uuid.uuid4())
        
        logger.info(f"开始分析页面: {url} | analysis_id: {analysis_id}")
        
        try:
            # 初始化Playwright
            await self.playwright_manager.initialize()
            
            # 更新配置
            if viewport_width or viewport_height:
                self.playwright_manager.config.viewport = {
                    "width": viewport_width or 1920,
                    "height": viewport_height or 1080
                }
            
            if user_agent:
                self.playwright_manager.config.user_agent = user_agent
            
            # 加载页面
            page_content, screenshot_path, page_info = await self._load_and_capture_page(
                url, custom_headers, analysis_id
            )
            
            # 检测表单
            login_form, form_fields = await self._detect_form(page_content)
            
            # 检测验证码
            captcha_info = await self._detect_captcha(page_content, page_info.get('final_url', url))
            
            # AI分类和适合性评估
            suitability_result = await self._classify_suitability(
                url, page_info, login_form, form_fields, captcha_info
            )
            
            # 试探性交互（如果启用）
            probe_attempts = []
            if enable_probe and suitability_result.get('is_suitable_for_testing', False):
                probe_attempts = await self._perform_probe_interactions(form_fields)
            
            # 构建最终结果
            analysis_result = {
                'id': analysis_id,
                'url': url,
                'is_suitable_for_testing': suitability_result.get('is_suitable_for_testing', False),
                'confidence_score': suitability_result.get('confidence_score', 0.0),
                'analysis_summary': suitability_result.get('analysis_summary', ''),
                'form_detected': login_form is not None,
                'captcha_type': captcha_info.get('type', 'none'),
                'analysis_reasoning': suitability_result.get('reasoning', ''),
                'screenshot_path': screenshot_path,
                'page_info': page_info,
                'form_fields': [field.dict() for field in form_fields],
                'login_form': login_form.dict() if login_form else None,
                'captcha_info': captcha_info,
                'probe_attempts': probe_attempts,
                'analysis_time_seconds': time.time() - start_time,
                'created_at': datetime.now().isoformat(),
                'analysis_version': '1.0.0'
            }
            
            logger.info(f"页面分析完成: {url} | 耗时: {analysis_result['analysis_time_seconds']:.2f}秒")
            return analysis_result
            
        except Exception as e:
            logger.error(f"页面分析失败: {url} | 错误: {str(e)}")
            raise PageAnalysisError(f"分析页面失败: {str(e)}")
        
        finally:
            # 清理资源
            await self._cleanup_resources()
    
    async def _load_and_capture_page(self, 
                                   url: str, 
                                   custom_headers: Optional[Dict[str, str]],
                                   analysis_id: str) -> Tuple[str, str, Dict[str, Any]]:
        """
        加载页面并捕获截图
        
        Args:
            url: 目标URL
            custom_headers: 自定义请求头
            analysis_id: 分析ID
            
        Returns:
            Tuple[str, str, Dict[str, Any]]: (页面内容, 截图路径, 页面信息)
        """
        try:
            # 创建新页面
            page = await self.playwright_manager.new_page()
            self._current_page = page
            
            # 设置自定义头
            if custom_headers:
                await page.set_extra_http_headers(custom_headers)
            
            # 记录开始时间
            navigation_start = time.time()
            
            # 导航到页面
            logger.info(f"正在导航到页面: {url}")
            success = await self.playwright_manager.navigate_to(url, wait_until="domcontentloaded")
            
            if not success:
                raise PageAnalysisError(f"无法导航到页面: {url}")
            
            # 等待页面加载完成
            await page.wait_for_load_state('networkidle', timeout=10000)
            
            navigation_time = (time.time() - navigation_start) * 1000
            
            # 获取页面信息
            page_info = {
                'title': await page.title(),
                'final_url': page.url,
                'response_time_ms': int(navigation_time),
                'status_code': 200  # Playwright可能不直接提供状态码，使用默认值
            }
            
            logger.info(f"页面加载成功: {page_info['title']} | 耗时: {page_info['response_time_ms']}ms")
            
            # 捕获截图
            screenshot_path = await self._capture_screenshot(analysis_id)
            
            # 获取页面内容
            page_content = await self.playwright_manager.get_page_content()
            
            if not page_content:
                raise PageAnalysisError("无法获取页面内容")
            
            return page_content, screenshot_path, page_info
            
        except asyncio.TimeoutError:
            raise PageAnalysisError(f"页面加载超时: {url}")
        except Exception as e:
            logger.error(f"加载页面时发生错误: {url} | 错误: {str(e)}")
            raise PageAnalysisError(f"加载页面失败: {str(e)}")
    
    async def _capture_screenshot(self, analysis_id: str) -> str:
        """
        捕获页面截图
        
        Args:
            analysis_id: 分析ID
            
        Returns:
            str: 截图文件路径
        """
        try:
            # 生成截图文件名
            screenshot_filename = f"{analysis_id}_initial.png"
            screenshot_path = Path(self.settings.screenshots_dir) / screenshot_filename
            
            # 截图
            success = await self.playwright_manager.take_screenshot(str(screenshot_path), full_page=True)
            
            if not success:
                raise PageAnalysisError("截图失败")
            
            logger.info(f"页面截图已保存: {screenshot_path}")
            return str(screenshot_path)
            
        except Exception as e:
            logger.error(f"截图失败: {str(e)}")
            raise PageAnalysisError(f"截图失败: {str(e)}")
    
    async def _detect_form(self, page_content: str) -> Tuple[Optional[LoginForm], List[FormField]]:
        """
        检测登录表单
        
        Args:
            page_content: 页面HTML内容
            
        Returns:
            Tuple[Optional[LoginForm], List[FormField]]: (登录表单, 表单字段列表)
        """
        try:
            logger.info("开始检测登录表单...")
            
            # 使用FormDetector检测表单
            login_form, form_fields = await self.form_detector.detect_login_form(page_content)
            
            if login_form:
                logger.info(f"检测到登录表单，包含 {len(form_fields)} 个字段")
                return login_form, form_fields
            else:
                logger.info("未检测到登录表单")
                return None, []
                
        except Exception as e:
            logger.error(f"表单检测失败: {str(e)}")
            return None, []
    
    async def _detect_captcha(self, page_content: str, page_url: str) -> Dict[str, Any]:
        """
        检测验证码
        
        Args:
            page_content: 页面HTML内容
            page_url: 页面URL
            
        Returns:
            Dict[str, Any]: 验证码信息
        """
        try:
            logger.info("开始检测验证码...")
            
            # 使用CaptchaDetector检测验证码
            captcha_info = await self.captcha_detector.detect_captcha(page_content, page_url)
            
            captcha_type = captcha_info.get('type', 'none')
            logger.info(f"检测结果: 验证码类型 = {captcha_type}")
            
            return captcha_info
            
        except Exception as e:
            logger.error(f"验证码检测失败: {str(e)}")
            return {'type': 'unknown', 'confidence': 0.0, 'reason': '检测失败'}
    
    async def _classify_suitability(self, 
                                  url: str,
                                  page_info: Dict[str, Any],
                                  login_form: Optional[LoginForm],
                                  form_fields: List[FormField],
                                  captcha_info: Dict[str, Any]) -> Dict[str, Any]:
        """
        分类页面适合性
        
        Args:
            url: 页面URL
            page_info: 页面信息
            login_form: 登录表单
            form_fields: 表单字段
            captcha_info: 验证码信息
            
        Returns:
            Dict[str, Any]: 适合性评估结果
        """
        try:
            logger.info("开始AI适合性分类...")
            
            # 使用AIClassifier进行适合性评估
            suitability_result = await self.ai_classifier.classify_suitability(
                url, page_info, login_form, form_fields, captcha_info
            )
            
            logger.info(f"AI分类结果: 适合性={suitability_result.get('is_suitable_for_testing')}, "
                       f"置信度={suitability_result.get('confidence_score', 0.0):.2f}")
            
            return suitability_result
            
        except Exception as e:
            logger.error(f"AI分类失败: {str(e)}")
            return {
                'is_suitable_for_testing': False,
                'confidence_score': 0.0,
                'analysis_summary': '分类失败',
                'reasoning': f'AI分类过程发生错误: {str(e)}'
            }
    
    async def _perform_probe_interactions(self, form_fields: List[FormField]) -> List[Dict[str, Any]]:
        """
        执行试探性交互
        
        Args:
            form_fields: 表单字段列表
            
        Returns:
            List[Dict[str, Any]]: 试探交互记录
        """
        probe_attempts = []
        
        try:
            logger.info("开始执行试探性交互...")
            
            # 查找用户名和密码字段
            username_field = None
            password_field = None
            
            for field in form_fields:
                if field.field_type in ['username', 'email']:
                    username_field = field
                elif field.field_type == 'password':
                    password_field = field
            
            if not username_field or not password_field or not self._current_page:
                logger.warning("无法执行试探交互：缺少必要字段或页面")
                return probe_attempts
            
            # 执行简单的试探交互
            test_data = {
                'username': 'test_user_' + str(int(time.time())),
                'password': 'TestPassword123!'
            }
            
            attempt_id = str(uuid.uuid4())
            attempt_start = time.time()
            
            try:
                # 填充表单
                await self._current_page.fill(username_field.selector, test_data['username'])
                await self._current_page.fill(password_field.selector, test_data['password'])
                
                # 查找提交按钮
                submit_selectors = [
                    'button[type="submit"]',
                    'input[type="submit"]',
                    'button:has-text("登录")',
                    'button:has-text("登入")',
                    'button:has-text("Login")',
                    'button:has-text("Sign in")',
                    '.login-btn',
                    '#login-btn'
                ]
                
                submit_clicked = False
                for selector in submit_selectors:
                    if await self.playwright_manager.check_element_exists(selector):
                        await self._current_page.click(selector)
                        submit_clicked = True
                        break
                
                if submit_clicked:
                    # 等待响应
                    await self._current_page.wait_for_timeout(2000)
                    
                    # 检查是否跳转或显示错误信息
                    current_url = self._current_page.url
                    final_status = 'success' if current_url != self._current_page.url else 'failed'
                    
                    probe_attempts.append({
                        'id': attempt_id,
                        'test_username': test_data['username'],
                        'attempt_time': datetime.now().isoformat(),
                        'response_status': final_status,
                        'response_url': current_url,
                        'response_time_ms': int((time.time() - attempt_start) * 1000),
                        'error_type': 'none' if final_status == 'success' else 'invalid_credentials'
                    })
                else:
                    logger.warning("未找到提交按钮")
                    
            except Exception as e:
                logger.warning(f"试探交互失败: {str(e)}")
                probe_attempts.append({
                    'id': attempt_id,
                    'test_username': test_data['username'],
                    'attempt_time': datetime.now().isoformat(),
                    'response_status': 'error',
                    'error_type': 'interaction_failed',
                    'response_message': str(e)
                })
            
            logger.info(f"试探交互完成，执行了 {len(probe_attempts)} 次尝试")
            
        except Exception as e:
            logger.error(f"试探交互过程失败: {str(e)}")
        
        return probe_attempts
    
    async def _cleanup_resources(self):
        """清理资源"""
        try:
            if self._current_page:
                await self.playwright_manager.close_page()
                self._current_page = None
                
        except Exception as e:
            logger.warning(f"清理资源时发生错误: {str(e)}")
    
    async def get_analysis_status(self, analysis_id: str) -> Dict[str, Any]:
        """
        获取分析状态（兼容API端点）
        
        Args:
            analysis_id: 分析ID
            
        Returns:
            Dict[str, Any]: 分析状态信息
        """
        # 这里可以实现分析状态查询逻辑
        return {
            'id': analysis_id,
            'status': 'completed',
            'progress_percentage': 100
        }
    
    async def get_screenshot(self, analysis_id: str, screenshot_type: str = 'initial') -> Optional[str]:
        """
        获取截图文件路径
        
        Args:
            analysis_id: 分析ID
            screenshot_type: 截图类型 (initial, after_probe, final)
            
        Returns:
            Optional[str]: 截图文件路径
        """
        screenshot_filename = f"{analysis_id}_{screenshot_type}.png"
        screenshot_path = Path(self.settings.screenshots_dir) / screenshot_filename
        
        if screenshot_path.exists():
            return str(screenshot_path)
        
        return None
    
    async def cleanup(self):
        """清理所有资源"""
        try:
            await self._cleanup_resources()
            await self.playwright_manager.cleanup()
            logger.info("PageAnalyzer服务资源已清理")
            
        except Exception as e:
            logger.error(f"清理PageAnalyzer资源失败: {str(e)}")
    
    async def __aenter__(self):
        """异步上下文管理器入口"""
        await self.playwright_manager.initialize()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """异步上下文管理器出口"""
        await self.cleanup()

# 全局PageAnalyzer实例
_page_analyzer: Optional[PageAnalyzer] = None

async def get_page_analyzer() -> PageAnalyzer:
    """
    获取PageAnalyzer实例（单例模式）
    
    Returns:
        PageAnalyzer: 页面分析器实例
    """
    global _page_analyzer
    if _page_analyzer is None:
        _page_analyzer = PageAnalyzer()
    return _page_analyzer