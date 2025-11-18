"""
结果分析API路由
"""
from fastapi import APIRouter, HTTPException, Depends, Query
from typing import List, Optional, Dict, Any
import logging
from datetime import datetime, timedelta

from ..database.connection import get_db_connection, DatabaseConnection
from ..core.exceptions import ResourceNotFoundException, create_success_response

logger = logging.getLogger(__name__)
router = APIRouter()

@router.get("/tasks/{task_id}/results", summary="获取任务测试结果")
async def get_task_results(
    task_id: int,
    skip: int = Query(0, ge=0, description="跳过的记录数"),
    limit: int = Query(100, ge=1, le=1000, description="返回的记录数"),
    result_type: Optional[str] = Query(None, description="结果类型筛选 (success/failure)"),
    db: DatabaseConnection = Depends(get_db_connection)
):
    """
    获取指定任务的测试结果
    
    Args:
        task_id: 任务ID
        skip: 跳过的记录数
        limit: 返回的记录数
        result_type: 结果类型筛选
        db: 数据库连接
        
    Returns:
        dict: 测试结果列表
    """
    try:
        # 检查任务是否存在
        existing = db.execute_query("SELECT id FROM test_tasks WHERE id = ?", (task_id,))
        if not existing:
            raise ResourceNotFoundException("测试任务", str(task_id))
        
        # 构建查询条件
        where_conditions = ["task_id = ?"]
        params = [task_id]
        
        if result_type:
            where_conditions.append("result = ?")
            params.append(result_type)
        
        where_clause = "WHERE " + " AND ".join(where_conditions)
        
        # 获取总数
        count_query = f"SELECT COUNT(*) FROM test_results {where_clause}"
        total = db.execute_query(count_query, tuple(params))[0][0]
        
        # 获取分页数据
        query = f"""
            SELECT id, password, result, screenshot_path, response_time, 
                   error_message, tested_at
            FROM test_results
            {where_clause}
            ORDER BY tested_at DESC
            LIMIT ? OFFSET ?
        """
        
        params.extend([limit, skip])
        results = db.execute_query(query, tuple(params))
        
        test_results = []
        for row in results:
            result = {
                "id": row[0],
                "password": row[1],
                "result": row[2],
                "screenshot_path": row[3],
                "response_time": row[4],
                "error_message": row[5],
                "tested_at": row[6]
            }
            test_results.append(result)
        
        return create_success_response(
            data={
                "task_id": task_id,
                "results": test_results,
                "total": total,
                "skip": skip,
                "limit": limit
            }
        )
        
    except ResourceNotFoundException:
        raise
    except Exception as e:
        logger.error(f"获取任务测试结果失败: {e}")
        raise HTTPException(status_code=500, detail="获取任务测试结果失败")

@router.get("/tasks/{task_id}/summary", summary="获取任务执行摘要")
async def get_task_summary(task_id: int, db: DatabaseConnection = Depends(get_db_connection)):
    """
    获取任务执行的统计摘要
    
    Args:
        task_id: 任务ID
        db: 数据库连接
        
    Returns:
        dict: 任务摘要
    """
    try:
        # 检查任务是否存在并获取基本信息
        task_query = """
            SELECT t.id, t.status, t.total_passwords, t.successful_passwords,
                   t.progress, t.started_at, t.completed_at,
                   w.name as website_name, d.name as dictionary_name
            FROM test_tasks t
            LEFT JOIN websites w ON t.website_id = w.id
            LEFT JOIN password_dictionaries d ON t.dictionary_id = d.id
            WHERE t.id = ?
        """
        
        task_results = db.execute_query(task_query, (task_id,))
        if not task_results:
            raise ResourceNotFoundException("测试任务", str(task_id))
        
        task_row = task_results[0]
        
        # 获取测试结果统计
        stats_query = """
            SELECT 
                result,
                COUNT(*) as count,
                AVG(response_time) as avg_response_time,
                MIN(response_time) as min_response_time,
                MAX(response_time) as max_response_time
            FROM test_results
            WHERE task_id = ?
            GROUP BY result
        """
        
        stats_results = db.execute_query(stats_query, (task_id,))
        
        # 构建统计信息
        result_stats = {}
        total_success = 0
        total_failure = 0
        
        for row in stats_results:
            result_type = row[0]
            stats = {
                "count": row[1],
                "avg_response_time": round(row[2], 3) if row[2] else None,
                "min_response_time": row[3],
                "max_response_time": row[4]
            }
            result_stats[result_type] = stats
            
            if result_type == "success":
                total_success = row[1]
            elif result_type == "failure":
                total_failure = row[1]
        
        # 计算执行时间
        execution_time = None
        if task_row[6]:  # started_at
            if task_row[7]:  # completed_at
                execution_time = (
                    datetime.fromisoformat(task_row[7]) - 
                    datetime.fromisoformat(task_row[6])
                ).total_seconds()
            else:
                # 任务仍在运行
                execution_time = (
                    datetime.now() - 
                    datetime.fromisoformat(task_row[6])
                ).total_seconds()
        
        # 计算成功率
        success_rate = 0
        total_tested = total_success + total_failure
        if total_tested > 0:
            success_rate = round((total_success / total_tested) * 100, 2)
        
        summary = {
            "task_id": task_id,
            "website_name": task_row[8],
            "dictionary_name": task_row[9],
            "status": task_row[1],
            "progress": task_row[4],
            "total_passwords": task_row[2],
            "successful_passwords": task_row[3],
            "tested_passwords": total_tested,
            "success_count": total_success,
            "failure_count": total_failure,
            "success_rate": success_rate,
            "execution_time_seconds": round(execution_time, 2) if execution_time else None,
            "started_at": task_row[6],
            "completed_at": task_row[7],
            "result_statistics": result_stats
        }
        
        return create_success_response(data=summary)
        
    except ResourceNotFoundException:
        raise
    except Exception as e:
        logger.error(f"获取任务摘要失败: {e}")
        raise HTTPException(status_code=500, detail="获取任务摘要失败")

