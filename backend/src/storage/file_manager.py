"""
文件存储管理器
用于管理截图、DOM快照和其他测试文件的存储、组织和清理
"""

import os
import shutil
import hashlib
import time
import json
import zipfile
from pathlib import Path
from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass, asdict
from datetime import datetime, timezone, timedelta
from enum import Enum
import asyncio
import aiofiles
from concurrent.futures import ThreadPoolExecutor

from ..core.config import get_settings
from ..core.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()

class FileType(str, Enum):
    """文件类型枚举"""
    SCREENSHOT = "screenshot"
    DOM_SNAPSHOT = "dom_snapshot"
    NETWORK_LOG = "network_log"
    CONSOLE_LOG = "console_log"
    VIDEO = "video"
    TRACE = "trace"
    REPORT = "report"
    TEMP = "temp"

class StorageStatus(str, Enum):
    """存储状态枚举"""
    ACTIVE = "活跃"
    ARCHIVED = "已归档"
    DELETED = "已删除"
    CORRUPTED = "已损坏"

@dataclass
class FileInfo:
    """文件信息类"""
    file_id: str
    file_name: str
    file_path: str
    file_type: FileType
    file_size: int
    checksum: str
    created_at: datetime
    last_accessed: datetime
    status: StorageStatus
    task_id: Optional[str] = None
    website_id: Optional[str] = None
    metadata: Dict[str, Any] = None
    tags: List[str] = None
    
    def __post_init__(self):
        """初始化后处理"""
        if self.metadata is None:
            self.metadata = {}
        if self.tags is None:
            self.tags = []

@dataclass
class StorageConfig:
    """存储配置类"""
    base_path: str = "data/storage"
    max_storage_size_gb: int = 10
    max_file_age_days: int = 30
    compression_enabled: bool = True
    auto_cleanup: bool = True
    cleanup_interval_hours: int = 24
    backup_enabled: bool = False
    backup_path: Optional[str] = None
    
    # 文件类型配置
    screenshot_format: str = "png"
    screenshot_quality: int = 90
    video_format: str = "webm"
    trace_enabled: bool = True

