# backend/api/users.py
from flask import Blueprint, jsonify, request
from database.db_manager import db_instance
from utils.auth_helpers import token_required

users_bp = Blueprint('users', __name__)

@users_bp.route('/', methods=['GET'])
def get_users():
    """获取用户列表"""
    try: 
        query = '''
            SELECT user_id, username, email, role, credit_score, 
                   phone, avatar_url, created_at
            FROM Users 
            ORDER BY created_at DESC
        '''
        users = db_instance.execute_query(query)
        
        return jsonify({
            'success': True,
            'users': users,
            'count': len(users)
        })
    
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@users_bp.route('/<int:user_id>', methods=['GET'])
def get_user(user_id):
    """获取单个用户信息"""
    try:
        query = '''
            SELECT user_id, username, email, role, credit_score, 
                   phone, avatar_url, created_at
            FROM Users 
            WHERE user_id = ? 
        '''
        users = db_instance.execute_query(query, (user_id,))
        
        if not users: 
            return jsonify({'success': False, 'message': '用户不存在'}), 404
        
        return jsonify({'success': True, 'user':  users[0]})
    
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500
    
@users_bp.route('/profile', methods=['PUT'])
@token_required
def update_profile():
    """更新用户联系方式"""
    try:
        user_id = request.current_user['user_id']
        data = request.get_json()
        
        phone = data.get('phone', '').strip()
        
        # 更新手机号
        db_instance.execute_update(
            'UPDATE Users SET phone = ? WHERE user_id = ?',
            (phone, user_id)
        )
        
        return jsonify({
            'success':  True,
            'message': '更新成功'
        })
        
    except Exception as e: 
        print(f"更新联系方式错误: {e}")
        return jsonify({'success': False, 'message':  str(e)}), 500


