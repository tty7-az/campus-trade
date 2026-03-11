# backend/utils/auth_helpers. py
import bcrypt
import jwt
from datetime import datetime, timedelta
from functools import wraps
from flask import request, jsonify
from config import Config

class AuthHelper: 
    """认证辅助类"""
    
    @staticmethod
    def hash_password(password:  str) -> str:
        """
        密码加密
        : param password: 明文密码
        :return:  加密后的密码
        """
        salt = bcrypt.gensalt(rounds=Config.BCRYPT_LOG_ROUNDS)
        hashed = bcrypt.hashpw(password.encode('utf-8'), salt)
        return hashed.decode('utf-8')
    
    @staticmethod
    def verify_password(password: str, hashed:  str) -> bool:
        """
        验证密码
        :param password: 明文密码
        :param hashed: 加密后的密码
        :return: 是否匹配
        """
        return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))
    
    @staticmethod
    def generate_token(user_id: int, username: str, role: str) -> str:
        """
        生成 JWT Token
        :param user_id: 用户ID
        :param username:  用户名
        :param role: 角色
        :return: JWT Token
        """
        payload = {
            'user_id': user_id,
            'username':  username,
            'role': role,
            'exp': datetime. utcnow() + timedelta(hours=Config.JWT_EXPIRATION_HOURS),
            'iat': datetime. utcnow()
        }
        
        token = jwt.encode(
            payload,
            Config.JWT_SECRET_KEY,
            algorithm=Config.JWT_ALGORITHM
        )
        
        return token
    
    @staticmethod
    def decode_token(token: str) -> dict:
        """
        解码 JWT Token
        :param token: JWT Token
        :return:  用户信息字典
        : raises: jwt.ExpiredSignatureError, jwt.InvalidTokenError
        """
        try:
            payload = jwt.decode(
                token,
                Config.JWT_SECRET_KEY,
                algorithms=[Config.JWT_ALGORITHM]
            )
            return payload
        except jwt.ExpiredSignatureError:
            raise ValueError('Token已过期')
        except jwt.InvalidTokenError:
            raise ValueError('无效的Token')


def token_required(f):
    """
    Token 验证装饰器
    用于保护需要登录才能访问的接口
    """
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None
        
        # 从 Header 中获取 Token
        if 'Authorization' in request. headers:
            auth_header = request.headers['Authorization']
            try:
                # 格式:  "Bearer <token>"
                token = auth_header.split(' ')[1]
            except IndexError: 
                return jsonify({
                    'success': False,
                    'message': 'Token格式错误'
                }), 401
        
        if not token:
            return jsonify({
                'success': False,
                'message': '缺少认证Token'
            }), 401
        
        try:
            # 解码 Token
            current_user = AuthHelper.decode_token(token)
            # 将用户信息附加到 request 对象
            request. current_user = current_user
        except ValueError as e:
            return jsonify({
                'success': False,
                'message': str(e)
            }), 401
        
        return f(*args, **kwargs)
    
    return decorated


def admin_required(f):
    """
    管理员权限装饰器
    用于保护只有管理员才能访问的接口
    """
    @wraps(f)
    @token_required
    def decorated(*args, **kwargs):
        if request.current_user.get('role') != 'admin':
            return jsonify({
                'success': False,
                'message': '需要管理员权限'
            }), 403
        
        return f(*args, **kwargs)
    
    return decorated