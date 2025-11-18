"""
SQLite数据库连接配置 - 增强版本，支持连接池、重试机制和健康检查
"""
import sqlite3
import threading
import time
import queue
from pathlib import Path
from typing import Optional, Dict, Any
import logging
from contextlib import contextmanager
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)

class ConnectionStatus(Enum):
    """数据库连接状态枚举"""
    HEALTHY = "健康"
    UNHEALTHY = "不健康"
    RECONNECTING = "重连中"
    CLOSED = "已关闭"

@dataclass
class ConnectionConfig:
    """数据库连接配置"""
    check_same_thread: bool = False
    timeout: float = 30.0
    isolation_level: Optional[str] = None
    max_connections: int = 10
    min_connections: int = 2
    connection_timeout: float = 30.0
    retry_attempts: int = 3
    retry_delay: float = 1.0
    health_check_interval: float = 60.0
    max_idle_time: float = 300.0  # 5分钟
    wal_mode: bool = True
    foreign_keys: bool = True

class PooledConnection:
    """连接池中的单个连接"""
    def __init__(self, connection: sqlite3.Connection, created_at: float):
        self.connection = connection
        self.created_at = created_at
        self.last_used = created_at
        self.is_active = True
        self.use_count = 0
        self._lock = threading.Lock()
    
    def is_expired(self, max_idle_time: float) -> bool:
        """检查连接是否过期"""
        return (time.time() - self.last_used) > max_idle_time
    
    def mark_used(self):
        """标记连接被使用"""
        with self._lock:
            self.last_used = time.time()
            self.use_count += 1
    
    def close(self):
        """关闭连接"""
        try:
            if self.connection:
                self.connection.close()
                self.is_active = False
        except Exception as e:
            logger.warning(f"关闭数据库连接时发生错误: {e}")
        finally:
            self.connection = None

