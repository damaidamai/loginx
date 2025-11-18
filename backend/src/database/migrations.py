"""
数据库迁移管理脚本
"""
import sqlite3
from pathlib import Path
from typing import List, Dict, Any
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

class Migration:
    """数据库迁移类"""
    
    def __init__(self, version: int, description: str, up_sql: str, down_sql: str = ""):
        """
        初始化迁移
        
        Args:
            version: 迁移版本号
            description: 迁移描述
            up_sql: 升级SQL语句
            down_sql: 回滚SQL语句（可选）
        """
        self.version = version
        self.description = description
        self.up_sql = up_sql
        self.down_sql = down_sql
        self.created_at = datetime.now().isoformat()

class MigrationManager:
    """迁移管理器"""
    
    def __init__(self, database_path: Path):
        """
        初始化迁移管理器
        
        Args:
            database_path: 数据库文件路径
        """
        self.database_path = database_path
        self.migrations: List[Migration] = []
        self._init_migration_table()
    
    def _init_migration_table(self):
        """初始化迁移记录表"""
        with sqlite3.connect(str(self.database_path)) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS schema_migrations (
                    version INTEGER PRIMARY KEY,
                    description TEXT NOT NULL,
                    executed_at TEXT NOT NULL,
                    down_sql TEXT
                )
            """)
            conn.commit()
    
    def add_migration(self, migration: Migration):
        """
        添加迁移
        
        Args:
            migration: 迁移对象
        """
        self.migrations.append(migration)
        # 按版本号排序
        self.migrations.sort(key=lambda m: m.version)
    
    def get_executed_migrations(self) -> List[int]:
        """
        获取已执行的迁移版本号列表
        
        Returns:
            List[int]: 已执行的迁移版本号列表
        """
        with sqlite3.connect(str(self.database_path)) as conn:
            cursor = conn.execute("SELECT version FROM schema_migrations ORDER BY version")
            return [row[0] for row in cursor.fetchall()]
    
    def run_migration(self, migration: Migration):
        """
        执行单个迁移
        
        Args:
            migration: 要执行的迁移
        """
        logger.info(f"正在执行迁移 v{migration.version}: {migration.description}")
        
        with sqlite3.connect(str(self.database_path)) as conn:
            try:
                # 执行迁移SQL
                if migration.up_sql.strip():
                    conn.executescript(migration.up_sql)
                
                # 记录迁移执行历史
                conn.execute("""
                    INSERT INTO schema_migrations (version, description, executed_at, down_sql)
                    VALUES (?, ?, ?, ?)
                """, (migration.version, migration.description, migration.created_at, migration.down_sql))
                
                conn.commit()
                logger.info(f"迁移 v{migration.version} 执行成功")
                
            except sqlite3.Error as e:
                conn.rollback()
                logger.error(f"迁移 v{migration.version} 执行失败: {e}")
                raise
    
    def rollback_migration(self, version: int):
        """
        回滚指定版本的迁移
        
        Args:
            version: 要回滚的版本号
        """
        logger.info(f"正在回滚迁移 v{version}")
        
        with sqlite3.connect(str(self.database_path)) as conn:
            try:
                # 获取回滚SQL
                cursor = conn.execute("SELECT down_sql FROM schema_migrations WHERE version = ?", (version,))
                result = cursor.fetchone()
                
                if not result:
                    raise ValueError(f"找不到版本 {version} 的迁移记录")
                
                down_sql = result[0]
                if not down_sql.strip():
                    logger.warning(f"迁移 v{version} 没有回滚脚本")
                    return
                
                # 执行回滚SQL
                conn.executescript(down_sql)
                
                # 删除迁移记录
                conn.execute("DELETE FROM schema_migrations WHERE version = ?", (version,))
                
                conn.commit()
                logger.info(f"迁移 v{version} 回滚成功")
                
            except sqlite3.Error as e:
                conn.rollback()
                logger.error(f"迁移 v{version} 回滚失败: {e}")
                raise
    
    def run_migrations(self):
        """执行所有未执行的迁移"""
        executed_versions = self.get_executed_migrations()
        
        for migration in self.migrations:
            if migration.version not in executed_versions:
                self.run_migration(migration)
            else:
                logger.debug(f"迁移 v{migration.version} 已执行，跳过")

def define_migrations() -> List[Migration]:
    """定义所有迁移"""
    migrations = []
    
    # v001: 创建基础表结构
    migrations.append(Migration(
        version=1,
        description="创建基础表结构",
        up_sql="""
            -- 网站配置表
            CREATE TABLE IF NOT EXISTS websites (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                url TEXT NOT NULL,
                login_selector TEXT NOT NULL,
                password_selector TEXT NOT NULL,
                submit_selector TEXT NOT NULL,
                success_indicator TEXT,
                failure_indicator TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            
            -- 弱密码字典表
            CREATE TABLE IF NOT EXISTS password_dictionaries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                description TEXT,
                source TEXT,
                password_count INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            
            -- 弱密码表
            CREATE TABLE IF NOT EXISTS weak_passwords (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                dictionary_id INTEGER,
                password TEXT NOT NULL,
                strength_score REAL,
                common_rank INTEGER,
                FOREIGN KEY (dictionary_id) REFERENCES password_dictionaries (id)
            );
            
            -- 测试任务表
            CREATE TABLE IF NOT EXISTS test_tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                website_id INTEGER NOT NULL,
                dictionary_id INTEGER,
                username TEXT,
                status TEXT DEFAULT 'pending',
                progress INTEGER DEFAULT 0,
                total_passwords INTEGER DEFAULT 0,
                successful_passwords INTEGER DEFAULT 0,
                started_at TIMESTAMP,
                completed_at TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (website_id) REFERENCES websites (id),
                FOREIGN KEY (dictionary_id) REFERENCES password_dictionaries (id)
            );
            
            -- 测试结果表
            CREATE TABLE IF NOT EXISTS test_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_id INTEGER NOT NULL,
                password TEXT NOT NULL,
                result TEXT NOT NULL,
                screenshot_path TEXT,
                response_time REAL,
                error_message TEXT,
                tested_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (task_id) REFERENCES test_tasks (id)
            );
            
            -- 创建索引
            CREATE INDEX IF NOT EXISTS idx_test_tasks_status ON test_tasks(status);
            CREATE INDEX IF NOT EXISTS idx_test_results_task_id ON test_results(task_id);
            CREATE INDEX IF NOT EXISTS idx_weak_passwords_dictionary ON weak_passwords(dictionary_id);
        """,
        down_sql="""
            DROP TABLE IF EXISTS test_results;
            DROP TABLE IF EXISTS test_tasks;
            DROP TABLE IF EXISTS weak_passwords;
            DROP TABLE IF EXISTS password_dictionaries;
            DROP TABLE IF EXISTS websites;
        """
    ))
    
    # v002: 添加任务配置表
    migrations.append(Migration(
        version=2,
        description="添加任务配置表",
        up_sql="""
            CREATE TABLE IF NOT EXISTS task_configs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_id INTEGER NOT NULL UNIQUE,
                browser_config TEXT,
                timeout_config INTEGER DEFAULT 30,
                retry_count INTEGER DEFAULT 3,
                delay_between_requests REAL DEFAULT 1.0,
                max_concurrent_requests INTEGER DEFAULT 1,
                screenshot_on_success BOOLEAN DEFAULT 0,
                screenshot_on_failure BOOLEAN DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (task_id) REFERENCES test_tasks (id) ON DELETE CASCADE
            );
            
            CREATE INDEX IF NOT EXISTS idx_task_configs_task_id ON task_configs(task_id);
        """,
        down_sql="""
            DROP TABLE IF EXISTS task_configs;
        """
    ))
    
    return migrations

def run_migrations(database_path: Path):
    """
    运行所有迁移
    
    Args:
        database_path: 数据库文件路径
    """
    manager = MigrationManager(database_path)
    
    # 添加所有定义的迁移
    for migration in define_migrations():
        manager.add_migration(migration)
    
    # 执行迁移
    manager.run_migrations()
    
    logger.info("所有迁移执行完成")