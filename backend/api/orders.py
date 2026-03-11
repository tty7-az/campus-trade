# backend/api/orders.py
from flask import Blueprint, jsonify, request
from database. db_manager import db_instance
from utils.auth_helpers import token_required
import uuid
from datetime import datetime

orders_bp = Blueprint('orders', __name__)

@orders_bp.route('/', methods=['GET'])
@token_required
def get_orders():
    """获取订单列表"""
    try: 
        user_id = request.current_user.get('user_id')
        role = request.current_user.get('role')
        
        # 管理员可以查看所有订单，普通用户只能查看自己相关的订单
        if role == 'admin':
            query = '''
                SELECT o.*, 
                       buyer. username as buyer_name,
                       seller.username as seller_name
                FROM Orders o
                LEFT JOIN Users buyer ON o.buyer_id = buyer. user_id
                LEFT JOIN Users seller ON o.seller_id = seller.user_id
                ORDER BY o.created_at DESC
            '''
            orders = db_instance.execute_query(query)
        else:
            query = '''
                SELECT o.*, 
                       buyer.username as buyer_name,
                       seller.username as seller_name
                FROM Orders o
                LEFT JOIN Users buyer ON o.buyer_id = buyer.user_id
                LEFT JOIN Users seller ON o.seller_id = seller.user_id
                WHERE o.buyer_id = ?  OR o.seller_id = ? 
                ORDER BY o.created_at DESC
            '''
            orders = db_instance.execute_query(query, (user_id, user_id))
        
        return jsonify({
            'success':  True,
            'orders': orders
        })
        
    except Exception as e: 
        print(f"获取订单列表错误: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500


# 创建订单
@orders_bp.route('/', methods=['POST'])
@token_required
def create_order():
    """
    创建订单（购买商品）
    需要登录
    """
    try:
        data = request. get_json()
        
        if not data:  
            return jsonify({'success':  False, 'message': '缺少请求数据'}), 400
        
        product_id = data.get('product_id')
        quantity = data. get('quantity', 1)
        
        if not product_id: 
            return jsonify({'success': False, 'message':  '缺少商品ID'}), 400
        
        # 获取当前用户ID（买家）
        buyer_id = request.current_user['user_id']
        
        # 查询商品信息
        products = db_instance. execute_query(
            'SELECT * FROM Products WHERE product_id = ?',
            (product_id,)
        )
        
        if not products:
            return jsonify({'success': False, 'message': '商品不存在'}), 404
        
        product = products[0]
        
        # 检查商品状态
        if product['status'] != 'available': 
            return jsonify({'success':  False, 'message': '商品已售出或不可购买'}), 400
        
        # 检查是否是自己的商品
        if product['seller_id'] == buyer_id:
            return jsonify({'success': False, 'message': '不能购买自己的商品'}), 400
        
        # 生成订单号
        import uuid
        from datetime import datetime
        order_id = f"ORD{datetime.now().strftime('%Y%m%d%H%M%S')}{uuid.uuid4().hex[:6].upper()}"
        
        # 计算总金额和小计
        subtotal = product['price'] * quantity
        total_amount = subtotal  # 如果以后有运费等，可以在这里加上
        
        # 创建订单
        db_instance.execute_update(
            '''INSERT INTO Orders 
               (order_id, buyer_id, seller_id, total_amount, status)
               VALUES (?, ?, ?, ?, ?)''',
            (order_id, buyer_id, product['seller_id'], total_amount, 'pending')
        )
        
        # 创建订单项（包含 unit_price 和 subtotal）
        db_instance.execute_update(
            '''INSERT INTO OrderItems 
               (order_id, product_id, quantity, unit_price, subtotal)
               VALUES (?, ?, ?, ?, ?)''',
            (order_id, product_id, quantity, product['price'], subtotal)
        )
        
        # 更新商品状态为已售
        db_instance.execute_update(
            'UPDATE Products SET status = ? WHERE product_id = ?',
            ('sold', product_id)
        )
        
        # 记录日志
        db_instance.execute_update(
            'INSERT INTO SystemLogs (user_id, action, description) VALUES (?, ?, ?)',
            (buyer_id, 'CREATE_ORDER', f'创建订单:  {order_id}, 购买商品: {product["title"]}')
        )
        
        return jsonify({
            'success': True,
            'message': '订单创建成功',
            'order_id':  order_id
        }), 201
        
    except Exception as e:
        print(f"创建订单错误: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'success':  False, 'message': f'创建订单失败:  {str(e)}'}), 500
    
@orders_bp.route('/seller/', methods=['GET'])
@token_required
def get_seller_orders():
    """
    获取我卖出的订单（作为卖家）
    """
    try:
        user_id = request.current_user['user_id']
        
        orders = db_instance.execute_query(
            '''SELECT o. *, 
                   buyer. username as buyer_name,
                   seller.username as seller_name
               FROM Orders o
               LEFT JOIN Users buyer ON o.buyer_id = buyer.user_id
               LEFT JOIN Users seller ON o. seller_id = seller.user_id
               WHERE o.seller_id = ?
               ORDER BY o.created_at DESC''',
            (user_id,)
        )
        
        # 为每个订单添加 product_title
        for order in orders:
            items = db_instance.execute_query(
                '''SELECT p.title as product_title
                   FROM OrderItems oi
                   LEFT JOIN Products p ON oi.product_id = p.product_id
                   WHERE oi.order_id = ? 
                   LIMIT 1''',
                (order['order_id'],)
            )
            order['product_title'] = items[0]['product_title'] if items else '未知商品'
        
        return jsonify({
            'success': True,
            'orders': orders
        })
        
    except Exception as e: 
        print(f"获取卖家订单错误:  {e}")
        return jsonify({'success':  False, 'message': str(e)}), 500

@orders_bp.route('/buyer/', methods=['GET'])
@token_required
def get_buyer_orders():
    """
    获取我买到的订单（作为买家）
    """
    try:  
        user_id = request. current_user['user_id']
        
        # 获取订单基本信息
        orders = db_instance.execute_query(
            '''SELECT o.*, 
                   buyer. username as buyer_name,
                   seller.username as seller_name
               FROM Orders o
               LEFT JOIN Users buyer ON o.buyer_id = buyer.user_id
               LEFT JOIN Users seller ON o. seller_id = seller.user_id
               WHERE o.buyer_id = ?
               ORDER BY o.created_at DESC''',
            (user_id,)
        )
        
        # 为每个订单添加 product_title 和 has_commented
        for order in orders:
            # 获取订单的第一个商品标题
            items = db_instance.execute_query(
                '''SELECT p.title as product_title
                   FROM OrderItems oi
                   LEFT JOIN Products p ON oi.product_id = p.product_id
                   WHERE oi.order_id = ? 
                   LIMIT 1''',
                (order['order_id'],)
            )
            order['product_title'] = items[0]['product_title'] if items else '未知商品'
            
            # 检查是否已评价
            comments = db_instance.execute_query(
                'SELECT comment_id FROM Comments WHERE order_id = ?',
                (order['order_id'],)
            )
            order['has_commented'] = len(comments) > 0
        
        return jsonify({
            'success':  True,
            'orders': orders
        })
      
    except Exception as e: 
        print(f"获取买家订单错误: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'success':  False, 'message': str(e)}), 500
    
@orders_bp.route('/<order_id>/detail/', methods=['GET'])
@token_required
def get_order_detail(order_id):
    """获取订单详情（买家或卖家）"""
    try:
        user_id = request.current_user['user_id']
        
        # 查询订单基本信息
        orders = db_instance.execute_query(
            '''SELECT 
                o.*,
                buyer. username as buyer_name,
                buyer.email as buyer_email,
                buyer.phone as buyer_phone,
                seller.username as seller_name,
                seller.email as seller_email,
                seller.phone as seller_phone
               FROM Orders o
               LEFT JOIN Users buyer ON o.buyer_id = buyer.user_id
               LEFT JOIN Users seller ON o. seller_id = seller.user_id
               WHERE o.order_id = ? ''',
            (order_id,)
        )
        
        if not orders: 
            return jsonify({'success':  False, 'message': '订单不存在'}), 404
        
        order = orders[0]
        
        # 检查权限：只能查看自己相关的订单
        if order['buyer_id'] != user_id and order['seller_id'] != user_id:
            return jsonify({'success': False, 'message': '无权查看此订单'}), 403
        
        # 查询订单项
        order_items = db_instance.execute_query(
            '''SELECT 
                oi.*,
                p.title as product_title,
                p.description as product_description,
                p.price as product_price
               FROM OrderItems oi
               LEFT JOIN Products p ON oi.product_id = p.product_id
               WHERE oi.order_id = ?''',
            (order_id,)
        )
        
        order['items'] = order_items if order_items else []
        
        return jsonify({
            'success': True,
            'order': order
        })
        
    except Exception as e:
        print(f"查询订单详情错误: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'message': str(e)}), 500
@orders_bp.route('/<order_id>/confirm/', methods=['PUT'])
@token_required
def confirm_order(order_id):
    """
    确认收货（买家操作）
    """
    try:
        user_id = request.current_user['user_id']
        
        # 查询订单
        orders = db_instance.execute_query(
            'SELECT * FROM Orders WHERE order_id = ?',
            (order_id,)
        )
        
        if not orders:
            return jsonify({'success': False, 'message':  '订单不存在'}), 404
        
        order = orders[0]
        
        # 检查是否是买家
        if order['buyer_id'] != user_id: 
            return jsonify({'success':  False, 'message': '只有买家可以确认收货'}), 403
        
        # 检查订单状态
        if order['status'] == 'completed':
            return jsonify({'success': False, 'message': '订单已完成'}), 400
        
        # 更新订单状态
        db_instance.execute_update(
            '''UPDATE Orders 
               SET status = 'completed'
               WHERE order_id = ?''',
            (order_id,)
        )
        
        # 记录日志
        db_instance.execute_update(
            'INSERT INTO SystemLogs (user_id, action, description) VALUES (?, ?, ?)',
            (user_id, 'CONFIRM_ORDER', f'确认收货: {order_id}')
        )
        
        return jsonify({
            'success': True,
            'message': '确认收货成功'
        })
        
    except Exception as e:
        print(f"确认收货错误: {e}")
        import traceback
        traceback. print_exc()
        return jsonify({'success': False, 'message': str(e)}), 500

@orders_bp.route('/<order_id>/cancel/', methods=['PUT'])
@token_required
def cancel_order(order_id):
    """
    取消订单（买家或卖家）
    只能取消 pending 状态的订单
    """
    try:
        user_id = request.current_user['user_id']
        
        # 查询订单
        orders = db_instance.execute_query(
            'SELECT * FROM Orders WHERE order_id = ? ',
            (order_id,)
        )
        
        if not orders:
            return jsonify({'success': False, 'message': '订单不存在'}), 404
        
        order = orders[0]
        
        # 检查权限：必须是买家或卖家
        if order['buyer_id'] != user_id and order['seller_id'] != user_id:
            return jsonify({'success': False, 'message': '无权取消此订单'}), 403
        
        # 检查订单状态：只能取消 pending 状态的订单
        if order['status'] != 'pending':
            return jsonify({'success': False, 'message': '只能取消待处理的订单'}), 400
        
        # 更新订单状态为取消
        db_instance.execute_update(
            'UPDATE Orders SET status = ? WHERE order_id = ? ',
            ('cancelled', order_id)
        )
        
        # 恢复商品状态为在售
        order_items = db_instance.execute_query(
            'SELECT product_id FROM OrderItems WHERE order_id = ?',
            (order_id,)
        )
        
        for item in order_items:
            db_instance.execute_update(
                'UPDATE Products SET status = ? WHERE product_id = ? ',
                ('available', item['product_id'])
            )
        
        # 记录日志
        role = '买家' if order['buyer_id'] == user_id else '卖家'
        db_instance.execute_update(
            'INSERT INTO SystemLogs (user_id, action, description) VALUES (?, ?, ?)',
            (user_id, 'CANCEL_ORDER', f'{role}取消订单:  {order_id}')
        )
        
        return jsonify({
            'success': True,
            'message': '订单已取消，商品已恢复在售'
        })
        
    except Exception as e:
        print(f"取消订单错误: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'message': str(e)}), 500
    
# ==================== 管理员专用接口 ====================

@orders_bp.route('/admin/cancel/<order_id>', methods=['PUT'])
@token_required
def admin_cancel_order(order_id):
    """管理员取消订单"""
    try: 
        # 检查管理员权限
        if request. current_user['role'] != 'admin':
            return jsonify({'success': False, 'message': '权限不足'}), 403
        
        # 查询订单信息
        orders = db_instance.execute_query(
            'SELECT * FROM Orders WHERE order_id = ? ',
            (order_id,)
        )
        
        if not orders:
            return jsonify({'success': False, 'message': '订单不存在'}), 404
        
        order = orders[0]
        
        # 检查订单状态
        if order['status'] == 'cancelled':
            return jsonify({'success': False, 'message': '订单已取消'}), 400
        
        # 取消订单
        db_instance.execute_update(
            'UPDATE Orders SET status = ? WHERE order_id = ? ',
            ('cancelled', order_id)
        )
        
        # 查询订单项，恢复商品状态
        order_items = db_instance.execute_query(
            'SELECT product_id FROM OrderItems WHERE order_id = ?',
            (order_id,)
        )
        
        # 恢复所有商品状态为在售
        for item in order_items:
            db_instance.execute_update(
                'UPDATE Products SET status = ? WHERE product_id = ?',
                ('available', item['product_id'])
            )
        
        # 记录日志
        db_instance.execute_update(
            'INSERT INTO SystemLogs (user_id, action, description) VALUES (?, ?, ?)',
            (request.current_user['user_id'], 'CANCEL_ORDER', 
             f'管理员取消订单 {order_id}')
        )
        
        return jsonify({
            'success':  True,
            'message': '订单已取消'
        })
        
    except Exception as e:  
        print(f"取消订单错误: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'message': str(e)}), 500


@orders_bp.route('/admin/detail/<order_id>', methods=['GET'])
@token_required
def admin_get_order_detail(order_id):
    """管理员查看订单详情"""
    try:  
        # 检查管理员权限
        if request.current_user['role'] != 'admin':
            return jsonify({'success': False, 'message': '权限不足'}), 403
        
        # 查询订单基本信息
        orders = db_instance.execute_query(
            '''SELECT 
                o.*,
                buyer.username as buyer_name,
                buyer.email as buyer_email,
                buyer.phone as buyer_phone,
                seller.username as seller_name,
                seller.email as seller_email,
                seller.phone as seller_phone
               FROM Orders o
               LEFT JOIN Users buyer ON o.buyer_id = buyer.user_id
               LEFT JOIN Users seller ON o. seller_id = seller.user_id
               WHERE o.order_id = ? ''',
            (order_id,)
        )
        
        if not orders:
            return jsonify({'success': False, 'message': '订单不存在'}), 404
        
        order = orders[0]
        
        # 查询订单项（商品信息）
        order_items = db_instance.execute_query(
            '''SELECT 
                oi.*,
                p.title as product_title,
                p.description as product_description,
                p. price as product_price
               FROM OrderItems oi
               LEFT JOIN Products p ON oi. product_id = p.product_id
               WHERE oi.order_id = ?''',
            (order_id,)
        )
        
        # 将订单项添加到订单信息中
        order['items'] = order_items if order_items else []
        
        return jsonify({
            'success':  True,
            'order': order
        })
        
    except Exception as e: 
        print(f"查询订单详情错误: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'message': str(e)}), 500