class DatabaseConnection:
    """增强版数据库连接管理类 - 支持连接池、重试机制和健康检查"""
    
    def __init__(self, database_path: Optional[str] = None, config: Optional[ConnectionConfig] = None):
        """
        初始化数据库连接管理器
        
        Args:
            database_path: 数据库文件路径，默认为项目根目录下的loginx.db
            config: 数据库连接配置
        """
        if database_path is None:
            # 默认数据库路径
            self.database_path = Path(__file__).parent.parent.parent.parent / "data" / "loginx.db"
        else:
            self.database_path = Path(database_path)
        
        # 确保数据目录存在
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        
        # 连接配置
        self.config = config or ConnectionConfig()
        
        # 连接池管理
        self._connection_pool = queue.Queue(maxsize=self.config.max_connections)
        self._active_connections = set()
        self._pool_lock = threading.RLock()
        
        # 状态管理
        self._status = ConnectionStatus.CLOSED
        self._status_lock = threading.RLock()
        self._last_health_check = 0.0
        
        # 后台维护线程
        self._maintenance_thread = None
        self._stop_maintenance = threading.Event()
        
        logger.info(f"数据库连接管理器已初始化，数据库路径: {self.database_path}")
    
    def _create_connection(self) -> sqlite3.Connection:
        """创建新的数据库连接"""
        connection = None
        for attempt in range(self.config.retry_attempts):
            try:
                connection = sqlite3.connect(
                    str(self.database_path),
                    check_same_thread=self.config.check_same_thread,
                    timeout=self.config.connection_timeout,
                    isolation_level=self.config.isolation_level
                )
                
                # 配置连接
                if self.config.foreign_keys:
                    connection.execute("PRAGMA foreign_keys = ON")
                
                if self.config.wal_mode:
                    connection.execute("PRAGMA journal_mode = WAL")
                
                # 设置其他优化参数
                connection.execute("PRAGMA synchronous = NORMAL")
                connection.execute("PRAGMA cache_size = 10000")
                connection.execute("PRAGMA temp_store = MEMORY")
                
                logger.debug(f"数据库连接创建成功，尝试次数: {attempt + 1}")
                return connection
                
            except sqlite3.Error as e:
                logger.warning(f"创建数据库连接失败 (尝试 {attempt + 1}/{self.config.retry_attempts}): {e}")
                if connection:
                    try:
                        connection.close()
                    except:
                        pass
                
                if attempt < self.config.retry_attempts - 1:
                    time.sleep(self.config.retry_delay)
                else:
                    raise ConnectionError(f"无法创建数据库连接，已达到最大重试次数: {e}")
    
    def _get_pooled_connection(self, timeout: Optional[float] = None) -> PooledConnection:
        """从连接池获取连接"""
        timeout = timeout or self.config.connection_timeout
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            try:
                # 尝试从池中获取连接
                pooled_conn = self._connection_pool.get_nowait()
                
                # 检查连接是否仍然有效
                if pooled_conn.is_active and not pooled_conn.is_expired(self.config.max_idle_time):
                    pooled_conn.mark_used()
                    with self._pool_lock:
                        self._active_connections.add(pooled_conn)
                    return pooled_conn
                else:
                    # 连接已过期或无效，关闭并创建新的
                    pooled_conn.close()
                    
            except queue.Empty:
                # 连接池为空，尝试创建新连接
                if self._connection_pool.qsize() < self.config.max_connections:
                    try:
                        raw_conn = self._create_connection()
                        pooled_conn = PooledConnection(raw_conn, time.time())
                        pooled_conn.mark_used()
                        with self._pool_lock:
                            self._active_connections.add(pooled_conn)
                        return pooled_conn
                    except Exception as e:
                        logger.error(f"创建新数据库连接失败: {e}")
                        raise
            
            # 等待一段时间后重试
            time.sleep(0.1)
        
        raise TimeoutError(f"获取数据库连接超时: {timeout}秒")
    
    def _return_connection(self, pooled_conn: PooledConnection):
        """将连接返回连接池"""
        if not pooled_conn or not pooled_conn.is_active:
            with self._pool_lock:
                self._active_connections.discard(pooled_conn)
            return
        
        try:
            # 检查连接池是否已满
            if self._connection_pool.qsize() < self.config.max_connections:
                self._connection_pool.put(pooled_conn, timeout=1.0)
            else:
                # 连接池已满，关闭多余连接
                pooled_conn.close()
        except queue.Full:
            # 连接池已满，关闭连接
            pooled_conn.close()
        finally:
            with self._pool_lock:
                self._active_connections.discard(pooled_conn)
    
    @contextmanager
    def get_connection(self):
        """
        获取数据库连接的上下文管理器（使用连接池）
        
        Yields:
            sqlite3.Connection: 数据库连接对象
        """
        if self._status == ConnectionStatus.CLOSED:
            self.initialize()
        
        pooled_conn = None
        try:
            pooled_conn = self._get_pooled_connection()
            yield pooled_conn.connection
        except Exception as e:
            logger.error(f"数据库连接操作错误: {e}")
            if pooled_conn and pooled_conn.connection:
                try:
                    pooled_conn.connection.rollback()
                except:
                    pass
            raise
        finally:
            if pooled_conn:
                self._return_connection(pooled_conn)
    
    def get_status(self) -> Dict[str, Any]:
        """获取连接状态信息"""
        with self._pool_lock:
            active_count = len(self._active_connections)
            pool_size = self._connection_pool.qsize()
        
        with self._status_lock:
            status = self._status.value
            last_health_check = self._last_health_check
        
        return {
            "status": status,
            "database_path": str(self.database_path),
            "active_connections": active_count,
            "pool_size": pool_size,
            "total_connections": active_count + pool_size,
            "max_connections": self.config.max_connections,
            "min_connections": self.config.min_connections,
            "last_health_check": last_health_check
        }
    
    def health_check(self) -> bool:
        """
        执行数据库健康检查
        
        Returns:
            bool: 数据库是否健康
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT 1")
                result = cursor.fetchone()
                
                if result and result[0] == 1:
                    with self._status_lock:
                        self._status = ConnectionStatus.HEALTHY
                        self._last_health_check = time.time()
                    logger.debug("数据库健康检查通过")
                    return True
                else:
                    with self._status_lock:
                        self._status = ConnectionStatus.UNHEALTHY
                    logger.warning("数据库健康检查失败")
                    return False
                    
        except Exception as e:
            logger.error(f"数据库健康检查异常: {e}")
            with self._status_lock:
                self._status = ConnectionStatus.UNHEALTHY
            return False
    
    def _maintenance_worker(self):
        """后台维护工作线程"""
        logger.info("数据库连接池维护线程已启动")
        
        while not self._stop_maintenance.wait(self.config.health_check_interval):
            try:
                # 执行健康检查
                self.health_check()
                
                # 清理过期连接
                self._cleanup_expired_connections()
                
                # 确保最小连接数
                self._ensure_min_connections()
                
            except Exception as e:
                logger.error(f"连接池维护工作异常: {e}")
        
        logger.info("数据库连接池维护线程已停止")
    
    def _cleanup_expired_connections(self):
        """清理过期的连接"""
        current_time = time.time()
        expired_connections = []
        
        # 检查连接池中的过期连接
        temp_connections = []
        while not self._connection_pool.empty():
            try:
                pooled_conn = self._connection_pool.get_nowait()
                if pooled_conn.is_expired(self.config.max_idle_time):
                    expired_connections.append(pooled_conn)
                else:
                    temp_connections.append(pooled_conn)
            except queue.Empty:
                break
        
        # 将有效连接放回池中
        for pooled_conn in temp_connections:
            try:
                self._connection_pool.put_nowait(pooled_conn)
            except queue.Full:
                expired_connections.append(pooled_conn)
        
        # 关闭过期连接
        for pooled_conn in expired_connections:
            pooled_conn.close()
        
        if expired_connections:
            logger.info(f"已清理 {len(expired_connections)} 个过期数据库连接")
    
    def _ensure_min_connections(self):
        """确保连接池中有最小数量的连接"""
        current_total = self._connection_pool.qsize() + len(self._active_connections)
        
        if current_total < self.config.min_connections:
            needed = self.config.min_connections - current_total
            created = 0
            
            for _ in range(needed):
                try:
                    raw_conn = self._create_connection()
                    pooled_conn = PooledConnection(raw_conn, time.time())
                    self._connection_pool.put_nowait(pooled_conn)
                    created += 1
                except Exception as e:
                    logger.warning(f"创建最小连接数连接失败: {e}")
                    break
            
            if created > 0:
                logger.debug(f"已创建 {created} 个新连接以满足最小连接数要求")
    
    @contextmanager
    def get_cursor(self):
        """
        获取数据库游标的上下文管理器
        
        Yields:
            sqlite3.Cursor: 数据库游标对象
        """
        with self.get_connection() as connection:
            cursor = connection.cursor()
            try:
                yield cursor
            except sqlite3.Error as e:
                logger.error(f"数据库游标操作错误: {e}")
                connection.rollback()
                raise
    
    def execute_query(self, query: str, params: tuple = ()) -> list:
        """
        执行查询语句（带重试机制）
        
        Args:
            query: SQL查询语句
            params: 查询参数
            
        Returns:
            list: 查询结果列表
        """
        for attempt in range(self.config.retry_attempts):
            try:
                with self.get_cursor() as cursor:
                    cursor.execute(query, params)
                    return cursor.fetchall()
            except Exception as e:
                logger.warning(f"查询执行失败 (尝试 {attempt + 1}/{self.config.retry_attempts}): {e}")
                if attempt < self.config.retry_attempts - 1:
                    time.sleep(self.config.retry_delay)
                else:
                    raise
    
    def execute_update(self, query: str, params: tuple = ()) -> int:
        """
        执行更新语句（带重试机制）
        
        Args:
            query: SQL更新语句
            params: 更新参数
            
        Returns:
            int: 受影响的行数
        """
        for attempt in range(self.config.retry_attempts):
            try:
                with self.get_cursor() as cursor:
                    cursor.execute(query, params)
                    return cursor.rowcount
            except Exception as e:
                logger.warning(f"更新执行失败 (尝试 {attempt + 1}/{self.config.retry_attempts}): {e}")
                if attempt < self.config.retry_attempts - 1:
                    time.sleep(self.config.retry_delay)
                else:
                    raise
    
    def execute_many(self, query: str, params_list: list) -> int:
        """
        批量执行语句（带重试机制）
        
        Args:
            query: SQL语句
            params_list: 参数列表
            
        Returns:
            int: 受影响的行数
        """
        for attempt in range(self.config.retry_attempts):
            try:
                with self.get_cursor() as cursor:
                    cursor.executemany(query, params_list)
                    return cursor.rowcount
            except Exception as e:
                logger.warning(f"批量执行失败 (尝试 {attempt + 1}/{self.config.retry_attempts}): {e}")
                if attempt < self.config.retry_attempts - 1:
                    time.sleep(self.config.retry_delay)
                else:
                    raise
    
    def initialize(self):
        """初始化数据库连接池"""
        with self._status_lock:
            if self._status != ConnectionStatus.CLOSED:
                return
            
            self._status = ConnectionStatus.RECONNECTING
        
        try:
            logger.info("正在初始化数据库连接池...")
            
            # 创建最小连接数
            for i in range(self.config.min_connections):
                try:
                    raw_conn = self._create_connection()
                    pooled_conn = PooledConnection(raw_conn, time.time())
                    self._connection_pool.put_nowait(pooled_conn)
                except Exception as e:
                    logger.error(f"创建初始连接 {i+1} 失败: {e}")
                    raise
            
            # 启动维护线程
            if not self._maintenance_thread or not self._maintenance_thread.is_alive():
                self._stop_maintenance.clear()
                self._maintenance_thread = threading.Thread(
                    target=self._maintenance_worker,
                    name="DB-Maintenance",
                    daemon=True
                )
                self._maintenance_thread.start()
            
            with self._status_lock:
                self._status = ConnectionStatus.HEALTHY
            
            logger.info(f"数据库连接池初始化完成，初始连接数: {self.config.min_connections}")
            
        except Exception as e:
            with self._status_lock:
                self._status = ConnectionStatus.UNHEALTHY
            logger.error(f"数据库连接池初始化失败: {e}")
            raise
    
    def initialize_database(self):
        """初始化数据库结构"""
        logger.info("正在初始化数据库结构...")
        try:
            self.initialize()
            
            # 这里会调用迁移脚本
            from .migrations import run_migrations
            run_migrations(self.database_path)
            logger.info("数据库初始化完成")
        except Exception as e:
            logger.error(f"数据库初始化失败: {e}")
            raise
    
    def close(self):
        """关闭所有数据库连接"""
        logger.info("正在关闭数据库连接池...")
        
        # 停止维护线程
        if self._maintenance_thread and self._maintenance_thread.is_alive():
            self._stop_maintenance.set()
            self._maintenance_thread.join(timeout=5.0)
            if self._maintenance_thread.is_alive():
                logger.warning("维护线程未能在超时时间内正常停止")
        
        # 关闭所有活动连接
        with self._pool_lock:
            active_connections = list(self._active_connections)
            for pooled_conn in active_connections:
                pooled_conn.close()
            self._active_connections.clear()
        
        # 关闭连接池中的连接
        while not self._connection_pool.empty():
            try:
                pooled_conn = self._connection_pool.get_nowait()
                pooled_conn.close()
            except queue.Empty:
                break
        
        with self._status_lock:
            self._status = ConnectionStatus.CLOSED
        
        logger.info("数据库连接池已关闭")

# 全局数据库连接实例
db_connection = DatabaseConnection()

def get_db_connection() -> DatabaseConnection:
    """获取数据库连接实例"""
    return db_connection

def get_db_status() -> Dict[str, Any]:
    """获取数据库连接状态信息"""
    return db_connection.get_status()

def check_db_health() -> bool:
    """检查数据库健康状态"""
    return db_connection.health_check()

# 应用关闭时的清理函数
def cleanup_db_connections():
    """清理数据库连接资源"""
    if db_connection:
        db_connection.close()

# 注册清理函数，在应用关闭时调用
import atexit
atexit.register(cleanup_db_connections)