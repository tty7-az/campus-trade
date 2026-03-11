# backend/api/messages.py
from flask import Blueprint, jsonify
from database.db_manager import db_instance

messages_bp = Blueprint('messages', __name__)

@messages_bp.route('/', methods=['GET'])
def get_messages():
    """获取消息列表"""
    try: 
        query = '''
            SELECT m.*, 
                   s.username as sender_name, 
                   r.username as receiver_name
            FROM Messages m
            JOIN Users s ON m.sender_id = s.user_id
            JOIN Users r ON m.receiver_id = r.user_id
            ORDER BY m.created_at DESC
            LIMIT 100
        '''
        messages = db_instance.execute_query(query)
        
        return jsonify({
            'success': True,
            'messages': messages,
            'count': len(messages)
        })
    
    except Exception as e:
        return jsonify({'success': False, 'message':  str(e)}), 500