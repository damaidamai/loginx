"""
测试任务执行服务
"""
import asyncio
import logging
from typing import Optional, Dict, Any
from datetime import datetime
import json

from ..database.connection import DatabaseConnection
from ..browser.playwright_manager import PlaywrightManager, BrowserConfig
from ..models.task import TestTask, TaskStatus, TestResult
from ..core.logging import get_structured_logger

logger = get_structured_logger(__name__)


class TaskService:
    """测试任务执行服务"""
    
    def __init__(self, db: DatabaseConnection):
        """
        初始化任务服务
        
        Args:
            db: 数据库连接
        """
        self.db = db
        self.running_tasks: Dict[int, bool] = {}
    
    async def execute_task(self, task_id: int):
        """
        执行测试任务
        
        Args:
            task_id: 任务ID
        """
        if task_id in self.running_tasks:
            logger.warning(f"任务 {task_id} 已在运行中")
            return
        
        self.running_tasks[task_id] = True
        
        try:
            await self._execute_task_internal(task_id)
        except Exception as e:
            logger.error(f"任务 {task_id} 执行异常: {e}", exc_info=True)
            await self._update_task_status(task_id, TaskStatus.FAILED, str(e))
        finally:
            self.running_tasks.pop(task_id, None)
    
    async def _execute_task_internal(self, task_id: int):
        """内部任务执行逻辑"""
        logger.info(f"开始执行任务: {task_id}")
        
        # 获取任务信息
        task_info = await self._get_task_info(task_id)
        if not task_info:
            logger.error(f"任务 {task_id} 不存在")
            return
        
        # 获取网站信息
        website_info = await self._get_website_info(task_info['website_id'])
        if not website_info:
            logger.error(f"网站 {task_info['website_id']} 不存在")
            await self._update_task_status(task_id, TaskStatus.FAILED, "网站信息不存在")
            return
        
        # 获取密码列表
        passwords = await self._get_passwords(task_info['dictionary_id'])
        if not passwords:
            logger.warning(f"任务 {task_id} 没有可用的密码")
            await self._update_task_status(task_id, TaskStatus.COMPLETED)
            return
        
        # 更新任务状态为运行中
        await self._update_task_status(task_id, TaskStatus.RUNNING)
        await self._update_task_progress(task_id, 0, len(passwords))
        
        # 获取任务配置
        task_config = await self._get_task_config(task_id)
        
        # 创建浏览器配置
        browser_config = BrowserConfig(
            timeout=task_config.get('timeout_config', 30) * 1000,
            headless=json.loads(task_config.get('browser_config', '{}')).get('headless', True)
        )
        
        # 执行密码测试
        successful_count = 0
        playwright_manager: Optional[PlaywrightManager] = None
        
        try:
            async with PlaywrightManager(browser_config) as playwright_manager:
                for i, password in enumerate(passwords):
                    # 检查任务是否被停止
                    if not self.running_tasks.get(task_id, False):
                        logger.info(f"任务 {task_id} 被手动停止")
                        await self._update_task_status(task_id, TaskStatus.STOPPED)
                        return
                    
                    # 测试单个密码
                    result = await self._test_password(
                        playwright_manager, 
                        website_info, 
                        password, 
                        task_info.get('username'),
                        task_config,
                        task_id
                    )
                    
                    if result['result'] == 'success':
                        successful_count += 1
                    
                    # 保存测试结果
                    await self._save_test_result(task_id, password, result)
                    
                    # 更新进度
                    progress = int((i + 1) / len(passwords) * 100)
                    await self._update_task_progress(task_id, progress, len(passwords), successful_count)
                    
                    # 延迟
                    delay = task_config.get('delay_between_requests', 1.0)
                    if delay > 0:
                        await asyncio.sleep(delay)
        
        except Exception as e:
            logger.error(f"任务 {task_id} 浏览器执行异常: {e}")
            await self._update_task_status(task_id, TaskStatus.FAILED, str(e))
            return
        
        # 更新任务完成状态
        await self._update_task_status(task_id, TaskStatus.COMPLETED)
        logger.info(f"任务 {task_id} 执行完成，成功密码数: {successful_count}")
    
    async def _get_task_info(self, task_id: int) -> Optional[Dict[str, Any]]:
        """获取任务信息"""
        query = """
            SELECT id, website_id, dictionary_id, username, status, progress,
                   total_passwords, successful_passwords, started_at, created_at
            FROM test_tasks WHERE id = ?
        """
        
        results = self.db.execute_query(query, (task_id,))
        if results:
            row = results[0]
            return {
                'id': row[0],
                'website_id': row[1],
                'dictionary_id': row[2],
                'username': row[3],
                'status': row[4],
                'progress': row[5],
                'total_passwords': row[6],
                'successful_passwords': row[7],
                'started_at': row[8],
                'created_at': row[9]
            }
        return None
    
    async def _get_website_info(self, website_id: int) -> Optional[Dict[str, Any]]:
        """获取网站信息"""
        query = """
            SELECT id, name, url, login_selector, password_selector, 
                   submit_selector, success_indicator, failure_indicator
            FROM websites WHERE id = ?
        """
        
        results = self.db.execute_query(query, (website_id,))
        if results:
            row = results[0]
            return {
                'id': row[0],
                'name': row[1],
                'url': row[2],
                'login_selector': row[3],
                'password_selector': row[4],
                'submit_selector': row[5],
                'success_indicator': row[6],
                'failure_indicator': row[7]
            }
        return None
    
    async def _get_passwords(self, dictionary_id: Optional[int]) -> list:
        """获取密码列表"""
        if not dictionary_id:
            return []
        
        query = "SELECT password FROM weak_passwords WHERE dictionary_id = ? ORDER BY id"
        results = self.db.execute_query(query, (dictionary_id,))
        return [row[0] for row in results]
    
    async def _get_task_config(self, task_id: int) -> Dict[str, Any]:
        """获取任务配置"""
        query = """
            SELECT browser_config, timeout_config, retry_count, delay_between_requests,
                   max_concurrent_requests, screenshot_on_success, screenshot_on_failure
            FROM task_configs WHERE task_id = ?
        """
        
        results = self.db.execute_query(query, (task_id,))
        if results:
            row = results[0]
            return {
                'browser_config': row[0] or '{}',
                'timeout_config': row[1] or 30,
                'retry_count': row[2] or 3,
                'delay_between_requests': row[3] or 1.0,
                'max_concurrent_requests': row[4] or 1,
                'screenshot_on_success': row[5] or False,
                'screenshot_on_failure': row[6] or True
            }
        
        # 返回默认配置
        return {
            'browser_config': '{}',
            'timeout_config': 30,
            'retry_count': 3,
            'delay_between_requests': 1.0,
            'max_concurrent_requests': 1,
            'screenshot_on_success': False,
            'screenshot_on_failure': True
        }
    
    async def _test_password(
        self, 
        playwright_manager: PlaywrightManager,
        website_info: Dict[str, Any],
        password: str,
        username: Optional[str],
        task_config: Dict[str, Any],
        task_id: int
    ) -> Dict[str, Any]:
        """测试单个密码"""
        start_time = datetime.now()
        result = {
            'result': 'failure',
            'screenshot_path': None,
            'response_time': None,
            'error_message': None
        }
        
        retry_count = task_config.get('retry_count', 3)
        
        for attempt in range(retry_count):
            try:
                # 导航到网站
                if not await playwright_manager.navigate_to(website_info['url']):
                    raise Exception("无法导航到网站")
                
                # 填充登录信息
                if username:
                    if not await playwright_manager.fill_input(
                        website_info['login_selector'], username
                    ):
                        raise Exception("无法填充用户名")
                
                if not await playwright_manager.fill_input(
                    website_info['password_selector'], password
                ):
                    raise Exception("无法填充密码")
                
                # 点击提交按钮
                if not await playwright_manager.click_button(website_info['submit_selector']):
                    raise Exception("无法点击提交按钮")
                
                # 等待页面加载
                await asyncio.sleep(2)
                
                # 检查登录结果
                success = await self._check_login_result(
                    playwright_manager, website_info
                )
                
                result['result'] = 'success' if success else 'failure'
                
                # 截图
                screenshot_needed = (
                    (success and task_config.get('screenshot_on_success')) or
                    (not success and task_config.get('screenshot_on_failure'))
                )
                
                if screenshot_needed:
                    screenshot_path = f"data/screenshots/{task_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{password}.png"
                    if await playwright_manager.take_screenshot(screenshot_path):
                        result['screenshot_path'] = screenshot_path
                
                break  # 成功或失败，无需重试
                
            except Exception as e:
                error_msg = f"测试失败 (尝试 {attempt + 1}/{retry_count}): {e}"
                logger.debug(error_msg)
                result['error_message'] = error_msg
                
                if attempt == retry_count - 1:
                    result['error_message'] = f"所有重试均失败: {error_msg}"
                
                # 短暂延迟后重试
                if attempt < retry_count - 1:
                    await asyncio.sleep(1)
        
        # 计算响应时间
        end_time = datetime.now()
        result['response_time'] = (end_time - start_time).total_seconds() * 1000
        
        return result
    
    async def _check_login_result(
        self, 
        playwright_manager: PlaywrightManager,
        website_info: Dict[str, Any]
    ) -> bool:
        """检查登录结果"""
        try:
            # 检查成功指示器
            if website_info.get('success_indicator'):
                if await playwright_manager.check_element_exists(website_info['success_indicator']):
                    return True
            
            # 检查失败指示器
            if website_info.get('failure_indicator'):
                if await playwright_manager.check_element_exists(website_info['failure_indicator']):
                    return False
            
            # 默认根据页面内容判断
            page_content = await playwright_manager.get_page_content()
            
            # 简单的成功/失败判断逻辑
            success_keywords = ['dashboard', 'welcome', 'logout', 'profile', '设置', '仪表板']
            failure_keywords = ['error', 'invalid', 'incorrect', 'failed', '错误', '失败']
            
            page_lower = page_content.lower()
            
            # 检查失败关键词
            for keyword in failure_keywords:
                if keyword in page_lower:
                    return False
            
            # 检查成功关键词
            for keyword in success_keywords:
                if keyword in page_lower:
                    return True
            
            # 默认认为成功（避免误判）
            return True
            
        except Exception as e:
            logger.warning(f"检查登录结果时出错: {e}")
            return False
    
    async def _save_test_result(self, task_id: int, password: str, result: Dict[str, Any]):
        """保存测试结果"""
        query = """
            INSERT INTO test_results (task_id, password, result, screenshot_path, 
                                    response_time, error_message)
            VALUES (?, ?, ?, ?, ?, ?)
        """
        
        self.db.execute_update(query, (
            task_id,
            password,
            result['result'],
            result['screenshot_path'],
            result['response_time'],
            result['error_message']
        ))
    
    async def _update_task_status(self, task_id: int, status: TaskStatus, error_message: str = None):
        """更新任务状态"""
        if status in [TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.STOPPED]:
            query = """
                UPDATE test_tasks 
                SET status = ?, completed_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """
            self.db.execute_update(query, (status.value, task_id))
        else:
            query = "UPDATE test_tasks SET status = ? WHERE id = ?"
            self.db.execute_update(query, (status.value, task_id))
        
        logger.info(f"任务 {task_id} 状态更新为: {status.value}")
    
    async def _update_task_progress(self, task_id: int, progress: int, total_passwords: int, successful_passwords: int = None):
        """更新任务进度"""
        if successful_passwords is not None:
            query = """
                UPDATE test_tasks 
                SET progress = ?, total_passwords = ?, successful_passwords = ?
                WHERE id = ?
            """
            self.db.execute_update(query, (progress, total_passwords, successful_passwords, task_id))
        else:
            query = """
                UPDATE test_tasks 
                SET progress = ?, total_passwords = ?
                WHERE id = ?
            """
            self.db.execute_update(query, (progress, total_passwords, task_id))