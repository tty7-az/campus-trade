# backend/api/categories.py
from flask import Blueprint, jsonify, request
from database.db_manager import db_instance
from utils.auth_helpers import token_required

categories_bp = Blueprint('categories', __name__)

@categories_bp.route('/', methods=['GET'])
def get_categories():
    """获取分类列表"""
    try:
        query = '''
            SELECT * FROM ProductCategories 
            ORDER BY sort_order, category_id
        '''
        categories = db_instance.execute_query(query)
        
        return jsonify({
            'success': True,
            'categories': categories,
            'count': len(categories)
        })
    
    except Exception as e:
        return jsonify({'success': False, 'message':  str(e)}), 500
    
# ============== 创建分类（管理员） ==============
@categories_bp. route('/', methods=['POST'])
@token_required
def create_category():
    """
    创建新分类（管理员）
    """
    try:
        # 检查管理员权限
        if request.current_user['role'] != 'admin':
            return jsonify({'success': False, 'message':  '权限不足'}), 403
        
        data = request.get_json()
        
        name = data.get('name', '').strip()
        description = data.get('description', '').strip()
        icon = data.get('icon', '📦').strip()
        
        if not name: 
            return jsonify({'success': False, 'message':  '分类名称不能为空'}), 400
        
        # 检查分类名是否已存在
        existing = db_instance.execute_query(
            'SELECT category_id FROM ProductCategories WHERE name = ?',
            (name,)
        )
        
        if existing: 
            return jsonify({'success': False, 'message': '分类名称已存在'}), 400
        
        # 获取当前最大的 sort_order
        max_sort = db_instance.execute_query(
            'SELECT MAX(sort_order) as max_sort FROM ProductCategories'
        )
        
        sort_order = (max_sort[0]['max_sort'] or 0) + 1 if max_sort else 1
        
        # 创建分类
        db_instance.execute_update(
            'INSERT INTO ProductCategories (name, description, icon, sort_order) VALUES (?, ?, ?, ?)',
            (name, description, icon, sort_order)
        )
        
        # 记录日志
        db_instance.execute_update(
            'INSERT INTO SystemLogs (user_id, action, description) VALUES (?, ?, ?)',
            (request. current_user['user_id'], 'CREATE_CATEGORY', f'创建分类: {name}')
        )
        
        return jsonify({
            'success': True,
            'message': '分类创建成功'
        }), 201
        
    except Exception as e: 
        print(f"创建分类错误: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'message': str(e)}), 500

# ============== 更新分类（管理员） ==============
@categories_bp.route('/<int:category_id>', methods=['PUT'])
@token_required
def update_category(category_id):
    """
    更新分类（管理员）
    """
    try: 
        # 检查管理员权限
        if request.current_user['role'] != 'admin': 
            return jsonify({'success': False, 'message': '权限不足'}), 403
        
        data = request.get_json()
        
        name = data.get('name', '').strip()
        description = data. get('description', '').strip()
        icon = data.get('icon', '📦').strip()
        
        if not name: 
            return jsonify({'success':  False, 'message':  '分类名称不能为空'}), 400
        
        # 检查分类是否存在
        existing = db_instance.execute_query(
            'SELECT * FROM ProductCategories WHERE category_id = ? ',
            (category_id,)
        )
        
        if not existing:
            return jsonify({'success': False, 'message': '分类不存在'}), 404
        
        # 检查新名称是否与其他分类重复
        duplicate = db_instance. execute_query(
            'SELECT category_id FROM ProductCategories WHERE name = ?  AND category_id != ?',
            (name, category_id)
        )
        
        if duplicate:
            return jsonify({'success': False, 'message':   '分类名称已被使用'}), 400
        
        # 更新分类
        db_instance.execute_update(
            'UPDATE ProductCategories SET name = ?, description = ?, icon = ?  WHERE category_id = ?',
            (name, description, icon, category_id)
        )
        
        # 记录日志
        db_instance.execute_update(
            'INSERT INTO SystemLogs (user_id, action, description) VALUES (?, ?, ?)',
            (request. current_user['user_id'], 'UPDATE_CATEGORY', f'更新分类:  {name}')
        )
        
        return jsonify({
            'success': True,
            'message': '分类更新成功'
        })
        
    except Exception as e:
        print(f"更新分类错误: {e}")
        import traceback
        traceback. print_exc()
        return jsonify({'success': False, 'message': str(e)}), 500

# ============== 删除分类（管理员） ==============
@categories_bp. route('/<int:category_id>', methods=['DELETE'])
@token_required
def delete_category(category_id):
    """
    删除分类（管理员）
    """
    try:
        # 检查管理员权限
        if request.current_user['role'] != 'admin':  
            return jsonify({'success': False, 'message': '权限不足'}), 403
        
        # 检查分类是否存在
        existing = db_instance.execute_query(
            'SELECT name FROM ProductCategories WHERE category_id = ?',
            (category_id,)
        )
        
        if not existing:
            return jsonify({'success': False, 'message': '分类不存在'}), 404
        
        category_name = existing[0]['name']
        
        # 检查是否有商品使用该分类
        products = db_instance.execute_query(
            'SELECT COUNT(*) as count FROM Products WHERE category_id = ?',
            (category_id,)
        )
        
        if products and products[0]['count'] > 0:
            return jsonify({
                'success': False, 
                'message': f'该分类下有 {products[0]["count"]} 个商品，无法删除'
            }), 400
        
        # 删除分类
        db_instance.execute_update(
            'DELETE FROM ProductCategories WHERE category_id = ?',
            (category_id,)
        )
        
        # 记录日志
        db_instance. execute_update(
            'INSERT INTO SystemLogs (user_id, action, description) VALUES (?, ?, ?)',
            (request.current_user['user_id'], 'DELETE_CATEGORY', f'删除分类: {category_name}')
        )
        
        return jsonify({
            'success': True,
            'message': '分类删除成功'
        })
        
    except Exception as e:  
        print(f"删除分类错误: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'message': str(e)}), 500