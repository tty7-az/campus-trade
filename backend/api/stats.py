# backend/api/stats.py
from flask import Blueprint, jsonify
from database.db_manager import db_instance

stats_bp = Blueprint('stats', __name__)

@stats_bp.route('/', methods=['GET'])
def get_stats():
    """获取统计信息"""
    try:
        # 用户统计
        user_count = db_instance.execute_query("SELECT COUNT(*) as count FROM Users")[0]['count']
        
        # 商品统计
        product_count = db_instance.execute_query("SELECT COUNT(*) as count FROM Products")[0]['count']
        available_count = db_instance.execute_query(
            "SELECT COUNT(*) as count FROM Products WHERE status = 'available'"
        )[0]['count']
        sold_count = db_instance.execute_query(
            "SELECT COUNT(*) as count FROM Products WHERE status = 'sold'"
        )[0]['count']
        
        # 订单统计
        order_count = db_instance.execute_query("SELECT COUNT(*) as count FROM Orders")[0]['count']
        completed_orders = db_instance.execute_query(
            "SELECT COUNT(*) as count FROM Orders WHERE status = 'completed'"
        )[0]['count']
        
        # 交易金额统计
        total_amount_result = db_instance.execute_query(
            "SELECT SUM(total_amount) as total FROM Orders WHERE status = 'completed'"
        )
        total_amount = total_amount_result[0]['total'] if total_amount_result[0]['total'] else 0
        
        # 评论统计
        comment_count = db_instance.execute_query("SELECT COUNT(*) as count FROM Comments")[0]['count']
        
        # 收藏统计
        favorite_count = db_instance.execute_query("SELECT COUNT(*) as count FROM Favorites")[0]['count']
        
        # 消息统计
        message_count = db_instance.execute_query("SELECT COUNT(*) as count FROM Messages")[0]['count']
        
        # 表统计
        table_info = db_instance.get_table_info()
        
        return jsonify({
            'success': True,
            'stats': {
                'user_count': user_count,
                'product_count': product_count,
                'available_product_count': available_count,
                'sold_product_count':  sold_count,
                'order_count': order_count,
                'completed_order_count':  completed_orders,
                'total_transaction_amount': float(total_amount),
                'comment_count': comment_count,
                'favorite_count': favorite_count,
                'message_count': message_count,
                'table_count': table_info['total_tables'],
                'total_records': table_info['total_records']
            }
        })
    
    except Exception as e: 
        return jsonify({'success':  False, 'message': str(e)}), 500

@stats_bp.route('/database', methods=['GET'])
def get_database_info():
    """获取数据库详细信息"""
    try: 
        info = db_instance.get_table_info()
        
        return jsonify({
            'success': True,
            'database':  'campus_trade. db',
            'total_tables': info['total_tables'],
            'total_records':  info['total_records'],
            'tables': info['tables']
        })
    
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500