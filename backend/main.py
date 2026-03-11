from flask import Flask, jsonify
from flask_cors import CORS
from config import Config
import os

# 导入所有API蓝图
from api.auth import auth_bp
from api.products import products_bp
from api.users import users_bp
from api.orders import orders_bp
from api.categories import categories_bp
from api.stats import stats_bp
from api.comments import comments_bp
from api.favorites import favorites_bp  
from api.messages import messages_bp   
from api.order_items import order_items_bp
from api.system_logs import system_logs_bp
from api.configurations import config_bp   

def create_app():
    """创建Flask应用"""
    app = Flask(__name__)
    
    # 加载配置
    app.config.from_object(Config)
    Config.init_app()
    
    # 启用跨域
    CORS(app, 
        resources={
            r"/api/*": {
                "origins": "*",  # 允许所有来源
                "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
                "allow_headers": ["Content-Type", "Authorization"],
                "supports_credentials": True
            }
        })
    
    # 注册所有蓝图
    blueprints = [
        (auth_bp, 'auth'),
        (categories_bp, 'categories'),
        (comments_bp, 'comments'),
        (config_bp, 'configurations'), 
        (favorites_bp, 'favorites'),
        (messages_bp, 'messages'),
        (order_items_bp, 'order-items'),      
        (orders_bp, 'orders'),
        (products_bp, 'products'),
        (stats_bp, 'stats'),
        (system_logs_bp, 'system-logs'),      
        (users_bp, 'users'),
    ]
    
    for blueprint, name in blueprints:
        app.register_blueprint(blueprint, url_prefix=f'{Config.API_PREFIX}/{name}')
    
    # 根路由
    @app.route('/')
    def index():
        return jsonify({
            'message': '校园二手交易平台 API',
            'version': '2.0',
            'status': 'running',
            'endpoints': {
                'auth': f'{Config.API_PREFIX}/auth',
                'products': f'{Config.API_PREFIX}/products',
                'users': f'{Config.API_PREFIX}/users',
                'orders': f'{Config.API_PREFIX}/orders',
                'categories': f'{Config.API_PREFIX}/categories',
                'stats': f'{Config.API_PREFIX}/stats',
                'comments': f'{Config.API_PREFIX}/comments',
                'favorites': f'{Config.API_PREFIX}/favorites',
                'messages': f'{Config.API_PREFIX}/messages',
                'order-items': f'{Config.API_PREFIX}/order-items',     
                'system-logs': f'{Config.API_PREFIX}/system-logs',
                'configurations': f'{Config.API_PREFIX}/configurations',  # 配置表接口
            },
            'documentation': f'http://localhost:{Config.PORT}/'
        })
    
    # 健康检查
    @app.route('/health')
    def health():
        from database.db_manager import db_instance
        
        try:
            # 测试数据库连接
            db_instance.execute_query('SELECT 1')
            db_status = 'connected'
        except Exception as e: 
            db_status = f'error: {str(e)}'
        
        return jsonify({
            'status': 'healthy' if db_status == 'connected' else 'unhealthy',
            'database': db_status,
            'version': '2.0'
        })
    
    # API 文档路由
    @app.route('/api')
    def api_docs():
        return jsonify({
            'title': '校园二手交易平台 API 文档',
            'version': '2.0',
            'base_url': f'http://localhost:{Config.PORT}{Config.API_PREFIX}',
            'endpoints': {
                'auth': {
                    'POST /auth/register': '用户注册',
                    'POST /auth/login': '用户登录',
                    'GET /auth/me': '获取当前用户信息',
                    'POST /auth/logout':  '用户登出',
                },
                'products': {
                    'GET /products': '获取商品列表（支持搜索和筛选）',
                    'GET /products/<id>': '获取商品详情',
                    'POST /products': '发布商品（需要登录）',
                    'PUT /products/<id>': '更新商品（需要登录）',
                    'DELETE /products/<id>':  '删除商品（需要登录）',
                    'GET /products/my': '获取我的商品（需要登录）',
                },
                'users': {
                    'GET /users': '获取用户列表（管理员）',
                    'GET /users/<id>': '获取用户详情',
                    'GET /users/seller/<id>': '获取卖家信息（公开）',
                    'PUT /users/profile':  '更新个人资料（需要登录）',
                    'PUT /users/password': '修改密码（需要登录）',
                    'PUT /users/<id>/credit': '修改用户信用分（管理员）',
                },
                'orders': {
                    'GET /orders': '获取订单列表（需要登录）',
                    'POST /orders': '创建订单（需要登录）',
                    'GET /orders/buyer':  '获取我买到的订单（需要登录）',
                    'GET /orders/seller': '获取我卖出的订单（需要登录）',
                    'GET /orders/<id>/detail': '获取订单详情（需要登录）',
                    'PUT /orders/<id>/confirm': '确认收货（需要登录）',
                },
                'categories': {
                    'GET /categories':  '获取商品分类列表',
                    'POST /categories': '创建分类（管理员）',
                    'PUT /categories/<id>': '更新分类（管理员）',
                    'DELETE /categories/<id>':  '删除分类（管理员）',
                },
                'comments': {
                    'GET /comments': '获取所有评价（管理员）',
                    'POST /comments': '创建评价（需要登录）',
                    'GET /comments/seller/<seller_id>': '获取卖家的评价',
                    'GET /comments/check/<order_id>': '检查订单是否已评价',
                    'GET /comments/to-comment':  '获取待评价订单（需要登录）',
                    'DELETE /comments/admin/delete/<id>': '删除评价（管理员）',
                },
                'favorites': {
                    'GET /favorites': '获取收藏列表（需要登录）',
                    'POST /favorites': '添加收藏（需要登录）',
                    'DELETE /favorites/<product_id>': '取消收藏（需要登录）',
                },
                'messages': {
                    'GET /messages': '获取消息列表（需要登录）',
                    'POST /messages': '发送消息（需要登录）',
                },
                'order-items': {
                    'GET /order-items': '获取所有订单项（管理员）',
                },
                'system-logs': {
                    'GET /system-logs': '获取系统日志（管理员）',
                },
                'configurations': {  # 系统配置表相关文档
                    'GET /configurations/': '获取所有系统配置项（管理员）',
                    'GET /configurations/<config_key>': '根据键查询某一项配置（管理员）',
                    'PUT /configurations/<config_key>': '更新配置项（管理员）',
                },
                'stats': {
                    'GET /stats': '获取统计信息',
                    'GET /stats/database': '获取数据库信息',
                }
            }
        })
    
    # 错误处理
    @app.errorhandler(404)
    def not_found(error):
        return jsonify({
            'success': False,
            'message':  '接口不存在',
            'error': 'Not Found'
        }), 404
    
    @app.errorhandler(500)
    def internal_error(error):
        return jsonify({
            'success': False,
            'message': '服务器内部错误',
            'error': str(error)
        }), 500
    
    @app.errorhandler(403)
    def forbidden(error):
        return jsonify({
            'success':  False,
            'message': '权限不足',
            'error': 'Forbidden'
        }), 403
    
    @app.errorhandler(401)
    def unauthorized(error):
        return jsonify({
            'success': False,
            'message': '未授权，请先登录',
            'error': 'Unauthorized'
        }), 401
    
    return app


def print_startup_info():
    """打印启动信息"""
    print("\n" + "=" * 80)
    print("🚀 校园二手交易平台 Backend v2.0")
    print("=" * 80)
    print(f"📊 数据库:  SQLite (11个表)")
    print(f"📡 服务地址: http://localhost:{Config.PORT}")
    print(f"📋 API文档: http://localhost:{Config.PORT}/api")
    print(f"🏥 健康检查: http://localhost:{Config.PORT}/health")
    print("=" * 80)
    print("✅ 服务器已启动，按 Ctrl+C 停止")
    print("=" * 80 + "\n")


if __name__ == '__main__':
    app = create_app()
    
    # 只在重新加载进程时打印启动信息
    if os.environ.get('WERKZEUG_RUN_MAIN') == 'true':
        print_startup_info()
    
    app.run(
        debug=Config.DEBUG,
        host=Config.HOST,
        port=Config.PORT
    )