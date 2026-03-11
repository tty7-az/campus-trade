# backend/database/init_data.py
"""
初始化示例数据
"""

# 用户数据
USERS = [
    ('admin', 'admin@campus. com', 'admin123', 'admin', 100, None, None),
    ('zhangsan', 'zhangsan@campus.com', 'pass123', 'student', 95, None, '13800138001'),
    ('lisi', 'lisi@campus.com', 'pass123', 'student', 98, None, '13800138002'),
    ('wangwu', 'wangwu@campus.com', 'pass123', 'student', 85, None, '13800138003'),
    ('zhaoliu', 'zhaoliu@campus.com', 'pass123', 'student', 92, None, '13800138004'),
]

# 商品分类数据
CATEGORIES = [
    ('书籍教材', '各类教科书、参考书、考试资料', '📚', None, 1),
    ('电子产品', '手机、电脑、耳机等数码产品', '💻', None, 2),
    ('生活用品', '日用品、化妆品、衣物鞋帽', '🏠', None, 3),
    ('交通出行', '自行车、电动车、滑板车', '🚲', None, 4),
    ('体育器材', '运动装备、健身器材', '⚽', None, 5),
    ('其他', '其他类别商品', '📦', None, 6),
]

# 商品数据
PRODUCTS = [
    ('高等数学教材（上册）', '同济大学第七版，9成新，无笔记', 25.00, 45.00, 1, 2, 'available', 0, 0, 0),
    ('Java核心技术卷I', '机械工业出版社，原书第11版', 35.00, 80.00, 1, 2, 'available', 0, 0, 1),
    ('iPhone 13 Pro 128GB', '国行黑色，95成新，配件齐全', 4200.00, 7999.00, 2, 3, 'available', 0, 0, 1),
    ('小米电动滑板车Pro', '续航30km，9成新', 800.00, 1999.00, 4, 3, 'available', 0, 0, 0),
    ('Nike Air Force 1', '白色42码，8成新', 350.00, 799.00, 3, 4, 'available', 0, 0, 0),
    ('考研英语词汇5500', '2024最新版，全新未拆封', 40.00, 58.00, 1, 2, 'available', 0, 0, 0),
    ('MacBook Pro 2020 M1', 'M1芯片 8+256GB，99成新', 5500.00, 9999.00, 2, 3, 'available', 0, 0, 1),
    ('线性代数辅导讲义', '李永乐考研数学，全新', 20.00, 36.00, 1, 4, 'available', 0, 0, 0),
    ('索尼WH-1000XM4', '降噪蓝牙耳机，95成新', 1200.00, 2499.00, 2, 5, 'available', 0, 0, 1),
    ('斯伯丁篮球', '7号球，正品，8成新', 150.00, 299.00, 5, 4, 'available', 0, 0, 0),
]

# 系统配置数据
CONFIGS = [
    ('site_name', '校园二手交易平台', '网站名称'),
    ('site_description', '绿色循环·资源共享·诚信交易', '网站描述'),
    ('commission_rate', '0.05', '平台佣金率'),
    ('user_register_enabled', 'true', '是否允许用户注册'),
    ('max_product_images', '9', '商品最大图片数'),
    ('min_credit_score', '60', '最低信用分要求'),
]

def get_init_data():
    """获取所有初始化数据"""
    return {
        'users':  USERS,
        'categories':  CATEGORIES,
        'products':  PRODUCTS,
        'configs':  CONFIGS,
    }