# backend/api/comments.py
from flask import Blueprint, jsonify, request
from database.db_manager import db_instance
from utils. auth_helpers import token_required

comments_bp = Blueprint('comments', __name__)
    
@comments_bp.route('/', methods=['POST'])
@token_required
def create_comment():
    """
    创建评价（买家评价卖家）
    """
    try:
        data = request. get_json()
        
        if not data: 
            return jsonify({'success':  False, 'message': '缺少请求数据'}), 400
        
        order_id = data.get('order_id')
        rating = data.get('rating')
        content = data.get('content', '').strip()
        
        if not order_id or not rating:  
            return jsonify({'success':  False, 'message': '缺少必填参数'}), 400
        
        if rating < 1 or rating > 5:
            return jsonify({'success': False, 'message': '评分必须在1-5之间'}), 400
        
        buyer_id = request.current_user['user_id']
        
        # 查询订单信息
        orders = db_instance.execute_query(
            '''SELECT o.*, p.product_id, p.seller_id, p.title as product_title
               FROM Orders o
               JOIN OrderItems oi ON o.order_id = oi.order_id
               JOIN Products p ON oi.product_id = p.product_id
               WHERE o.order_id = ?''',
            (order_id,)
        )
        
        if not orders:  
            return jsonify({'success': False, 'message': '订单不存在'}), 404
        
        order = orders[0]
        
        # 验证是否是买家
        if order['buyer_id'] != buyer_id:  
            return jsonify({'success': False, 'message': '只有买家可以评价'}), 403
        
        # 验证订单状态
        if order['status'] != 'completed':
            return jsonify({'success': False, 'message': '订单未完成，无法评价'}), 400
        
        # 检查是否已评价
        existing = db_instance.execute_query(
            'SELECT comment_id FROM Comments WHERE order_id = ?',
            (order_id,)
        )
        
        if existing:
            return jsonify({'success': False, 'message':  '该订单已评价'}), 400
        
        # 插入评价
        db_instance.execute_update(
            '''INSERT INTO Comments 
               (seller_id, buyer_id, order_id, product_id, rating, content)
               VALUES (?, ?, ?, ?, ?, ?)''',
            (order['seller_id'], buyer_id, order_id, order['product_id'], rating, content)
        )
        
        # 更新卖家信用分
        credit_change = {
            5: 5,
            4: 2,
            3: 0,
            2: -3,
            1: -5
        }. get(rating, 0)
        
        if credit_change != 0:
            db_instance.execute_update(
                'UPDATE Users SET credit_score = credit_score + ? WHERE user_id = ?',
                (credit_change, order['seller_id'])
            )
        
        # 记录日志
        db_instance.execute_update(
            'INSERT INTO SystemLogs (user_id, action, description) VALUES (?, ?, ?)',
            (buyer_id, 'CREATE_COMMENT', f'评价订单 {order_id}，评分 {rating}星')
        )
        
        return jsonify({
            'success': True,
            'message':  '评价成功',
            'credit_change': credit_change
        }), 201
        
    except Exception as e:
        print(f"❌ 创建评价错误: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'message': str(e)}), 500


@comments_bp.route('/seller/<int:seller_id>', methods=['GET'])
def get_seller_comments(seller_id):
    """
    获取卖家的所有评价
    """
    try:
        comments = db_instance.execute_query(
            '''SELECT c.*, 
                      buyer. username as buyer_name,
                      p.title as product_title,
                      p.product_id
               FROM Comments c
               LEFT JOIN Users buyer ON c.buyer_id = buyer.user_id
               LEFT JOIN Products p ON c. product_id = p.product_id
               WHERE c.seller_id = ?  
               ORDER BY c.created_at DESC''',
            (seller_id,)
        )
        
        # 计算统计数据
        total = len(comments)
        avg_rating = sum(c['rating'] for c in comments) / total if total > 0 else 0
        
        return jsonify({
            'success':  True,
            'comments': comments,
            'statistics': {
                'total': total,
                'avg_rating':  round(avg_rating, 1)
            }
        })
        
    except Exception as e: 
        print(f"❌ 获取卖家评价错误: {e}")
        return jsonify({'success':  False, 'message': str(e)}), 500


@comments_bp.route('/check/<order_id>', methods=['GET'])
@token_required
def check_order_commented(order_id):
    """
    检查订单是否已评价
    """
    try:
        comments = db_instance.execute_query(
            'SELECT comment_id FROM Comments WHERE order_id = ?',
            (order_id,)
        )
        
        return jsonify({
            'success':  True,
            'has_commented': len(comments) > 0
        })
        
    except Exception as e:
        print(f"❌ 检查评价错误: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500


@comments_bp.route('/to-comment/', methods=['GET'])
@token_required
def get_to_comment_orders():
    """
    获取待评价订单（已完成但未评价的订单）
    """
    try:
        buyer_id = request.current_user['user_id']
        
        # 查询所有已完成订单
        orders = db_instance.execute_query(
            '''SELECT o.order_id, o.buyer_id, o.seller_id, o.total_amount, 
                      o.status, o.created_at,
                      seller.username as seller_name
               FROM Orders o
               LEFT JOIN Users seller ON o.seller_id = seller.user_id
               WHERE o.buyer_id = ? AND o.status = 'completed'
               ORDER BY o. created_at DESC''',
            (buyer_id,)
        )
        
        # 为每个订单查询商品信息和评价状态
        to_comment_orders = []
        
        for order in orders:
            # 查询订单商品
            items = db_instance.execute_query(
                '''SELECT oi. *, p.title as product_title, p.product_id
                   FROM OrderItems oi
                   LEFT JOIN Products p ON oi.product_id = p.product_id
                   WHERE oi.order_id = ? ''',
                (order['order_id'],)
            )
            
            if items:
                order['product_title'] = items[0]['product_title']
                order['product_id'] = items[0]['product_id']
            else:
                order['product_title'] = '未知商品'
                order['product_id'] = None
            
            # 检查是否已评价
            comments = db_instance.execute_query(
                'SELECT comment_id FROM Comments WHERE order_id = ? ',
                (order['order_id'],)
            )
            
            # 如果未评价，添加到列表
            if not comments:  
                to_comment_orders.append(order)
        
        return jsonify({
            'success': True,
            'orders': to_comment_orders
        })
        
    except Exception as e:
        print(f"❌ 获取待评价订单错误: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'message': str(e)}), 500

    
@comments_bp.route('/buyer/<int:buyer_id>', methods=['GET'])
def get_buyer_comments(buyer_id):
    """
    获取买家发出的所有评价
    """
    try:
        comments = db_instance.execute_query(
            '''SELECT 
                c.*,
                o.order_id,
                seller.username as seller_name,
                p.title as product_title
               FROM Comments c
               LEFT JOIN Orders o ON c.order_id = o.order_id
               LEFT JOIN Users seller ON o.seller_id = seller.user_id
               LEFT JOIN OrderItems oi ON o.order_id = oi.order_id
               LEFT JOIN Products p ON oi.product_id = p. product_id
               WHERE o.buyer_id = ? 
               ORDER BY c.created_at DESC''',
            (buyer_id,)
        )
        
        return jsonify({
            'success':  True,
            'comments': comments
        })
        
    except Exception as e:  
        print(f"❌ 获取买家评价错误: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500


@comments_bp.route('/', methods=['GET'])
def get_all_comments():
    """
    获取所有评价（管理员用）
    """
    try:  
        # 查询基础评价数据
        comments = db_instance.execute_query(
            '''SELECT 
                comment_id,
                order_id,
                rating,
                content,
                created_at
               FROM Comments
               ORDER BY created_at DESC'''
        )
        
        # 为每条评价补充详细信息
        for comment in comments: 
            # 获取订单信息
            order = db_instance.execute_query(
                'SELECT buyer_id, seller_id FROM Orders WHERE order_id = ? ',
                (comment['order_id'],)
            )
            
            if order:
                order_data = order[0]
                
                # 获取买家信息
                buyer = db_instance.execute_query(
                    'SELECT username FROM Users WHERE user_id = ?',
                    (order_data['buyer_id'],)
                )
                comment['buyer_name'] = buyer[0]['username'] if buyer else '未知买家'
                
                # 获取卖家信息
                seller = db_instance.execute_query(
                    'SELECT username FROM Users WHERE user_id = ?',
                    (order_data['seller_id'],)
                )
                comment['seller_name'] = seller[0]['username'] if seller else '未知卖家'
                
                # 获取商品信息
                product = db_instance.execute_query(
                    '''SELECT p.title 
                       FROM OrderItems oi
                       LEFT JOIN Products p ON oi.product_id = p. product_id
                       WHERE oi.order_id = ?  
                       LIMIT 1''',
                    (comment['order_id'],)
                )
                comment['product_title'] = product[0]['title'] if product else '未知商品'
            else:
                comment['buyer_name'] = '订单不存在'
                comment['seller_name'] = '订单不存在'
                comment['product_title'] = '订单不存在'
        
        return jsonify({
            'success': True,
            'comments': comments
        })
        
    except Exception as e:
        print(f"❌ 获取评价列表错误: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'message': str(e)}), 500

    
@comments_bp.route('/admin/delete/<int:comment_id>', methods=['DELETE'])
@token_required
def admin_delete_comment(comment_id):
    """
    管理员删除评价
    """
    try:
        # 检查管理员权限
        if request.current_user['role'] != 'admin':  
            return jsonify({'success': False, 'message': '权限不足'}), 403
        
        # 检查评价是否存在
        comments = db_instance.execute_query(
            'SELECT * FROM Comments WHERE comment_id = ?',
            (comment_id,)
        )
        
        if not comments: 
            return jsonify({'success':  False, 'message': '评价不存在'}), 404
        
        # 删除评价
        db_instance. execute_update(
            'DELETE FROM Comments WHERE comment_id = ? ',
            (comment_id,)
        )
        
        # 记录日志
        db_instance.execute_update(
            'INSERT INTO SystemLogs (user_id, action, description) VALUES (?, ?, ?)',
            (request.current_user['user_id'], 'DELETE_COMMENT', f'管理员删除评价 {comment_id}')
        )
        
        return jsonify({
            'success': True,
            'message': '评价已删除'
        })
        
    except Exception as e:
        print(f"❌ 删除评价错误: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'success':  False, 'message': str(e)}), 500