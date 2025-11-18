"""
测试任务管理API路由
"""
from fastapi import APIRouter, HTTPException, Depends, Query, BackgroundTasks
from typing import List, Optional
import logging
from datetime import datetime

from ..database.connection import get_db_connection, DatabaseConnection
from ..models.task import TestTask, TestTaskCreate, TaskStatus
from ..core.exceptions import ResourceNotFoundException, create_success_response
from ..services.task_service import TaskService

logger = logging.getLogger(__name__)
router = APIRouter()

@router.post("/", summary="创建测试任务")
async def create_task(
    task: TestTaskCreate,
    background_tasks: BackgroundTasks,
    db: DatabaseConnection = Depends(get_db_connection)
):
    """
    创建新的测试任务
    
    Args:
        task: 任务配置信息
        background_tasks: 后台任务管理器
        db: 数据库连接
        
    Returns:
        dict: 创建结果
    """
    try:
        # 验证网站是否存在
        website_check = db.execute_query("SELECT id, name FROM websites WHERE id = ?", (task.website_id,))
        if not website_check:
            raise ResourceNotFoundException("网站", str(task.website_id))
        
        # 验证密码字典是否存在
        if task.dictionary_id:
            dict_check = db.execute_query("SELECT id, name FROM password_dictionaries WHERE id = ?", (task.dictionary_id,))
            if not dict_check:
                raise ResourceNotFoundException("密码字典", str(task.dictionary_id))
        
        # 获取密码总数
        if task.dictionary_id:
            password_count_query = "SELECT COUNT(*) FROM weak_passwords WHERE dictionary_id = ?"
            total_passwords = db.execute_query(password_count_query, (task.dictionary_id,))[0][0]
        else:
            total_passwords = 0
        
        # 创建任务
        query = """
            INSERT INTO test_tasks (website_id, dictionary_id, username, status, total_passwords)
            VALUES (?, ?, ?, ?, ?)
        """
        
        cursor = db.connection.cursor()
        cursor.execute(query, (
            task.website_id,
            task.dictionary_id,
            task.username,
            TaskStatus.PENDING.value,
            total_passwords
        ))
        
        task_id = cursor.lastrowid
        db.connection.commit()
        
        # 创建任务配置
        config_query = """
            INSERT INTO task_configs (task_id, browser_config, timeout_config, 
                                    retry_count, delay_between_requests, max_concurrent_requests,
                                    screenshot_on_success, screenshot_on_failure)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """
        
        db.execute_update(config_query, (
            task_id,
            '{"browser_type": "chromium", "headless": true}',
            task.timeout_config or 30,
            task.retry_count or 3,
            task.delay_between_requests or 1.0,
            task.max_concurrent_requests or 1,
            task.screenshot_on_success or False,
            task.screenshot_on_failure or True
        ))
        
        # 添加后台任务执行测试
        task_service = TaskService(db)
        background_tasks.add_task(task_service.execute_task, task_id)
        
        logger.info(f"创建测试任务成功: ID {task_id}")
        
        return create_success_response(
            data={
                "task_id": task_id,
                "total_passwords": total_passwords,
                "status": TaskStatus.PENDING.value
            },
            message="测试任务创建成功"
        )
        
    except ResourceNotFoundException:
        raise
    except Exception as e:
        logger.error(f"创建测试任务失败: {e}")
        raise HTTPException(status_code=500, detail="创建测试任务失败")

@router.get("/", summary="获取任务列表")
async def get_tasks(
    skip: int = Query(0, ge=0, description="跳过的记录数"),
    limit: int = Query(50, ge=1, le=100, description="返回的记录数"),
    status: Optional[str] = Query(None, description="任务状态筛选"),
    website_id: Optional[int] = Query(None, description="网站ID筛选"),
    db: DatabaseConnection = Depends(get_db_connection)
):
    """
    获取测试任务列表
    
    Args:
        skip: 跳过的记录数
        limit: 返回的记录数
        status: 状态筛选
        website_id: 网站ID筛选
        db: 数据库连接
        
    Returns:
        dict: 任务列表
    """
    try:
        # 构建查询条件
        where_conditions = []
        params = []
        
        if status:
            where_conditions.append("t.status = ?")
            params.append(status)
        
        if website_id:
            where_conditions.append("t.website_id = ?")
            params.append(website_id)
        
        where_clause = "WHERE " + " AND ".join(where_conditions) if where_conditions else ""
        
        # 获取总数
        count_query = f"SELECT COUNT(*) FROM test_tasks t {where_clause}"
        total = db.execute_query(count_query, tuple(params))[0][0]
        
        # 获取分页数据
        query = f"""
            SELECT t.id, t.website_id, w.name as website_name, t.dictionary_id, 
                   d.name as dictionary_name, t.username, t.status, t.progress,
                   t.total_passwords, t.successful_passwords, t.started_at, 
                   t.completed_at, t.created_at
            FROM test_tasks t
            LEFT JOIN websites w ON t.website_id = w.id
            LEFT JOIN password_dictionaries d ON t.dictionary_id = d.id
            {where_clause}
            ORDER BY t.created_at DESC
            LIMIT ? OFFSET ?
        """
        
        params.extend([limit, skip])
        results = db.execute_query(query, tuple(params))
        
        tasks = []
        for row in results:
            task = TestTask(
                id=row[0],
                website_id=row[1],
                website_name=row[2],
                dictionary_id=row[3],
                dictionary_name=row[4],
                username=row[5],
                status=row[6],
                progress=row[7],
                total_passwords=row[8],
                successful_passwords=row[9],
                started_at=row[10],
                completed_at=row[11],
                created_at=row[12]
            )
            tasks.append(task.dict())
        
        return create_success_response(
            data={
                "tasks": tasks,
                "total": total,
                "skip": skip,
                "limit": limit
            }
        )
        
    except Exception as e:
        logger.error(f"获取任务列表失败: {e}")
        raise HTTPException(status_code=500, detail="获取任务列表失败")

