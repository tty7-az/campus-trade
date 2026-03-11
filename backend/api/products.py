# backend/api/products.py
from flask import Blueprint, jsonify, request
from database.db_manager import db_instance
from utils.auth_helpers import token_required

products_bp = Blueprint('products', __name__)

@products_bp.route('/', methods=['GET'])
def get_products():
    """获取商品列表（支持搜索和筛选）"""
    try:  
        # 获取查询参数
        status = request.args.get('status', 'available')  # 默认只显示在售商品
        category_id = request.args.get('category_id')
        seller_id = request.args.get('seller_id')
        keyword = request.args.get('keyword', '').strip()  # 关键词搜索
        min_price = request.args.get('min_price')  # 最低价格
        max_price = request.args.get('max_price')  # 最高价格
        sort_by = request.args.get('sort_by', 'created_at')  # 排序字段
        sort_order = request.args.get('sort_order', 'DESC')  # 排序方式
        page = int(request.args.get('page', 1))
        page_size = int(request.args.get('page_size', 20))
        
        # 构建查询
        query = '''
            SELECT p.*, u.username, u.credit_score,
                   pc.name as category_name, pc.icon as category_icon
            FROM Products p 
            JOIN Users u ON p. seller_id = u.user_id
            LEFT JOIN ProductCategories pc ON p.category_id = pc.category_id
            WHERE 1=1
        '''
        params = []
        
        # 状态筛选
        if status: 
            query += ' AND p. status = ?'
            params. append(status)
        
        # 分类筛选
        if category_id:  
            query += ' AND p.category_id = ?'
            params.append(category_id)
        
        # 卖家筛选
        if seller_id:  
            query += ' AND p.seller_id = ?'
            params.append(seller_id)
        
        # 关键词搜索（标题或描述）
        if keyword: 
            query += ' AND (p.title LIKE ? OR p.description LIKE ? )'
            keyword_pattern = f'%{keyword}%'
            params.extend([keyword_pattern, keyword_pattern])
        
        # 价格区间筛选
        if min_price: 
            query += ' AND p. price >= ? '
            params.append(float(min_price))
        
        if max_price:
            query += ' AND p.price <= ?'
            params.append(float(max_price))
        
        # 排序
        valid_sort_fields = ['created_at', 'price', 'view_count', 'like_count']
        valid_sort_orders = ['ASC', 'DESC']
        
        if sort_by not in valid_sort_fields:
            sort_by = 'created_at'
        if sort_order. upper() not in valid_sort_orders:
            sort_order = 'DESC'
        
        query += f' ORDER BY p.{sort_by} {sort_order. upper()}'
        
        # 分页
        query += ' LIMIT ?  OFFSET ?'
        params. extend([page_size, (page - 1) * page_size])
        
        products = db_instance.execute_query(query, params)
        
        # 查询总数（用于分页）
        count_query = '''
            SELECT COUNT(*) as total
            FROM Products p 
            WHERE 1=1
        '''
        count_params = []
        
        if status:
            count_query += ' AND p.status = ?'
            count_params.append(status)
        if category_id:
            count_query += ' AND p.category_id = ?'
            count_params.append(category_id)
        if keyword:
            count_query += ' AND (p.title LIKE ?  OR p.description LIKE ?)'
            keyword_pattern = f'%{keyword}%'
            count_params.extend([keyword_pattern, keyword_pattern])
        if min_price:
            count_query += ' AND p.price >= ?'
            count_params.append(float(min_price))
        if max_price:
            count_query += ' AND p.price <= ?'
            count_params.append(float(max_price))
        
        total_result = db_instance.execute_query(count_query, count_params)
        total = total_result[0]['total'] if total_result else 0
        
        return jsonify({
            'success':  True,
            'products': products,
            'page': page,
            'page_size': page_size,
            'total': total,
            'total_pages': (total + page_size - 1) // page_size
        })
    
    except Exception as e: 
        print(f"获取商品列表错误:  {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'message': str(e)}), 500

@products_bp.route('/<int:product_id>/', methods=['GET'])
def get_product(product_id):
    """获取单个商品详情"""
    try:
        query = '''
            SELECT p.*, u.username, u.credit_score, u.phone,
                   pc.name as category_name, pc.icon as category_icon
            FROM Products p 
            JOIN Users u ON p.seller_id = u.user_id
            LEFT JOIN ProductCategories pc ON p.category_id = pc.category_id
            WHERE p.product_id = ?
        '''
        
        products = db_instance.execute_query(query, (product_id,))
        
        if not products:
            return jsonify({'success': False, 'message': '商品不存在'}), 404
        
        # 增加浏览量
        db_instance.execute_update(
            'UPDATE Products SET view_count = view_count + 1 WHERE product_id = ?',
            (product_id,)
        )
        
        return jsonify({'success': True, 'product':  products[0]})
    
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@products_bp.route('/<int:product_id>/status/', methods=['PUT'])
def update_product_status(product_id):
    """更新商品状态"""
    try: 
        data = request.get_json()
        new_status = data.get('status')
        
        valid_statuses = ['available', 'reserved', 'sold', 'hidden']
        if new_status not in valid_statuses:
            return jsonify({'success': False, 'message': '无效的状态'}), 400
        
        rows = db_instance.execute_update(
            'UPDATE Products SET status = ?, updated_at = CURRENT_TIMESTAMP WHERE product_id = ? ',
            (new_status, product_id)
        )
        
        if rows == 0:
            return jsonify({'success': False, 'message': '商品不存在'}), 404
        
        return jsonify({'success': True, 'message': '状态更新成功'})
    
    except Exception as e: 
        return jsonify({'success':  False, 'message': str(e)}), 500
    
from utils.auth_helpers import token_required

@products_bp.route('/', methods=['POST'])
@token_required
def create_product():
    """发布商品"""
    try: 
        data = request.get_json()
        
        if not data:  
            return jsonify({'success':  False, 'message': '缺少请求数据'}), 400
        
        # 获取参数
        title = data.get('title', '').strip()
        description = data. get('description', '').strip()
        price = data.get('price')
        category_id = data. get('category_id')
        
        # 验证必填字段
        if not title or not description: 
            return jsonify({'success': False, 'message': '标题和描述不能为空'}), 400
        
        if not price or price <= 0:
            return jsonify({'success': False, 'message': '价格必须大于0'}), 400
        
        # 获取当前用户ID
        user_id = request.current_user['user_id']
        
        # 插入商品数据
        db_instance.execute_update(
            '''INSERT INTO Products 
               (title, description, price, category_id, seller_id, status, view_count, like_count)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)''',
            (title, description, price, category_id, user_id, 'available', 0, 0)
        )
        
        # 记录日志
        db_instance.execute_update(
            'INSERT INTO SystemLogs (user_id, action, description) VALUES (?, ?, ?)',
            (user_id, 'CREATE_PRODUCT', f'发布商品:  {title}')
        )
        
        return jsonify({
            'success': True,
            'message': '商品发布成功'
        }), 201
        
    except Exception as e:
        print(f"发布商品错误: {e}")
        return jsonify({'success': False, 'message':  f'发布失败: {str(e)}'}), 500
    
@products_bp.route('/my/', methods=['GET'])
@token_required
def get_my_products():
    """
    获取当前用户发布的商品
    """
    try:
        user_id = request.current_user['user_id']
        
        products = db_instance.execute_query(
            '''SELECT p.*, u.username, u.credit_score, c.name as category_name, c.icon as category_icon
               FROM Products p
               LEFT JOIN Users u ON p.seller_id = u.user_id
               LEFT JOIN ProductCategories c ON p.category_id = c.category_id
               WHERE p.seller_id = ? 
               ORDER BY p.created_at DESC''',
            (user_id,)
        )
        
        return jsonify({
            'success':  True,
            'products': products
        })
        
    except Exception as e: 
        print(f"获取我的商品错误: {e}")
        return jsonify({'success': False, 'message':  str(e)}), 500
    
@products_bp.route('/<int:product_id>/', methods=['DELETE'])
@token_required
def delete_product(product_id):
    """
    删除商品（只能删除自己的商品）
    """
    try:
        user_id = request.current_user['user_id']
        role = request.current_user. get('role')
        
        # 查询商品
        products = db_instance.execute_query(
            'SELECT * FROM Products WHERE product_id = ?',
            (product_id,)
        )
        
        if not products:
            return jsonify({'success': False, 'message': '商品不存在'}), 404
        
        product = products[0]
        
        # 检查权限（只能删除自己的商品，或管理员可以删除任意商品）
        if product['seller_id'] != user_id and role != 'admin':
            return jsonify({'success': False, 'message':  '无权删除此商品'}), 403
        
        # 删除商品
        db_instance.execute_update(
            'DELETE FROM Products WHERE product_id = ?',
            (product_id,)
        )
        
        # 记录日志
        db_instance.execute_update(
            'INSERT INTO SystemLogs (user_id, action, description) VALUES (?, ?, ?)',
            (user_id, 'DELETE_PRODUCT', f'删除商品:  {product["title"]}')
        )
        
        return jsonify({
            'success': True,
            'message': '删除成功'
        })
        
    except Exception as e:
        print(f"删除商品错误: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'message': str(e)}), 500
    
@products_bp.route('/<int:product_id>/', methods=['PUT'])
@token_required
def update_product(product_id):
    """
    更新商品信息（只能更新自己的商品）
    """
    try:
        user_id = request.current_user['user_id']
        role = request.current_user. get('role')
        
        data = request.get_json()
        
        if not data: 
            return jsonify({'success':  False, 'message': '缺少请求数据'}), 400
        
        # 查询商品
        products = db_instance.execute_query(
            'SELECT * FROM Products WHERE product_id = ?',
            (product_id,)
        )
        
        if not products: 
            return jsonify({'success':  False, 'message': '商品不存在'}), 404
        
        product = products[0]
        
        # 检查权限
        if product['seller_id'] != user_id and role != 'admin':
            return jsonify({'success': False, 'message': '无权修改此商品'}), 403
        
        # 获取更新数据
        title = data.get('title', product['title']).strip()
        description = data.get('description', product['description']).strip()
        price = data.get('price', product['price'])
        category_id = data.get('category_id', product['category_id'])
        
        # 验证数据
        if not title or not description: 
            return jsonify({'success':  False, 'message': '标题和描述不能为空'}), 400
        
        if float(price) <= 0:
            return jsonify({'success': False, 'message': '价格必须大于0'}), 400
        
        # 更新商品
        db_instance.execute_update(
            '''UPDATE Products 
               SET title = ?, description = ?, price = ?, category_id = ?, updated_at = CURRENT_TIMESTAMP
               WHERE product_id = ? ''',
            (title, description, float(price), category_id, product_id)
        )
        
        # 记录日志
        db_instance.execute_update(
            'INSERT INTO SystemLogs (user_id, action, description) VALUES (?, ?, ?)',
            (user_id, 'UPDATE_PRODUCT', f'更新商品:  {title}')
        )
        
        return jsonify({
            'success': True,
            'message': '更新成功'
        })
        
    except Exception as e:
        print(f"更新商品错误: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'message': str(e)}), 500
    
# ==================== 管理员专用接口 ====================

@products_bp.route('/admin/hide/<int:product_id>', methods=['PUT'])
@token_required
def admin_hide_product(product_id):
    """管理员强制下架商品"""
    try:
        # 检查管理员权限
        if request.current_user['role'] != 'admin':
            return jsonify({'success': False, 'message': '权限不足'}), 403
        
        # 下架商品
        db_instance.execute_update(
            'UPDATE Products SET status = ?  WHERE product_id = ?',
            ('hidden', product_id)
        )
        
        # 记录日志
        db_instance.execute_update(
            'INSERT INTO SystemLogs (user_id, action, description) VALUES (?, ?, ?)',
            (request.current_user['user_id'], 'HIDE_PRODUCT', 
             f'强制下架商品 {product_id}')
        )
        
        return jsonify({
            'success': True,
            'message': '商品已下架'
        })
        
    except Exception as e:
        print(f"下架商品错误: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500


@products_bp.route('/admin/delete/<int:product_id>', methods=['DELETE'])
@token_required
def admin_delete_product(product_id):
    """管理员删除商品"""
    try:
        # 检查管理员权限
        if request.current_user['role'] != 'admin':
            return jsonify({'success': False, 'message': '权限不足'}), 403
        
        # 删除商品
        db_instance.execute_update(
            'DELETE FROM Products WHERE product_id = ?',
            (product_id,)
        )
        
        # 记录日志
        db_instance. execute_update(
            'INSERT INTO SystemLogs (user_id, action, description) VALUES (?, ?, ?)',
            (request.current_user['user_id'], 'DELETE_PRODUCT', 
             f'删除商品 {product_id}')
        )
        
        return jsonify({
            'success':  True,
            'message': '商品已删除'
        })
        
    except Exception as e: 
        print(f"删除商品错误: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500