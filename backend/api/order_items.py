# backend/api/order_items.py
from flask import Blueprint, jsonify, request
from database.db_manager import db_instance
from utils.auth_helpers import token_required

order_items_bp = Blueprint('order_items', __name__)

@order_items_bp.route('/', methods=['GET'])
@token_required
def get_all_order_items():
    """
    获取所有订单项（管理员）
    """
    try: 
        # 检查管理员权限
        if request. current_user['role'] != 'admin':
            return jsonify({'success': False, 'message': '权限不足'}), 403
        
        order_items = db_instance.execute_query(
            '''SELECT 
                oi.*,
                o.buyer_id,
                o.seller_id,
                o.status as order_status,
                p.title as product_title,
                buyer. username as buyer_name,
                seller.username as seller_name
               FROM OrderItems oi
               LEFT JOIN Orders o ON oi. order_id = o.order_id
               LEFT JOIN Products p ON oi.product_id = p.product_id
               LEFT JOIN Users buyer ON o.buyer_id = buyer.user_id
               LEFT JOIN Users seller ON o. seller_id = seller.user_id
               ORDER BY oi. order_id DESC'''
        )
        
        return jsonify({
            'success':  True,
            'order_items': order_items
        })
        
    except Exception as e: 
        print(f"获取订单项列表错误:  {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'message': str(e)}), 500