@users_bp.route('/password', methods=['PUT'])
@token_required
def change_password():
    """修改密码"""
    try: 
        user_id = request.current_user['user_id']
        data = request.get_json()
        
        old_password = data.get('old_password')
        new_password = data. get('new_password')
        
        if not old_password or not new_password:
            return jsonify({'success': False, 'message':  '密码不能为空'}), 400
        
        # 查询当前密码
        users = db_instance.execute_query(
            'SELECT password FROM Users WHERE user_id = ? ',
            (user_id,)
        )
        
        if not users:
            return jsonify({'success': False, 'message': '用户不存在'}), 404
        
        # 验证旧密码
        from utils.auth_helpers import AuthHelper
        if not AuthHelper.verify_password(old_password, users[0]['password']):
            return jsonify({'success': False, 'message': '当前密码错误'}), 400
        
        # 更新密码
        new_hashed = AuthHelper.hash_password(new_password)
        db_instance.execute_update(
            'UPDATE Users SET password = ? WHERE user_id = ?',
            (new_hashed, user_id)
        )
        
        # 记录日志
        db_instance.execute_update(
            'INSERT INTO SystemLogs (user_id, action, description) VALUES (?, ?, ?)',
            (user_id, 'CHANGE_PASSWORD', '修改密码')
        )
        
        return jsonify({
            'success': True,
            'message': '密码修改成功'
        })
        
    except Exception as e:
        print(f"修改密码错误: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'message': str(e)}), 500
    
# ==================== 管理员专用接口 ====================

@users_bp.route('/admin/update-credit', methods=['PUT'])
@token_required
def admin_update_credit():
    """管理员修改用户信用分"""
    try:
        # 检查管理员权限
        if request.current_user['role'] != 'admin': 
            return jsonify({'success': False, 'message': '权限不足'}), 403
        
        data = request.get_json()
        user_id = data.get('user_id')
        new_credit = data.get('credit_score')
        
        if not user_id or new_credit is None:
            return jsonify({'success': False, 'message': '参数错误'}), 400
        
        # 更新信用分
        db_instance. execute_update(
            'UPDATE Users SET credit_score = ? WHERE user_id = ?',
            (new_credit, user_id)
        )
        
        # 记录日志
        db_instance.execute_update(
            'INSERT INTO SystemLogs (user_id, action, description) VALUES (?, ?, ?)',
            (request.current_user['user_id'], 'UPDATE_CREDIT', 
             f'修改用户 {user_id} 的信用分为 {new_credit}')
        )
        
        return jsonify({
            'success': True,
            'message': '信用分修改成功'
        })
        
    except Exception as e:
        print(f"修改信用分错误: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500


@users_bp.route('/admin/toggle-ban', methods=['PUT'])
@token_required
def admin_toggle_ban():
    """管理员封禁/解封用户"""
    try:
        # 检查管理员权限
        if request.current_user['role'] != 'admin': 
            return jsonify({'success': False, 'message':  '权限不足'}), 403
        
        data = request.get_json()
        user_id = data.get('user_id')
        is_banned = data.get('is_banned', True)
        
        if not user_id: 
            return jsonify({'success':  False, 'message': '参数错误'}), 400
        
        # 检查是否尝试封禁自己
        if user_id == request.current_user['user_id']:
            return jsonify({'success': False, 'message':  '不能封禁自己'}), 400
        
        # 用 0 表示封禁，100 表示解封
        if is_banned:
            db_instance.execute_update(
                'UPDATE Users SET credit_score = 0 WHERE user_id = ?',
                (user_id,)
            )
            action_text = '封禁'
        else:
            db_instance. execute_update(
                'UPDATE Users SET credit_score = 100 WHERE user_id = ?',
                (user_id,)
            )
            action_text = '解封'
        
        # 记录日志
        db_instance.execute_update(
            'INSERT INTO SystemLogs (user_id, action, description) VALUES (?, ?, ?)',
            (request.current_user['user_id'], 'BAN_USER', 
             f'{action_text}用户 {user_id}')
        )
        
        return jsonify({
            'success': True,
            'message':  f'{action_text}成功'
        })
        
    except Exception as e: 
        print(f"封禁用户错误: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500

@users_bp.route('/admin/delete-user/<int:user_id>', methods=['DELETE'])
@token_required
def admin_delete_user(user_id):
    """管理员删除用户"""
    try:
        # 检查管理员权限
        if request.current_user['role'] != 'admin':
            return jsonify({'success': False, 'message': '权限不足'}), 403
        
        # 检查是否尝试删除自己
        if user_id == request.current_user['user_id']: 
            return jsonify({'success': False, 'message': '不能删除自己'}), 400
        
        # 删除用户（注意：需要处理外键关联）
        db_instance.execute_update(
            'DELETE FROM Users WHERE user_id = ?',
            (user_id,)
        )
        
        # 记录日志
        db_instance.execute_update(
            'INSERT INTO SystemLogs (user_id, action, description) VALUES (?, ?, ?)',
            (request.current_user['user_id'], 'DELETE_USER', 
             f'删除用户 {user_id}')
        )
        
        return jsonify({
            'success': True,
            'message': '用户删除成功'
        })
        
    except Exception as e: 
        print(f"删除用户错误: {e}")
        return jsonify({'success':  False, 'message': str(e)}), 500
    
@users_bp.route('/seller/<int:seller_id>', methods=['GET'])
def get_seller_info(seller_id):
    """
    获取卖家信息（公开）
    """
    try: 
        # 查询卖家基本信息
        sellers = db_instance.execute_query(
            '''SELECT user_id, username, email, credit_score, avatar_url, created_at
               FROM Users WHERE user_id = ?''',
            (seller_id,)
        )
        
        if not sellers:
            return jsonify({'success': False, 'message':  '卖家不存在'}), 404
        
        seller = sellers[0]
        
        # 统计在售商品数量
        available_products = db_instance.execute_query(
            'SELECT COUNT(*) as count FROM Products WHERE seller_id = ?  AND status = "available"',
            (seller_id,)
        )
        
        # 统计已售商品数量
        sold_products = db_instance.execute_query(
            'SELECT COUNT(*) as count FROM Products WHERE seller_id = ? AND status = "sold"',
            (seller_id,)
        )
        
        # 统计评价数量和平均分
        comments = db_instance.execute_query(
            'SELECT COUNT(*) as count, AVG(rating) as avg_rating FROM Comments WHERE seller_id = ?',
            (seller_id,)
        )
        
        seller['statistics'] = {
            'available_products': available_products[0]['count'] if available_products else 0,
            'sold_products': sold_products[0]['count'] if sold_products else 0,
            'total_comments': comments[0]['count'] if comments else 0,
            'avg_rating': round(comments[0]['avg_rating'], 1) if comments and comments[0]['avg_rating'] else 0
        }
        
        return jsonify({
            'success': True,
            'seller': seller
        })
        
    except Exception as e:
        print(f"获取卖家信息错误: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500