@router.get("/{task_id}", summary="获取任务详情")
async def get_task(task_id: int, db: DatabaseConnection = Depends(get_db_connection)):
    """
    获取指定任务的详细信息
    
    Args:
        task_id: 任务ID
        db: 数据库连接
        
    Returns:
        dict: 任务详情
    """
    try:
        # 获取任务基本信息
        query = """
            SELECT t.id, t.website_id, w.name as website_name, w.url as website_url,
                   t.dictionary_id, d.name as dictionary_name, t.username, t.status,
                   t.progress, t.total_passwords, t.successful_passwords,
                   t.started_at, t.completed_at, t.created_at
            FROM test_tasks t
            LEFT JOIN websites w ON t.website_id = w.id
            LEFT JOIN password_dictionaries d ON t.dictionary_id = d.id
            WHERE t.id = ?
        """
        
        results = db.execute_query(query, (task_id,))
        
        if not results:
            raise ResourceNotFoundException("测试任务", str(task_id))
        
        row = results[0]
        task = TestTask(
            id=row[0],
            website_id=row[1],
            website_name=row[2],
            website_url=row[3],
            dictionary_id=row[4],
            dictionary_name=row[5],
            username=row[6],
            status=row[7],
            progress=row[8],
            total_passwords=row[9],
            successful_passwords=row[10],
            started_at=row[11],
            completed_at=row[12],
            created_at=row[13]
        )
        
        # 获取任务配置
        config_query = """
            SELECT browser_config, timeout_config, retry_count, delay_between_requests,
                   max_concurrent_requests, screenshot_on_success, screenshot_on_failure
            FROM task_configs WHERE task_id = ?
        """
        
        config_results = db.execute_query(config_query, (task_id,))
        if config_results:
            config_row = config_results[0]
            task.config = {
                "browser_config": config_row[0],
                "timeout_config": config_row[1],
                "retry_count": config_row[2],
                "delay_between_requests": config_row[3],
                "max_concurrent_requests": config_row[4],
                "screenshot_on_success": config_row[5],
                "screenshot_on_failure": config_row[6]
            }
        
        return create_success_response(data=task.dict())
        
    except ResourceNotFoundException:
        raise
    except Exception as e:
        logger.error(f"获取任务详情失败: {e}")
        raise HTTPException(status_code=500, detail="获取任务详情失败")

@router.post("/{task_id}/stop", summary="停止任务")
async def stop_task(task_id: int, db: DatabaseConnection = Depends(get_db_connection)):
    """
    停止正在运行的任务
    
    Args:
        task_id: 任务ID
        db: 数据库连接
        
    Returns:
        dict: 停止结果
    """
    try:
        # 检查任务是否存在
        existing = db.execute_query("SELECT id, status FROM test_tasks WHERE id = ?", (task_id,))
        if not existing:
            raise ResourceNotFoundException("测试任务", str(task_id))
        
        current_status = existing[0][1]
        
        if current_status != TaskStatus.RUNNING.value:
            raise HTTPException(status_code=400, detail="只能停止正在运行的任务")
        
        # 更新任务状态为已停止
        db.execute_update(
            "UPDATE test_tasks SET status = ?, completed_at = CURRENT_TIMESTAMP WHERE id = ?",
            (TaskStatus.STOPPED.value, task_id)
        )
        
        logger.info(f"停止任务成功: ID {task_id}")
        
        return create_success_response(message="任务已停止")
        
    except ResourceNotFoundException:
        raise
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"停止任务失败: {e}")
        raise HTTPException(status_code=500, detail="停止任务失败")

@router.delete("/{task_id}", summary="删除任务")
async def delete_task(task_id: int, db: DatabaseConnection = Depends(get_db_connection)):
    """
    删除测试任务
    
    Args:
        task_id: 任务ID
        db: 数据库连接
        
    Returns:
        dict: 删除结果
    """
    try:
        # 检查任务是否存在
        existing = db.execute_query("SELECT id, status FROM test_tasks WHERE id = ?", (task_id,))
        if not existing:
            raise ResourceNotFoundException("测试任务", str(task_id))
        
        current_status = existing[0][1]
        
        # 检查任务是否正在运行
        if current_status == TaskStatus.RUNNING.value:
            raise HTTPException(status_code=400, detail="无法删除正在运行的任务，请先停止任务")
        
        # 删除任务（级联删除相关配置和结果）
        db.execute_update("DELETE FROM test_tasks WHERE id = ?", (task_id,))
        
        logger.info(f"删除任务成功: ID {task_id}")
        
        return create_success_response(message="任务删除成功")
        
    except ResourceNotFoundException:
        raise
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"删除任务失败: {e}")
        raise HTTPException(status_code=500, detail="删除任务失败")