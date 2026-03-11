# backend/database/db_manager.py
import sqlite3
import os
from datetime import datetime
from . models import TABLE_SCHEMAS, INDEXES
from .init_data import get_init_data
from config import Config

class DatabaseManager: 
    """数据库管理类 - 单例模式"""
    
    _instance = None
    _initialized = False
    
    def __new__(cls):
        """单例模式：确保只创建一个实例"""
        if cls._instance is None:
            cls._instance = super(DatabaseManager, cls).__new__(cls)
        return cls._instance
    
    def __init__(self):
        """初始化方法：只执行一次"""
        if DatabaseManager._initialized:
            return
        
        self.db_path = Config.DATABASE_PATH
        os.makedirs(os.path. dirname(self.db_path), exist_ok=True)
        
        # 只在主进程或 reloader 进程中初始化
        if os.environ.get('WERKZEUG_RUN_MAIN') != 'false':
            self. init_database()
        
        DatabaseManager._initialized = True
    
    def get_connection(self):
        """获取数据库连接"""
        conn = sqlite3.connect(self. db_path)
        conn.row_factory = sqlite3.Row
        return conn
    
    def init_database(self):
        """初始化数据库"""
        # 静默模式：只在第一次打印详细信息
        is_reloader = os.environ.get('WERKZEUG_RUN_MAIN') == 'true'
        
        if not is_reloader:
            print(f"📁 数据库路径: {self.db_path}")
        
        db_exists = os.path.exists(self.db_path)
        
        if not is_reloader: 
            if db_exists:
                print("📊 数据库文件已存在")
            else:
                print("🆕 创建新数据库文件")
        
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            # 创建所有表
            self._create_tables(cursor, silent=is_reloader)
            
            # 创建索引
            self._create_indexes(cursor, silent=is_reloader)
            
            # 检查是否需要插入初始数据
            cursor.execute("SELECT COUNT(*) FROM Users")
            if cursor.fetchone()[0] == 0:
                if not is_reloader:
                    print("📊 插入初始数据...")
                self._insert_initial_data(cursor, silent=is_reloader)
            else:
                if not is_reloader:
                    print("📊 数据库已有数据，跳过初始化")
            
            conn.commit()
            
            if not is_reloader: 
                print("✅ 数据库初始化完成\n")
            
        except Exception as e: 
            conn.rollback()
            print(f"❌ 数据库初始化失败:  {e}")
            raise
        finally:
            conn.close()
    
    def _create_tables(self, cursor, silent=False):
        """创建所有表"""
        if not silent:
            print("🔨 创建数据表...")
        
        for table_name, schema in TABLE_SCHEMAS.items():
            cursor.execute(schema)
            if not silent:
                print(f"  ✓ {table_name}")
    
    def _create_indexes(self, cursor, silent=False):
        """创建索引"""
        if not silent:
            print("🔍 创建索引...")
        
        for index_sql in INDEXES:
            cursor. execute(index_sql)
        
        if not silent:
            print(f"  ✓ 创建了 {len(INDEXES)} 个索引")
    
    def _insert_initial_data(self, cursor, silent=False):
        """插入初始数据"""
        data = get_init_data()
        
        # 插入用户
        cursor. executemany(
            "INSERT INTO Users (username, email, password, role, credit_score, avatar_url, phone) VALUES (?, ?, ?, ?, ?, ?, ?)",
            data['users']
        )
        if not silent:
            print(f"  ✓ 插入 {len(data['users'])} 个用户")
        
        # 插入分类
        cursor.executemany(
            "INSERT INTO ProductCategories (name, description, icon, parent_id, sort_order) VALUES (?, ?, ?, ?, ?)",
            data['categories']
        )
        if not silent:
            print(f"  ✓ 插入 {len(data['categories'])} 个分类")
        
        # 插入商品
        cursor.executemany(
            "INSERT INTO Products (title, description, price, original_price, category_id, seller_id, status, view_count, like_count, is_recommended) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            data['products']
        )
        if not silent:
            print(f"  ✓ 插入 {len(data['products'])} 个商品")
        
        # 插入配置
        cursor.executemany(
            "INSERT INTO Configurations (config_key, config_value, description) VALUES (?, ?, ?)",
            data['configs']
        )
        if not silent:
            print(f"  ✓ 插入 {len(data['configs'])} 个配置")
        
        # 插入系统日志
        cursor.execute(
            "INSERT INTO SystemLogs (user_id, action, description) VALUES (?, ?, ?)",
            (1, 'SYSTEM_INIT', '系统初始化完成')
        )
        if not silent:
            print(f"  ✓ 创建系统日志")
    
    def get_table_info(self):
        """获取数据库表信息"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
        )
        tables = cursor.fetchall()
        
        table_info = []
        total_records = 0
        
        for table in tables:
            table_name = table[0]
            cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
            count = cursor.fetchone()[0]
            total_records += count
            
            cursor.execute(f"PRAGMA table_info({table_name})")
            columns = cursor. fetchall()
            
            table_info.append({
                'name': table_name,
                'count': count,
                'columns':  [col[1] for col in columns]
            })
        
        conn.close()
        
        return {
            'total_tables': len(table_info),
            'total_records': total_records,
            'tables': table_info
        }
    
    def execute_query(self, query, params=None):
        """执行查询"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            if params: 
                cursor.execute(query, params)
            else:
                cursor.execute(query)
            
            results = [dict(row) for row in cursor.fetchall()]
            return results
        finally:
            conn.close()
    
    def execute_update(self, query, params=None):
        """执行更新操作"""
        conn = self. get_connection()
        cursor = conn.cursor()
        
        try:
            if params: 
                cursor.execute(query, params)
            else:
                cursor.execute(query)
            
            conn.commit()
            return cursor.rowcount
        except Exception as e:
            conn. rollback()
            raise e
        finally:
            conn. close()


# 创建全局单例实例
db_instance = DatabaseManager()