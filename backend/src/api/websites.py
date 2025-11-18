"""
网站管理API路由
"""
from fastapi import APIRouter, HTTPException, Depends, Query
from typing import List, Optional
import logging

from ..database.connection import get_db_connection, DatabaseConnection
from ..models.website import Website, WebsiteCreate, WebsiteUpdate
from ..core.exceptions import ResourceNotFoundException, ResourceConflictException, create_success_response

logger = logging.getLogger(__name__)
router = APIRouter()

@router.post("/", summary="创建网站配置")
async def create_website(website: WebsiteCreate, db: DatabaseConnection = Depends(get_db_connection)):
    """
    创建新的网站配置
    
    Args:
        website: 网站配置信息
        db: 数据库连接
        
    Returns:
        dict: 创建结果
    """
    try:
        # 检查网站名称是否已存在
        existing = db.execute_query("SELECT id FROM websites WHERE name = ?", (website.name,))
        if existing:
            raise ResourceConflictException("网站", f"名称 '{website.name}' 已存在")
        
        # 插入新网站配置
        query = """
            INSERT INTO websites (name, url, login_selector, password_selector, 
                                 submit_selector, success_indicator, failure_indicator)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """
        
        cursor = db.connection.cursor()
        cursor.execute(query, (
            website.name,
            website.url,
            website.login_selector,
            website.password_selector,
            website.submit_selector,
            website.success_indicator,
            website.failure_indicator
        ))
        
        website_id = cursor.lastrowid
        db.connection.commit()
        
        logger.info(f"创建网站配置成功: {website.name} (ID: {website_id})")
        
        return create_success_response(
            data={"id": website_id, "name": website.name},
            message="网站配置创建成功"
        )
        
    except ResourceConflictException:
        raise
    except Exception as e:
        logger.error(f"创建网站配置失败: {e}")
        raise HTTPException(status_code=500, detail="创建网站配置失败")

@router.get("/", summary="获取网站列表")
async def get_websites(
    skip: int = Query(0, ge=0, description="跳过的记录数"),
    limit: int = Query(50, ge=1, le=100, description="返回的记录数"),
    db: DatabaseConnection = Depends(get_db_connection)
):
    """
    获取网站配置列表
    
    Args:
        skip: 跳过的记录数
        limit: 返回的记录数
        db: 数据库连接
        
    Returns:
        dict: 网站列表
    """
    try:
        # 获取总数
        count_query = "SELECT COUNT(*) FROM websites"
        total = db.execute_query(count_query)[0][0]
        
        # 获取分页数据
        query = """
            SELECT id, name, url, login_selector, password_selector, 
                   submit_selector, success_indicator, failure_indicator,
                   created_at, updated_at
            FROM websites
            ORDER BY created_at DESC
            LIMIT ? OFFSET ?
        """
        
        results = db.execute_query(query, (limit, skip))
        
        websites = []
        for row in results:
            website = Website(
                id=row[0],
                name=row[1],
                url=row[2],
                login_selector=row[3],
                password_selector=row[4],
                submit_selector=row[5],
                success_indicator=row[6],
                failure_indicator=row[7],
                created_at=row[8],
                updated_at=row[9]
            )
            websites.append(website.dict())
        
        return create_success_response(
            data={
                "websites": websites,
                "total": total,
                "skip": skip,
                "limit": limit
            }
        )
        
    except Exception as e:
        logger.error(f"获取网站列表失败: {e}")
        raise HTTPException(status_code=500, detail="获取网站列表失败")

@router.get("/{website_id}", summary="获取网站详情")
async def get_website(website_id: int, db: DatabaseConnection = Depends(get_db_connection)):
    """
    获取指定网站配置的详细信息
    
    Args:
        website_id: 网站ID
        db: 数据库连接
        
    Returns:
        dict: 网站详情
    """
    try:
        query = """
            SELECT id, name, url, login_selector, password_selector,
                   submit_selector, success_indicator, failure_indicator,
                   created_at, updated_at
            FROM websites WHERE id = ?
        """
        
        results = db.execute_query(query, (website_id,))
        
        if not results:
            raise ResourceNotFoundException("网站", str(website_id))
        
        row = results[0]
        website = Website(
            id=row[0],
            name=row[1],
            url=row[2],
            login_selector=row[3],
            password_selector=row[4],
            submit_selector=row[5],
            success_indicator=row[6],
            failure_indicator=row[7],
            created_at=row[8],
            updated_at=row[9]
        )
        
        return create_success_response(data=website.dict())
        
    except ResourceNotFoundException:
        raise
    except Exception as e:
        logger.error(f"获取网站详情失败: {e}")
        raise HTTPException(status_code=500, detail="获取网站详情失败")

