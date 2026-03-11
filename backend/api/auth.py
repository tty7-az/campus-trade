# backend/api/auth.py
from flask import Blueprint, jsonify, request
from database. db_manager import db_instance
from utils.auth_helpers import AuthHelper, token_required
import re

auth_bp = Blueprint('auth', __name__)

def validate_email(email:  str) -> bool:
    """验证邮箱格式"""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None

def validate_password(password: str) -> tuple:
    """
    验证密码强度
    :return: (是否有效, 错误信息)
    """
    if len(password) < 6:
        return False, '密码长度至少6位'
    if len(password) > 20:
        return False, '密码长度不能超过20位'
    return True, ''

@auth_bp.route('/register', methods=['POST'])
def register():
    """
    用户注册
    
    请求体: 
    {
        "username":  "string",
        "email": "string",
        "password": "string"
    }
    """
    try:
        data = request.get_json()
        
        if not data: 
            return jsonify({'success': False, 'message':  '缺少请求数据'}), 400
        
        # 获取参数
        username = data.get('username', '').strip()
        email = data.get('email', '').strip()
        password = data.get('password', '')
        
        # 验证必填字段
        if not username or not email or not password:
            return jsonify({'success': False, 'message': '用户名、邮箱和密码不能为空'}), 400
        
        # 验证用户名长度
        if len(username) < 3 or len(username) > 20:
            return jsonify({'success': False, 'message': '用户名长度必须在3-20位之间'}), 400
        
        # 验证邮箱格式
        if not validate_email(email):
            return jsonify({'success': False, 'message': '邮箱格式不正确'}), 400
        
        # 验证密码强度
        is_valid, error_msg = validate_password(password)
        if not is_valid: 
            return jsonify({'success': False, 'message': error_msg}), 400
        
        # 检查用户名是否已存在
        existing_user = db_instance.execute_query(
            'SELECT user_id FROM Users WHERE username = ?',
            (username,)
        )
        if existing_user:
            return jsonify({'success': False, 'message': '用户名已被注册'}), 400
        
        # 检查邮箱是否已存在
        existing_email = db_instance.execute_query(
            'SELECT user_id FROM Users WHERE email = ?',
            (email,)
        )
        if existing_email:
            return jsonify({'success': False, 'message': '邮箱已被注册'}), 400
        
        # 密码加密
        hashed_password = AuthHelper.hash_password(password)
        
        # 插入数据库
        db_instance.execute_update(
            '''INSERT INTO Users (username, email, password, role, credit_score) 
               VALUES (?, ?, ?, ?, ?)''',
            (username, email, hashed_password, 'student', 100)
        )
        
        # 获取新用户ID
        new_user = db_instance.execute_query(
            'SELECT user_id, username, email, role, credit_score FROM Users WHERE username = ?',
            (username,)
        )
        
        if not new_user:
            return jsonify({'success': False, 'message': '注册失败'}), 500
        
        user = new_user[0]
        
        # 生成 Token
        token = AuthHelper.generate_token(
            user['user_id'],
            user['username'],
            user['role']
        )
        
        # 记录日志
        db_instance.execute_update(
            'INSERT INTO SystemLogs (user_id, action, description) VALUES (?, ?, ?)',
            (user['user_id'], 'REGISTER', f'用户 {username} 注册成功')
        )
        
        return jsonify({
            'success': True,
            'message': '注册成功',
            'data': {
                'token': token,
                'user':  {
                    'user_id': user['user_id'],
                    'username': user['username'],
                    'email': user['email'],
                    'role': user['role'],
                    'credit_score': user['credit_score']
                }
            }
        }), 201
        
    except Exception as e: 
        print(f"注册错误: {e}")
        return jsonify({'success': False, 'message': f'注册失败: {str(e)}'}), 500


@auth_bp.route('/login', methods=['POST'])
def login():
    """
    用户登录
    
    请求体:
    {
        "username": "string",  // 用户名或邮箱
        "password": "string"
    }
    """
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'success': False, 'message': '缺少请求数据'}), 400
        
        # 获取参数
        username = data.get('username', '').strip()
        password = data.get('password', '')
        
        # 验证必填字段
        if not username or not password:
            return jsonify({'success': False, 'message': '用户名和密码不能为空'}), 400
        
        # 查询用户（支持用户名或邮箱登录）
        users = db_instance.execute_query(
            '''SELECT user_id, username, email, password, role, credit_score, avatar_url, phone
               FROM Users 
               WHERE username = ? OR email = ?''',
            (username, username)
        )
        
        if not users:
            return jsonify({'success': False, 'message':  '用户名或密码错误'}), 401
        
        user = users[0]
        
        # 验证密码
        if not AuthHelper.verify_password(password, user['password']):
            return jsonify({'success': False, 'message': '用户名或密码错误'}), 401
        
        # 生成 Token
        token = AuthHelper.generate_token(
            user['user_id'],
            user['username'],
            user['role']
        )
        
        # 记录日志
        db_instance.execute_update(
            'INSERT INTO SystemLogs (user_id, action, description) VALUES (?, ?, ?)',
            (user['user_id'], 'LOGIN', f'用户 {user["username"]} 登录成功')
        )
        
        return jsonify({
            'success': True,
            'message': '登录成功',
            'data': {
                'token': token,
                'user': {
                    'user_id': user['user_id'],
                    'username': user['username'],
                    'email':  user['email'],
                    'role': user['role'],
                    'credit_score': user['credit_score'],
                    'avatar_url': user['avatar_url'],
                    'phone': user['phone']
                }
            }
        }), 200
        
    except Exception as e:
        print(f"登录错误: {e}")
        return jsonify({'success': False, 'message': f'登录失败: {str(e)}'}), 500


@auth_bp.route('/me', methods=['GET'])
@token_required
def get_current_user():
    """
    获取当前登录用户信息
    
    需要在 Header 中携带 Token: 
    Authorization: Bearer <token>
    """
    try:
        user_id = request.current_user['user_id']
        
        # 查询用户详细信息
        users = db_instance.execute_query(
            '''SELECT user_id, username, email, role, credit_score, 
                      avatar_url, phone, created_at
               FROM Users 
               WHERE user_id = ?''',
            (user_id,)
        )
        
        if not users:
            return jsonify({'success': False, 'message': '用户不存在'}), 404
        
        user = users[0]
        
        return jsonify({
            'success':  True,
            'data': {
                'user':  user
            }
        }), 200
        
    except Exception as e:
        print(f"获取用户信息错误:  {e}")
        return jsonify({'success': False, 'message': str(e)}), 500


@auth_bp.route('/logout', methods=['POST'])
@token_required
def logout():
    """
    用户登出
    
    注意:  JWT 是无状态的，登出只需客户端删除 Token
    这个接口主要用于记录日志
    """
    try:
        user_id = request.current_user['user_id']
        username = request.current_user['username']
        
        # 记录日志
        db_instance.execute_update(
            'INSERT INTO SystemLogs (user_id, action, description) VALUES (?, ?, ?)',
            (user_id, 'LOGOUT', f'用户 {username} 登出')
        )
        
        return jsonify({
            'success': True,
            'message': '登出成功'
        }), 200
        
    except Exception as e:
        print(f"登出错误: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500


@auth_bp.route('/test-protected', methods=['GET'])
@token_required
def test_protected():
    """
    测试接口 - 需要登录才能访问
    """
    return jsonify({
        'success': True,
        'message':  '你已通过认证',
        'user': request.current_user
    }), 200