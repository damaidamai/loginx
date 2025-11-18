"""
密码字典管理API路由
"""
from fastapi import APIRouter, HTTPException, Depends, Query, UploadFile, File
from typing import List, Optional
import logging
import tempfile
import csv
import io

from ..database.connection import get_db_connection, DatabaseConnection
from ..models.password import PasswordDictionary, PasswordDictionaryCreate, Password
from ..core.exceptions import ResourceNotFoundException, ResourceConflictException, create_success_response

logger = logging.getLogger(__name__)
router = APIRouter()

@router.post("/dictionaries/", summary="创建密码字典")
async def create_dictionary(
    dictionary: PasswordDictionaryCreate, 
    db: DatabaseConnection = Depends(get_db_connection)
):
    """
    创建新的密码字典
    
    Args:
        dictionary: 密码字典信息
        db: 数据库连接
        
    Returns:
        dict: 创建结果
    """
    try:
        # 检查字典名称是否已存在
        existing = db.execute_query("SELECT id FROM password_dictionaries WHERE name = ?", (dictionary.name,))
        if existing:
            raise ResourceConflictException("密码字典", f"名称 '{dictionary.name}' 已存在")
        
        # 插入新字典
        query = """
            INSERT INTO password_dictionaries (name, description, source)
            VALUES (?, ?, ?)
        """
        
        cursor = db.connection.cursor()
        cursor.execute(query, (dictionary.name, dictionary.description, dictionary.source))
        
        dictionary_id = cursor.lastrowid
        db.connection.commit()
        
        logger.info(f"创建密码字典成功: {dictionary.name} (ID: {dictionary_id})")
        
        return create_success_response(
            data={"id": dictionary_id, "name": dictionary.name},
            message="密码字典创建成功"
        )
        
    except ResourceConflictException:
        raise
    except Exception as e:
        logger.error(f"创建密码字典失败: {e}")
        raise HTTPException(status_code=500, detail="创建密码字典失败")

@router.get("/dictionaries/", summary="获取密码字典列表")
async def get_dictionaries(
    skip: int = Query(0, ge=0, description="跳过的记录数"),
    limit: int = Query(50, ge=1, le=100, description="返回的记录数"),
    db: DatabaseConnection = Depends(get_db_connection)
):
    """
    获取密码字典列表
    
    Args:
        skip: 跳过的记录数
        limit: 返回的记录数
        db: 数据库连接
        
    Returns:
        dict: 字典列表
    """
    try:
        # 获取总数
        count_query = "SELECT COUNT(*) FROM password_dictionaries"
        total = db.execute_query(count_query)[0][0]
        
        # 获取分页数据
        query = """
            SELECT id, name, description, source, password_count, created_at
            FROM password_dictionaries
            ORDER BY created_at DESC
            LIMIT ? OFFSET ?
        """
        
        results = db.execute_query(query, (limit, skip))
        
        dictionaries = []
        for row in results:
            dictionary = PasswordDictionary(
                id=row[0],
                name=row[1],
                description=row[2],
                source=row[3],
                password_count=row[4],
                created_at=row[5]
            )
            dictionaries.append(dictionary.dict())
        
        return create_success_response(
            data={
                "dictionaries": dictionaries,
                "total": total,
                "skip": skip,
                "limit": limit
            }
        )
        
    except Exception as e:
        logger.error(f"获取密码字典列表失败: {e}")
        raise HTTPException(status_code=500, detail="获取密码字典列表失败")

@router.post("/dictionaries/{dictionary_id}/upload", summary="上传密码文件")
async def upload_passwords(
    dictionary_id: int,
    file: UploadFile = File(...),
    db: DatabaseConnection = Depends(get_db_connection)
):
    """
    上传密码文件到指定字典
    
    Args:
        dictionary_id: 字典ID
        file: 密码文件
        db: 数据库连接
        
    Returns:
        dict: 上传结果
    """
    try:
        # 检查字典是否存在
        existing = db.execute_query("SELECT id, name FROM password_dictionaries WHERE id = ?", (dictionary_id,))
        if not existing:
            raise ResourceNotFoundException("密码字典", str(dictionary_id))
        
        dictionary_name = existing[0][1]
        
        # 检查文件类型
        if not file.filename.endswith(('.txt', '.csv')):
            raise HTTPException(status_code=400, detail="只支持 .txt 或 .csv 格式的文件")
        
        # 读取文件内容
        content = await file.read()
        
        if file.filename.endswith('.csv'):
            # 处理CSV文件
            passwords = []
            try:
                content_str = content.decode('utf-8')
                csv_reader = csv.reader(io.StringIO(content_str))
                for row in csv_reader:
                    if row:  # 非空行
                        passwords.append(row[0].strip())
            except Exception as e:
                raise HTTPException(status_code=400, detail=f"CSV文件解析失败: {e}")
        else:
            # 处理TXT文件
            content_str = content.decode('utf-8')
            passwords = [line.strip() for line in content_str.splitlines() if line.strip()]
        
        # 去重并过滤
        unique_passwords = list(set(password for password in passwords if password))
        
        if not unique_passwords:
            raise HTTPException(status_code=400, detail="文件中没有有效的密码")
        
        # 批量插入密码
        batch_size = 1000
        total_inserted = 0
        
        for i in range(0, len(unique_passwords), batch_size):
            batch = unique_passwords[i:i + batch_size]
            password_data = [(dictionary_id, password) for password in batch]
            
            query = "INSERT INTO weak_passwords (dictionary_id, password) VALUES (?, ?)"
            db.execute_many(query, password_data)
            total_inserted += len(batch)
        
        # 更新字典的密码数量
        db.execute_update(
            "UPDATE password_dictionaries SET password_count = password_count + ? WHERE id = ?",
            (total_inserted, dictionary_id)
        )
        
        logger.info(f"上传密码文件成功: {dictionary_name}, 新增密码 {total_inserted} 个")
        
        return create_success_response(
            data={
                "dictionary_id": dictionary_id,
                "uploaded_passwords": total_inserted,
                "unique_passwords": len(unique_passwords)
            },
            message="密码文件上传成功"
        )
        
    except (ResourceNotFoundException, HTTPException):
        raise
    except Exception as e:
        logger.error(f"上传密码文件失败: {e}")
        raise HTTPException(status_code=500, detail="上传密码文件失败")