@router.put("/{website_id}", summary="更新网站配置")
async def update_website(
    website_id: int, 
    website_update: WebsiteUpdate, 
    db: DatabaseConnection = Depends(get_db_connection)
):
    """
    更新网站配置
    
    Args:
        website_id: 网站ID
        website_update: 更新数据
        db: 数据库连接
        
    Returns:
        dict: 更新结果
    """
    try:
        # 检查网站是否存在
        existing = db.execute_query("SELECT id FROM websites WHERE id = ?", (website_id,))
        if not existing:
            raise ResourceNotFoundException("网站", str(website_id))
        
        # 如果更新名称，检查名称是否冲突
        if website_update.name:
            name_check = db.execute_query(
                "SELECT id FROM websites WHERE name = ? AND id != ?", 
                (website_update.name, website_id)
            )
            if name_check:
                raise ResourceConflictException("网站", f"名称 '{website_update.name}' 已存在")
        
        # 构建更新语句
        update_fields = []
        update_values = []
        
        if website_update.name:
            update_fields.append("name = ?")
            update_values.append(website_update.name)
        
        if website_update.url:
            update_fields.append("url = ?")
            update_values.append(website_update.url)
        
        if website_update.login_selector:
            update_fields.append("login_selector = ?")
            update_values.append(website_update.login_selector)
        
        if website_update.password_selector:
            update_fields.append("password_selector = ?")
            update_values.append(website_update.password_selector)
        
        if website_update.submit_selector:
            update_fields.append("submit_selector = ?")
            update_values.append(website_update.submit_selector)
        
        if website_update.success_indicator is not None:
            update_fields.append("success_indicator = ?")
            update_values.append(website_update.success_indicator)
        
        if website_update.failure_indicator is not None:
            update_fields.append("failure_indicator = ?")
            update_values.append(website_update.failure_indicator)
        
        if not update_fields:
            raise HTTPException(status_code=400, detail="没有提供更新字段")
        
        update_fields.append("updated_at = CURRENT_TIMESTAMP")
        update_values.append(website_id)
        
        query = f"UPDATE websites SET {', '.join(update_fields)} WHERE id = ?"
        
        db.execute_update(query, tuple(update_values))
        
        logger.info(f"更新网站配置成功: ID {website_id}")
        
        return create_success_response(message="网站配置更新成功")
        
    except (ResourceNotFoundException, ResourceConflictException):
        raise
    except Exception as e:
        logger.error(f"更新网站配置失败: {e}")
        raise HTTPException(status_code=500, detail="更新网站配置失败")

@router.delete("/{website_id}", summary="删除网站配置")
async def delete_website(website_id: int, db: DatabaseConnection = Depends(get_db_connection)):
    """
    删除网站配置
    
    Args:
        website_id: 网站ID
        db: 数据库连接
        
    Returns:
        dict: 删除结果
    """
    try:
        # 检查网站是否存在
        existing = db.execute_query("SELECT id, name FROM websites WHERE id = ?", (website_id,))
        if not existing:
            raise ResourceNotFoundException("网站", str(website_id))
        
        website_name = existing[0][1]
        
        # 检查是否有相关任务
        task_check = db.execute_query("SELECT COUNT(*) FROM test_tasks WHERE website_id = ?", (website_id,))
        if task_check[0][0] > 0:
            raise HTTPException(
                status_code=400, 
                detail=f"无法删除网站配置，存在 {task_check[0][0]} 个相关测试任务"
            )
        
        # 删除网站配置
        db.execute_update("DELETE FROM websites WHERE id = ?", (website_id,))
        
        logger.info(f"删除网站配置成功: {website_name} (ID: {website_id})")
        
        return create_success_response(message="网站配置删除成功")
        
    except ResourceNotFoundException:
        raise
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"删除网站配置失败: {e}")
        raise HTTPException(status_code=500, detail="删除网站配置失败")