class FileStorageManager:
    """文件存储管理器"""
    
    def __init__(self, config: Optional[StorageConfig] = None):
        """
        初始化文件存储管理器
        
        Args:
            config: 存储配置
        """
        self.config = config or StorageConfig()
        self.base_path = Path(self.config.base_path)
        self.file_index: Dict[str, FileInfo] = {}
        self.executor = ThreadPoolExecutor(max_workers=4)
        self._cleanup_task: Optional[asyncio.Task] = None
        
        # 目录结构
        self.screenshots_dir = self.base_path / "screenshots"
        self.dom_snapshots_dir = self.base_path / "dom_snapshots"
        self.logs_dir = self.base_path / "logs"
        self.videos_dir = self.base_path / "videos"
        self.traces_dir = self.base_path / "traces"
        self.reports_dir = self.base_path / "reports"
        self.temp_dir = self.base_path / "temp"
        self.archive_dir = self.base_path / "archive"
        
        logger.info(f"文件存储管理器已初始化，基础路径: {self.base_path}")
    
    def initialize(self):
        """初始化存储管理器"""
        try:
            # 创建所有必要的目录
            self._create_directories()
            
            # 加载文件索引
            self._load_file_index()
            
            # 启动自动清理任务
            if self.config.auto_cleanup:
                self._start_cleanup_task()
            
            logger.info("文件存储管理器初始化完成")
            
        except Exception as e:
            logger.error(f"文件存储管理器初始化失败: {e}")
            raise
    
    def _create_directories(self):
        """创建目录结构"""
        directories = [
            self.base_path,
            self.screenshots_dir,
            self.dom_snapshots_dir,
            self.logs_dir,
            self.videos_dir,
            self.traces_dir,
            self.reports_dir,
            self.temp_dir,
            self.archive_dir
        ]
        
        for directory in directories:
            directory.mkdir(parents=True, exist_ok=True)
            logger.debug(f"创建目录: {directory}")
    
    def _load_file_index(self):
        """加载文件索引"""
        index_file = self.base_path / "file_index.json"
        
        if index_file.exists():
            try:
                with open(index_file, 'r', encoding='utf-8') as f:
                    index_data = json.load(f)
                
                for file_id, file_data in index_data.items():
                    # 转换时间戳字符串为datetime对象
                    if 'created_at' in file_data:
                        file_data['created_at'] = datetime.fromisoformat(
                            file_data['created_at'].replace('Z', '+00:00')
                        )
                    if 'last_accessed' in file_data:
                        file_data['last_accessed'] = datetime.fromisoformat(
                            file_data['last_accessed'].replace('Z', '+00:00')
                        )
                    
                    # 转换文件类型和状态
                    file_data['file_type'] = FileType(file_data['file_type'])
                    file_data['status'] = StorageStatus(file_data['status'])
                    
                    file_info = FileInfo(**file_data)
                    
                    # 验证文件是否存在
                    if Path(file_info.file_path).exists():
                        self.file_index[file_id] = file_info
                    else:
                        logger.warning(f"索引中的文件不存在: {file_info.file_path}")
                
                logger.info(f"加载了 {len(self.file_index)} 个文件的索引")
                
            except Exception as e:
                logger.error(f"加载文件索引失败: {e}")
                # 如果索引损坏，重建索引
                self._rebuild_file_index()
        else:
            logger.info("文件索引不存在，将创建新索引")
            self._rebuild_file_index()
    
    def _save_file_index(self):
        """保存文件索引"""
        index_file = self.base_path / "file_index.json"
        
        try:
            # 转换为可序列化的格式
            serializable_index = {}
            for file_id, file_info in self.file_index.items():
                data = asdict(file_info)
                # 转换datetime对象为字符串
                if isinstance(data['created_at'], datetime):
                    data['created_at'] = data['created_at'].isoformat()
                if isinstance(data['last_accessed'], datetime):
                    data['last_accessed'] = data['last_accessed'].isoformat()
                # 转换枚举为字符串
                if isinstance(data['file_type'], FileType):
                    data['file_type'] = data['file_type'].value
                if isinstance(data['status'], StorageStatus):
                    data['status'] = data['status'].value
                
                serializable_index[file_id] = data
            
            # 写入文件
            with open(index_file, 'w', encoding='utf-8') as f:
                json.dump(serializable_index, f, ensure_ascii=False, indent=2)
            
            logger.debug(f"保存了 {len(self.file_index)} 个文件的索引")
            
        except Exception as e:
            logger.error(f"保存文件索引失败: {e}")
    
    def _rebuild_file_index(self):
        """重建文件索引"""
        logger.info("开始重建文件索引...")
        
        self.file_index.clear()
        
        # 扫描所有目录
        for file_path in self.base_path.rglob("*"):
            if file_path.is_file() and file_path.name != "file_index.json":
                try:
                    file_info = self._create_file_info_from_path(file_path)
                    if file_info:
                        self.file_index[file_info.file_id] = file_info
                except Exception as e:
                    logger.warning(f"为文件创建索引失败 {file_path}: {e}")
        
        self._save_file_index()
        logger.info(f"重建索引完成，共 {len(self.file_index)} 个文件")
    
    def _create_file_info_from_path(self, file_path: Path) -> Optional[FileInfo]:
        """从文件路径创建文件信息"""
        try:
            stat = file_path.stat()
            
            # 确定文件类型
            file_type = self._determine_file_type(file_path)
            
            # 计算文件校验和
            checksum = self._calculate_file_checksum(file_path)
            
            # 生成文件ID
            file_id = hashlib.md5(str(file_path).encode()).hexdigest()
            
            return FileInfo(
                file_id=file_id,
                file_name=file_path.name,
                file_path=str(file_path),
                file_type=file_type,
                file_size=stat.st_size,
                checksum=checksum,
                created_at=datetime.fromtimestamp(stat.st_ctime, timezone.utc),
                last_accessed=datetime.fromtimestamp(stat.st_atime, timezone.utc),
                status=StorageStatus.ACTIVE
            )
            
        except Exception as e:
            logger.error(f"创建文件信息失败 {file_path}: {e}")
            return None
    
    def _determine_file_type(self, file_path: Path) -> FileType:
        """确定文件类型"""
        path_str = str(file_path).lower()
        
        if "screenshot" in path_str or file_path.suffix in ['.png', '.jpg', '.jpeg']:
            return FileType.SCREENSHOT
        elif "dom_snapshot" in path_str or file_path.suffix == '.json':
            return FileType.DOM_SNAPSHOT
        elif "network_log" in path_str or "network" in path_str:
            return FileType.NETWORK_LOG
        elif "console_log" in path_str or "console" in path_str:
            return FileType.CONSOLE_LOG
        elif "video" in path_str or file_path.suffix in ['.webm', '.mp4']:
            return FileType.VIDEO
        elif "trace" in path_str or file_path.suffix in ['.zip', '.trace']:
            return FileType.TRACE
        elif "report" in path_str or file_path.suffix in ['.html', '.pdf']:
            return FileType.REPORT
        elif "temp" in path_str:
            return FileType.TEMP
        else:
            return FileType.TEMP  # 默认类型
    
    def _calculate_file_checksum(self, file_path: Path) -> str:
        """计算文件校验和"""
        try:
            hash_md5 = hashlib.md5()
            with open(file_path, 'rb') as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    hash_md5.update(chunk)
            return hash_md5.hexdigest()
        except Exception as e:
            logger.error(f"计算文件校验和失败 {file_path}: {e}")
            return ""
    
    def _get_directory_for_type(self, file_type: FileType) -> Path:
        """根据文件类型获取存储目录"""
        type_dirs = {
            FileType.SCREENSHOT: self.screenshots_dir,
            FileType.DOM_SNAPSHOT: self.dom_snapshots_dir,
            FileType.NETWORK_LOG: self.logs_dir,
            FileType.CONSOLE_LOG: self.logs_dir,
            FileType.VIDEO: self.videos_dir,
            FileType.TRACE: self.traces_dir,
            FileType.REPORT: self.reports_dir,
            FileType.TEMP: self.temp_dir
        }
        
        return type_dirs.get(file_type, self.temp_dir)
    
    def _generate_unique_filename(self, file_type: FileType, extension: str = None) -> str:
        """生成唯一文件名"""
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
        random_id = hashlib.md5(timestamp.encode()).hexdigest()[:8]
        
        if not extension:
            extensions = {
                FileType.SCREENSHOT: self.config.screenshot_format,
                FileType.DOM_SNAPSHOT: "json",
                FileType.VIDEO: self.config.video_format,
                FileType.TRACE: "zip",
                FileType.REPORT: "html"
            }
            extension = extensions.get(file_type, "dat")
        
        return f"{file_type.value}_{timestamp}_{random_id}.{extension}"
    
    async def save_file(self, 
                       content: Union[str, bytes], 
                       file_type: FileType,
                       file_name: Optional[str] = None,
                       task_id: Optional[str] = None,
                       website_id: Optional[str] = None,
                       metadata: Optional[Dict[str, Any]] = None,
                       tags: Optional[List[str]] = None) -> str:
        """
        保存文件
        
        Args:
            content: 文件内容（字符串或字节）
            file_type: 文件类型
            file_name: 文件名（可选）
            task_id: 任务ID（可选）
            website_id: 网站ID（可选）
            metadata: 元数据（可选）
            tags: 标签列表（可选）
            
        Returns:
            str: 文件ID
        """
        try:
            # 确定文件名
            if not file_name:
                file_name = self._generate_unique_filename(file_type)
            
            # 确定保存目录
            save_dir = self._get_directory_for_type(file_type)
            file_path = save_dir / file_name
            
            # 保存文件
            if isinstance(content, str):
                async with aiofiles.open(file_path, 'w', encoding='utf-8') as f:
                    await f.write(content)
            else:
                async with aiofiles.open(file_path, 'wb') as f:
                    await f.write(content)
            
            # 创建文件信息
            stat = file_path.stat()
            checksum = await asyncio.get_event_loop().run_in_executor(
                self.executor, self._calculate_file_checksum, file_path
            )
            file_id = hashlib.md5(str(file_path).encode()).hexdigest()
            
            file_info = FileInfo(
                file_id=file_id,
                file_name=file_name,
                file_path=str(file_path),
                file_type=file_type,
                file_size=stat.st_size,
                checksum=checksum,
                created_at=datetime.now(timezone.utc),
                last_accessed=datetime.now(timezone.utc),
                status=StorageStatus.ACTIVE,
                task_id=task_id,
                website_id=website_id,
                metadata=metadata or {},
                tags=tags or []
            )
            
            # 添加到索引
            self.file_index[file_id] = file_info
            
            # 保存索引
            await asyncio.get_event_loop().run_in_executor(
                self.executor, self._save_file_index
            )
            
            logger.info(f"文件保存成功: {file_path} (ID: {file_id})")
            return file_id
            
        except Exception as e:
            logger.error(f"保存文件失败: {e}")
            raise
    
    async def get_file(self, file_id: str) -> Optional[bytes]:
        """
        获取文件内容
        
        Args:
            file_id: 文件ID
            
        Returns:
            Optional[bytes]: 文件内容，如果文件不存在返回None
        """
        try:
            if file_id not in self.file_index:
                logger.warning(f"文件ID不存在: {file_id}")
                return None
            
            file_info = self.file_index[file_id]
            file_path = Path(file_info.file_path)
            
            if not file_path.exists():
                logger.warning(f"文件不存在: {file_path}")
                file_info.status = StorageStatus.DELETED
                return None
            
            # 更新最后访问时间
            file_info.last_accessed = datetime.now(timezone.utc)
            
            # 读取文件内容
            async with aiofiles.open(file_path, 'rb') as f:
                content = await f.read()
            
            logger.debug(f"读取文件成功: {file_path}")
            return content
            
        except Exception as e:
            logger.error(f"获取文件失败 {file_id}: {e}")
            return None
    
    def get_file_info(self, file_id: str) -> Optional[FileInfo]:
        """
        获取文件信息
        
        Args:
            file_id: 文件ID
            
        Returns:
            Optional[FileInfo]: 文件信息，如果不存在返回None
        """
        return self.file_index.get(file_id)
    
    def list_files(self, 
                   file_type: Optional[FileType] = None,
                   task_id: Optional[str] = None,
                   website_id: Optional[str] = None,
                   status: Optional[StorageStatus] = None,
                   limit: int = 100,
                   offset: int = 0) -> List[FileInfo]:
        """
        列出文件
        
        Args:
            file_type: 文件类型过滤
            task_id: 任务ID过滤
            website_id: 网站ID过滤
            status: 状态过滤
            limit: 限制数量
            offset: 偏移量
            
        Returns:
            List[FileInfo]: 文件信息列表
        """
        files = list(self.file_index.values())
        
        # 应用过滤条件
        if file_type:
            files = [f for f in files if f.file_type == file_type]
        
        if task_id:
            files = [f for f in files if f.task_id == task_id]
        
        if website_id:
            files = [f for f in files if f.website_id == website_id]
        
        if status:
            files = [f for f in files if f.status == status]
        
        # 按创建时间倒序排序
        files.sort(key=lambda x: x.created_at, reverse=True)
        
        # 应用分页
        return files[offset:offset + limit]
    
    async def delete_file(self, file_id: str, permanent: bool = False) -> bool:
        """
        删除文件
        
        Args:
            file_id: 文件ID
            permanent: 是否永久删除
            
        Returns:
            bool: 删除是否成功
        """
        try:
            if file_id not in self.file_index:
                logger.warning(f"文件ID不存在: {file_id}")
                return False
            
            file_info = self.file_index[file_id]
            file_path = Path(file_info.file_path)
            
            if permanent:
                # 永久删除
                if file_path.exists():
                    await asyncio.get_event_loop().run_in_executor(
                        self.executor, os.remove, file_path
                    )
                
                del self.file_index[file_id]
                logger.info(f"永久删除文件: {file_path}")
                
            else:
                # 软删除（移动到归档）
                archive_path = self.archive_dir / file_info.file_name
                
                if file_path.exists():
                    await asyncio.get_event_loop().run_in_executor(
                        self.executor, shutil.move, file_path, archive_path
                    )
                
                file_info.status = StorageStatus.ARCHIVED
                file_info.file_path = str(archive_path)
                logger.info(f"归档文件: {file_path} -> {archive_path}")
            
            # 保存索引
            await asyncio.get_event_loop().run_in_executor(
                self.executor, self._save_file_index
            )
            
            return True
            
        except Exception as e:
            logger.error(f"删除文件失败 {file_id}: {e}")
            return False
    
    def get_storage_stats(self) -> Dict[str, Any]:
        """
        获取存储统计信息
        
        Returns:
            Dict[str, Any]: 存储统计信息
        """
        try:
            total_files = len(self.file_index)
            total_size = sum(f.file_size for f in self.file_index.values() if f.status == StorageStatus.ACTIVE)
            
            # 按类型统计
            type_stats = {}
            for file_type in FileType:
                files = [f for f in self.file_index.values() if f.file_type == file_type and f.status == StorageStatus.ACTIVE]
                type_stats[file_type.value] = {
                    "count": len(files),
                    "size": sum(f.file_size for f in files)
                }
            
            # 按状态统计
            status_stats = {}
            for status in StorageStatus:
                files = [f for f in self.file_index.values() if f.status == status]
                status_stats[status.value] = {
                    "count": len(files),
                    "size": sum(f.file_size for f in files)
                }
            
            # 磁盘使用情况
            disk_usage = shutil.disk_usage(self.base_path)
            
            return {
                "total_files": total_files,
                "total_size_bytes": total_size,
                "total_size_mb": round(total_size / 1024 / 1024, 2),
                "by_type": type_stats,
                "by_status": status_stats,
                "disk_usage": {
                    "total_gb": round(disk_usage.total / 1024 / 1024 / 1024, 2),
                    "used_gb": round(disk_usage.used / 1024 / 1024 / 1024, 2),
                    "free_gb": round(disk_usage.free / 1024 / 1024 / 1024, 2)
                },
                "config": {
                    "max_storage_size_gb": self.config.max_storage_size_gb,
                    "max_file_age_days": self.config.max_file_age_days,
                    "auto_cleanup": self.config.auto_cleanup
                }
            }
            
        except Exception as e:
            logger.error(f"获取存储统计失败: {e}")
            return {}
    
    def _start_cleanup_task(self):
        """启动清理任务"""
        if self._cleanup_task:
            self._cleanup_task.cancel()
        
        self._cleanup_task = asyncio.create_task(self._cleanup_worker())
        logger.info("文件清理任务已启动")
    
    async def _cleanup_worker(self):
        """清理工作协程"""
        while True:
            try:
                await asyncio.sleep(self.config.cleanup_interval_hours * 3600)
                await self.cleanup_old_files()
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"文件清理任务异常: {e}")
    
    async def cleanup_old_files(self):
        """清理过期文件"""
        logger.info("开始清理过期文件...")
        
        try:
            cutoff_time = datetime.now(timezone.utc) - timedelta(days=self.config.max_file_age_days)
            files_to_delete = []
            
            for file_id, file_info in self.file_index.items():
                if (file_info.status == StorageStatus.ACTIVE and 
                    file_info.created_at < cutoff_time and
                    file_info.file_type != FileType.REPORT):  # 保留报告文件
                    
                    files_to_delete.append(file_id)
            
            # 批量删除
            for file_id in files_to_delete:
                await self.delete_file(file_id, permanent=False)
            
            logger.info(f"清理完成，删除了 {len(files_to_delete)} 个过期文件")
            
        except Exception as e:
            logger.error(f"清理过期文件失败: {e}")
    
    async def create_task_archive(self, task_id: str) -> Optional[str]:
        """
        为任务创建归档
        
        Args:
            task_id: 任务ID
            
        Returns:
            Optional[str]: 归档文件路径，如果失败返回None
        """
        try:
            task_files = [f for f in self.file_index.values() if f.task_id == task_id]
            
            if not task_files:
                logger.warning(f"任务 {task_id} 没有关联文件")
                return None
            
            # 创建归档文件
            archive_name = f"task_{task_id}_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.zip"
            archive_path = self.archive_dir / archive_name
            
            with zipfile.ZipFile(archive_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                for file_info in task_files:
                    file_path = Path(file_info.file_path)
                    if file_path.exists():
                        zipf.write(file_path, file_info.file_name)
            
            logger.info(f"任务归档创建成功: {archive_path}")
            return str(archive_path)
            
        except Exception as e:
            logger.error(f"创建任务归档失败 {task_id}: {e}")
            return None
    
    def stop(self):
        """停止存储管理器"""
        if self._cleanup_task:
            self._cleanup_task.cancel()
        
        self.executor.shutdown(wait=True)
        self._save_file_index()
        logger.info("文件存储管理器已停止")

# 全局文件存储管理器实例
file_storage_manager = FileStorageManager()

def get_file_storage_manager() -> FileStorageManager:
    """获取文件存储管理器实例"""
    return file_storage_manager