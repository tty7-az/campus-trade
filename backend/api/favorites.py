# backend/api/favorites.py
from flask import Blueprint, jsonify, request
from database. db_manager import db_instance
from utils.auth_helpers import token_required

favorites_bp = Blueprint('favorites', __name__)

# ============== 获取我的收藏列表 ==============
@favorites_bp.route('/', methods=['GET'])
@token_required
def get_my_favorites():
    """
    获取当前用户的收藏列表
    """
    try: 
        user_id = request.current_user['user_id']
        
        favorites = db_instance.execute_query(
            '''SELECT 
                f.favorite_id,
                f.created_at as favorited_at,
                p.*,
                u.username as seller_name,
                u.credit_score as seller_credit,
                c.name as category_name
               FROM Favorites f
               LEFT JOIN Products p ON f.product_id = p.product_id
               LEFT JOIN Users u ON p.seller_id = u.user_id
               LEFT JOIN ProductCategories c ON p.category_id = c.category_id
               WHERE f.user_id = ? 
               ORDER BY f.created_at DESC''',
            (user_id,)
        )
        
        return jsonify({
            'success': True,
            'favorites': favorites,
            'count': len(favorites)
        })
        
    except Exception as e:
        print(f"❌ 获取收藏列表错误: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'message': str(e)}), 500

# ============== 添加收藏 ==============
@favorites_bp.route('/', methods=['POST'])
@token_required
def add_favorite():
    """
    添加商品到收藏
    """
    try:
        data = request.get_json()
        
        if not data:  
            return jsonify({'success':   False, 'message': '缺少请求数据'}), 400
        
        product_id = data.get('product_id')
        
        if not product_id:  
            return jsonify({'success':  False, 'message': '缺少商品ID'}), 400
        
        user_id = request.current_user['user_id']
        
        # 检查商品是否存在
        product = db_instance.execute_query(
            'SELECT product_id, title, seller_id FROM Products WHERE product_id = ?',
            (product_id,)
        )
        
        if not product: 
            return jsonify({'success':  False, 'message': '商品不存在'}), 404
        
        # 不能收藏自己的商品
        if product[0]['seller_id'] == user_id:
            return jsonify({'success': False, 'message': '不能收藏自己的商品'}), 400
        
        # 检查是否已收藏
        existing = db_instance.execute_query(
            'SELECT favorite_id FROM Favorites WHERE user_id = ?   AND product_id = ?',
            (user_id, product_id)
        )
        
        if existing:
            return jsonify({'success': False, 'message': '已经收藏过该商品'}), 400
        
        # 添加收藏
        db_instance.execute_update(
            'INSERT INTO Favorites (user_id, product_id) VALUES (?, ?)',
            (user_id, product_id)
        )
        
        # 更新商品收藏量
        db_instance.execute_update(
            'UPDATE Products SET like_count = like_count + 1 WHERE product_id = ?',
            (product_id,)
        )
        
        # 记录日志
        db_instance.execute_update(
            'INSERT INTO SystemLogs (user_id, action, description) VALUES (?, ?, ?)',
            (user_id, 'ADD_FAVORITE', f'收藏商品:   {product[0]["title"]}')
        )
        
        return jsonify({
            'success': True,
            'message':   '收藏成功'
        }), 201
        
    except Exception as e:
        print(f"❌ 添加收藏错误: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'message': str(e)}), 500

# ============== 取消收藏 ==============
@favorites_bp.route('/<int:product_id>', methods=['DELETE'])
@token_required
def remove_favorite(product_id):
    """
    取消收藏商品
    """
    try:
        user_id = request.current_user['user_id']
        
        # 检查是否已收藏
        existing = db_instance.execute_query(
            'SELECT favorite_id FROM Favorites WHERE user_id = ? AND product_id = ?',
            (user_id, product_id)
        )
        
        if not existing:  
            return jsonify({'success':   False, 'message': '未收藏该商品'}), 404
        
        # 删除收藏
        db_instance.execute_update(
            'DELETE FROM Favorites WHERE user_id = ? AND product_id = ?',
            (user_id, product_id)
        )
        
        # 更新商品收藏量（不能低于0）
        db_instance.execute_update(
            'UPDATE Products SET like_count = MAX(0, like_count - 1) WHERE product_id = ? ',
            (product_id,)
        )
        
        # 记录日志
        db_instance.execute_update(
            'INSERT INTO SystemLogs (user_id, action, description) VALUES (?, ?, ?)',
            (user_id, 'REMOVE_FAVORITE', f'取消收藏商品ID: {product_id}')
        )
        
        return jsonify({
            'success': True,
            'message':  '已取消收藏'
        })
        
    except Exception as e:
        print(f"❌ 取消收藏错误: {e}")
        import traceback
        traceback. print_exc()
        return jsonify({'success': False, 'message': str(e)}), 500

# ============== 检查是否已收藏 ==============
@favorites_bp. route('/check/<int:product_id>', methods=['GET'])
@token_required
def check_favorite(product_id):
    """
    检查商品是否已收藏
    """
    try:
        user_id = request.current_user['user_id']
        
        existing = db_instance.execute_query(
            'SELECT favorite_id FROM Favorites WHERE user_id = ? AND product_id = ?',
            (user_id, product_id)
        )
        
        return jsonify({
            'success':  True,
            'is_favorited': len(existing) > 0
        })
        
    except Exception as e:
        print(f"❌ 检查收藏状态错误: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500

# ============== 获取所有收藏记录（管理员） ==============
@favorites_bp. route('/all', methods=['GET'])
@token_required
def get_all_favorites():
    """
    获取所有收藏记录（管理员用于数据库查看器）
    """
    try: 
        # 检查管理员权限
        if request.current_user['role'] != 'admin':
            return jsonify({'success': False, 'message': '权限不足'}), 403
        
        favorites = db_instance.execute_query(
            '''SELECT 
                f.*,
                u.username,
                p.title as product_title,
                seller. username as seller_name
               FROM Favorites f
               LEFT JOIN Users u ON f.user_id = u.user_id
               LEFT JOIN Products p ON f. product_id = p.product_id
               LEFT JOIN Users seller ON p.seller_id = seller. user_id
               ORDER BY f.created_at DESC'''
        )
        
        return jsonify({
            'success': True,
            'favorites': favorites
        })
        
    except Exception as e:
        print(f"❌ 获取所有收藏错误: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'message': str(e)}), 500