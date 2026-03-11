# backend/api/configurations.py
from flask import Blueprint, jsonify, request
from database.db_manager import db_instance
from utils.auth_helpers import token_required

config_bp = Blueprint('configurations', __name__)

@config_bp.route('/', methods=['GET'])
@token_required
def get_configurations():
    """
    查询系统配置表（仅管理员可见）
    """
    try:
        # 检查是否为管理员
        if request.current_user['role'] != 'admin':
            return jsonify({'success': False, 'message': '权限不足'}), 403
        
        # 查询所有系统配置
        configurations = db_instance.execute_query(
            '''
            SELECT config_id, config_key, config_value, description, updated_at
            FROM Configurations
            ORDER BY updated_at DESC
            '''
        )
        
        return jsonify({
            'success': True,
            'configurations': configurations
        }), 200
    
    except Exception as e:
        print(f"❌ 查询系统配置错误: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'message': str(e)}), 500


@config_bp.route('/<string:config_key>', methods=['PUT'])
@token_required
def update_configuration(config_key):
    """
    更新系统配置（仅管理员可用）
    """
    try:
        # 检查是否为管理员
        if request.current_user['role'] != 'admin':
            return jsonify({'success': False, 'message': '权限不足'}), 403
        
        # 获取请求数据
        data = request.get_json()
        if not data or 'config_value' not in data:
            return jsonify({'success': False, 'message': '缺少配置值'}), 400
        
        # 更新配置
        rows = db_instance.execute_update(
            '''
            UPDATE Configurations
            SET config_value = ?, updated_at = CURRENT_TIMESTAMP
            WHERE config_key = ?
            ''',
            (data['config_value'], config_key)
        )
        
        if rows == 0:
            return jsonify({'success': False, 'message': '配置项不存在'}), 404
        
        return jsonify({'success': True, 'message': '配置已更新'}), 200
    
    except Exception as e:
        print(f"❌ 更新配置错误: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'message': str(e)}), 500


@config_bp.route('/<string:config_key>', methods=['GET'])
@token_required
def get_configuration(config_key):
    """
    查询单个系统配置项（仅管理员可见）
    """
    try:
        # 检查是否为管理员
        if request.current_user['role'] != 'admin':
            return jsonify({'success': False, 'message': '权限不足'}), 403
        
        # 查询配置
        configuration = db_instance.execute_query(
            '''
            SELECT config_key, config_value, description, updated_at
            FROM Configurations
            WHERE config_key = ?
            ''',
            (config_key,)
        )
        
        if not configuration:
            return jsonify({'success': False, 'message': '配置项不存在'}), 404
        
        return jsonify({
            'success': True,
            'configuration': configuration[0]
        }), 200
    
    except Exception as e:
        print(f"❌ 查询配置错误: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'message': str(e)}), 500