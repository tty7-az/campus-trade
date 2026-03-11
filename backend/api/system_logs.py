# backend/api/system_logs.py
from flask import Blueprint, jsonify, request
from database. db_manager import db_instance
from utils.auth_helpers import token_required

system_logs_bp = Blueprint('system_logs', __name__)

@system_logs_bp.route('/', methods=['GET'])
@token_required
def get_all_logs():
    """
    获取所有系统日志（管理员）
    """
    try: 
        # 检查管理员权限
        if request.current_user['role'] != 'admin':
            return jsonify({'success': False, 'message':  '权限不足'}), 403
        
        # 支持分页
        page = request.args.get('page', 1, type=int)
        per_page = request.args. get('per_page', 100, type=int)
        offset = (page - 1) * per_page
        
        logs = db_instance.execute_query(
            '''SELECT 
                sl.*,
                u.username
               FROM SystemLogs sl
               LEFT JOIN Users u ON sl. user_id = u.user_id
               ORDER BY sl.created_at DESC
               LIMIT ?  OFFSET ?''',
            (per_page, offset)
        )
        
        # 获取总数
        total = db_instance.execute_query(
            'SELECT COUNT(*) as count FROM SystemLogs'
        )
        
        return jsonify({
            'success': True,
            'logs': logs,
            'total': total[0]['count'] if total else 0,
            'page': page,
            'per_page': per_page
        })
        
    except Exception as e:
        print(f"获取系统日志错误: {e}")
        import traceback
        traceback. print_exc()
        return jsonify({'success': False, 'message': str(e)}), 500