# backend/config.py
import os

class Config:
    """应用配置类"""
    
    # 基础配置
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    
    # 数据库配置
    DATABASE_DIR = os. path.join(BASE_DIR, 'data')
    DATABASE_PATH = os.path.join(DATABASE_DIR, 'campus_trade. db')
    
    # Flask配置
    DEBUG = True
    HOST = '0.0.0.0'
    PORT = 5001
    
    # API配置
    API_PREFIX = '/api'
    
    # 跨域配置
    CORS_ORIGINS = '*'
    
    # 分页配置
    DEFAULT_PAGE_SIZE = 20
    MAX_PAGE_SIZE = 100
    
    # ✅ 新增：JWT 配置
    JWT_SECRET_KEY = 'your-secret-key-change-this-in-production'  # 生产环境必须改！
    JWT_ALGORITHM = 'HS256'
    JWT_EXPIRATION_HOURS = 24  # Token 有效期（小时）
    
    # ✅ 新增：密码配置
    BCRYPT_LOG_ROUNDS = 12  # bcrypt 加密强度
    
    @staticmethod
    def init_app():
        """初始化应用配置"""
        # 确保必要的目录存在
        directories = [
            Config.DATABASE_DIR,
        ]
        
        for directory in directories:
            os.makedirs(directory, exist_ok=True)
            print(f"✅ 目录已准备:  {directory}")