@router.get("/dashboard", summary="获取仪表板统计")
async def get_dashboard_stats(db: DatabaseConnection = Depends(get_db_connection)):
    """
    获取仪表板统计数据
    
    Args:
        db: 数据库连接
        
    Returns:
        dict: 仪表板统计数据
    """
    try:
        # 获取任务统计
        task_stats_query = """
            SELECT status, COUNT(*) as count
            FROM test_tasks
            GROUP BY status
        """
        
        task_stats_results = db.execute_query(task_stats_query)
        task_stats = {row[0]: row[1] for row in task_stats_results}
        
        # 获取网站和字典数量
        websites_count = db.execute_query("SELECT COUNT(*) FROM websites")[0][0]
        dictionaries_count = db.execute_query("SELECT COUNT(*) FROM password_dictionaries")[0][0]
        passwords_count = db.execute_query("SELECT COUNT(*) FROM weak_passwords")[0][0]
        
        # 获取最近7天的任务执行统计
        seven_days_ago = (datetime.now() - timedelta(days=7)).isoformat()
        
        recent_tasks_query = """
            SELECT DATE(created_at) as date, COUNT(*) as count
            FROM test_tasks
            WHERE created_at >= ?
            GROUP BY DATE(created_at)
            ORDER BY date DESC
        """
        
        recent_tasks_results = db.execute_query(recent_tasks_query, (seven_days_ago,))
        
        # 获取成功率最高的网站
        success_rate_query = """
            SELECT w.name, 
                   COUNT(CASE WHEN tr.result = 'success' THEN 1 END) as success_count,
                   COUNT(*) as total_count,
                   ROUND(COUNT(CASE WHEN tr.result = 'success' THEN 1 END) * 100.0 / COUNT(*), 2) as success_rate
            FROM websites w
            JOIN test_tasks t ON w.id = t.website_id
            JOIN test_results tr ON t.id = tr.task_id
            GROUP BY w.id, w.name
            HAVING COUNT(*) >= 10
            ORDER BY success_rate DESC
            LIMIT 5
        """
        
        success_rate_results = db.execute_query(success_rate_query)
        
        dashboard_data = {
            "overview": {
                "total_websites": websites_count,
                "total_dictionaries": dictionaries_count,
                "total_passwords": passwords_count,
                "total_tasks": sum(task_stats.values())
            },
            "task_statistics": task_stats,
            "recent_tasks": [{"date": row[0], "count": row[1]} for row in recent_tasks_results],
            "top_successful_websites": [
                {
                    "name": row[0],
                    "success_count": row[1],
                    "total_tests": row[2],
                    "success_rate": row[3]
                }
                for row in success_rate_results
            ]
        }
        
        return create_success_response(data=dashboard_data)
        
    except Exception as e:
        logger.error(f"获取仪表板统计失败: {e}")
        raise HTTPException(status_code=500, detail="获取仪表板统计失败")

@router.get("/export/{task_id}", summary="导出任务结果")
async def export_task_results(
    task_id: int,
    format: str = Query("json", regex="^(json|csv)$"),
    db: DatabaseConnection = Depends(get_db_connection)
):
    """
    导出任务的测试结果
    
    Args:
        task_id: 任务ID
        format: 导出格式 (json/csv)
        db: 数据库连接
        
    Returns:
        dict: 导出结果
    """
    try:
        # 检查任务是否存在
        existing = db.execute_query("SELECT id FROM test_tasks WHERE id = ?", (task_id,))
        if not existing:
            raise ResourceNotFoundException("测试任务", str(task_id))
        
        # 获取所有测试结果
        query = """
            SELECT password, result, screenshot_path, response_time, 
                   error_message, tested_at
            FROM test_results
            WHERE task_id = ?
            ORDER BY tested_at
        """
        
        results = db.execute_query(query, (task_id,))
        
        export_data = []
        for row in results:
            export_data.append({
                "password": row[0],
                "result": row[1],
                "screenshot_path": row[2],
                "response_time": row[3],
                "error_message": row[4],
                "tested_at": row[5]
            })
        
        # 根据格式返回数据
        if format == "json":
            return create_success_response(
                data={
                    "task_id": task_id,
                    "exported_at": datetime.now().isoformat(),
                    "total_results": len(export_data),
                    "results": export_data
                }
            )
        else:  # csv
            # 构建CSV格式的数据
            csv_data = "password,result,screenshot_path,response_time,error_message,tested_at\n"
            for item in export_data:
                csv_data += f'"{item["password"]}","{item["result"]}","{item["screenshot_path"]}",'
                csv_data += f'{item["response_time"]},"{item["error_message"]}","{item["tested_at"]}"\n'
            
            return create_success_response(
                data={
                    "task_id": task_id,
                    "exported_at": datetime.now().isoformat(),
                    "total_results": len(export_data),
                    "csv_content": csv_data
                }
            )
        
    except ResourceNotFoundException:
        raise
    except Exception as e:
        logger.error(f"导出任务结果失败: {e}")
        raise HTTPException(status_code=500, detail="导出任务结果失败")