@router.get("/dictionaries/{dictionary_id}/passwords", summary="获取字典中的密码列表")
async def get_dictionary_passwords(
    dictionary_id: int,
    skip: int = Query(0, ge=0, description="跳过的记录数"),
    limit: int = Query(100, ge=1, le=1000, description="返回的记录数"),
    db: DatabaseConnection = Depends(get_db_connection)
):
    """
    获取指定字典中的密码列表
    
    Args:
        dictionary_id: 字典ID
        skip: 跳过的记录数
        limit: 返回的记录数
        db: 数据库连接
        
    Returns:
        dict: 密码列表
    """
    try:
        # 检查字典是否存在
        existing = db.execute_query("SELECT id, name FROM password_dictionaries WHERE id = ?", (dictionary_id,))
        if not existing:
            raise ResourceNotFoundException("密码字典", str(dictionary_id))
        
        # 获取总数
        count_query = "SELECT COUNT(*) FROM weak_passwords WHERE dictionary_id = ?"
        total = db.execute_query(count_query, (dictionary_id,))[0][0]
        
        # 获取分页数据
        query = """
            SELECT id, password, strength_score, common_rank
            FROM weak_passwords
            WHERE dictionary_id = ?
            ORDER BY id
            LIMIT ? OFFSET ?
        """
        
        results = db.execute_query(query, (dictionary_id, limit, skip))
        
        passwords = []
        for row in results:
            password = Password(
                id=row[0],
                dictionary_id=dictionary_id,
                password=row[1],
                strength_score=row[2],
                common_rank=row[3]
            )
            passwords.append(password.dict())
        
        return create_success_response(
            data={
                "dictionary_id": dictionary_id,
                "passwords": passwords,
                "total": total,
                "skip": skip,
                "limit": limit
            }
        )
        
    except ResourceNotFoundException:
        raise
    except Exception as e:
        logger.error(f"获取字典密码列表失败: {e}")
        raise HTTPException(status_code=500, detail="获取字典密码列表失败")

@router.delete("/dictionaries/{dictionary_id}", summary="删除密码字典")
async def delete_dictionary(dictionary_id: int, db: DatabaseConnection = Depends(get_db_connection)):
    """
    删除密码字典
    
    Args:
        dictionary_id: 字典ID
        db: 数据库连接
        
    Returns:
        dict: 删除结果
    """
    try:
        # 检查字典是否存在
        existing = db.execute_query("SELECT id, name FROM password_dictionaries WHERE id = ?", (dictionary_id,))
        if not existing:
            raise ResourceNotFoundException("密码字典", str(dictionary_id))
        
        dictionary_name = existing[0][1]
        
        # 检查是否有相关任务
        task_check = db.execute_query("SELECT COUNT(*) FROM test_tasks WHERE dictionary_id = ?", (dictionary_id,))
        if task_check[0][0] > 0:
            raise HTTPException(
                status_code=400,
                detail=f"无法删除密码字典，存在 {task_check[0][0]} 个相关测试任务"
            )
        
        # 删除字典（级联删除相关密码）
        db.execute_update("DELETE FROM password_dictionaries WHERE id = ?", (dictionary_id,))
        
        logger.info(f"删除密码字典成功: {dictionary_name} (ID: {dictionary_id})")
        
        return create_success_response(message="密码字典删除成功")
        
    except ResourceNotFoundException:
        raise
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"删除密码字典失败: {e}")
        raise HTTPException(status_code=500, detail="删除密码字典失败")