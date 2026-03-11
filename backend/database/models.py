# backend/database/models.py
"""
数据库表结构定义
共10个表，满足大作业要求
"""

# 表结构SQL定义
TABLE_SCHEMAS = {
    'Users': '''
        CREATE TABLE IF NOT EXISTS Users (
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT DEFAULT 'student' CHECK(role IN ('student', 'admin')),
            credit_score INTEGER DEFAULT 100 CHECK(credit_score BETWEEN 0 AND 100),
            avatar_url TEXT,
            phone TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''',
    
    'ProductCategories': '''
        CREATE TABLE IF NOT EXISTS ProductCategories (
            category_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            description TEXT,
            icon TEXT,
            parent_id INTEGER,
            sort_order INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (parent_id) REFERENCES ProductCategories(category_id)
        )
    ''',
    
    'Products': '''
        CREATE TABLE IF NOT EXISTS Products (
            product_id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT,
            price REAL NOT NULL CHECK(price >= 0),
            original_price REAL,
            category_id INTEGER,
            seller_id INTEGER NOT NULL,
            status TEXT DEFAULT 'available' CHECK(status IN ('available', 'reserved', 'sold', 'hidden')),
            view_count INTEGER DEFAULT 0,
            like_count INTEGER DEFAULT 0,
            is_recommended INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (category_id) REFERENCES ProductCategories(category_id),
            FOREIGN KEY (seller_id) REFERENCES Users(user_id)
        )
    ''',
    
    'ProductImages': '''
        CREATE TABLE IF NOT EXISTS ProductImages (
            image_id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER NOT NULL,
            image_url TEXT NOT NULL,
            is_main INTEGER DEFAULT 0,
            sort_order INTEGER DEFAULT 0,
            uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (product_id) REFERENCES Products(product_id) ON DELETE CASCADE
        )
    ''',
    
    'Orders': '''
        CREATE TABLE IF NOT EXISTS Orders (
            order_id TEXT PRIMARY KEY,
            buyer_id INTEGER NOT NULL,
            seller_id INTEGER NOT NULL,
            total_amount REAL NOT NULL CHECK(total_amount >= 0),
            status TEXT DEFAULT 'pending' CHECK(status IN ('pending', 'paid', 'shipped', 'completed', 'cancelled')),
            shipping_address TEXT,
            contact_phone TEXT,
            note TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            completed_at TIMESTAMP,
            FOREIGN KEY (buyer_id) REFERENCES Users(user_id),
            FOREIGN KEY (seller_id) REFERENCES Users(user_id)
        )
    ''',
    
    'OrderItems':  '''
        CREATE TABLE IF NOT EXISTS OrderItems (
            item_id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id TEXT NOT NULL,
            product_id INTEGER NOT NULL,
            quantity INTEGER DEFAULT 1 CHECK(quantity > 0),
            unit_price REAL NOT NULL CHECK(unit_price >= 0),
            subtotal REAL NOT NULL CHECK(subtotal >= 0),
            FOREIGN KEY (order_id) REFERENCES Orders(order_id) ON DELETE CASCADE,
            FOREIGN KEY (product_id) REFERENCES Products(product_id)
        )
    ''',
    
    'Comments': '''
        CREATE TABLE IF NOT EXISTS Comments (
            comment_id INTEGER PRIMARY KEY AUTOINCREMENT,
            seller_id INTEGER NOT NULL,
            buyer_id INTEGER NOT NULL,
            order_id TEXT NOT NULL UNIQUE,
            product_id INTEGER NOT NULL,
            rating INTEGER CHECK(rating BETWEEN 1 AND 5),
            content TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (seller_id) REFERENCES Users(user_id),
            FOREIGN KEY (buyer_id) REFERENCES Users(user_id),
            FOREIGN KEY (order_id) REFERENCES Orders(order_id),
            FOREIGN KEY (product_id) REFERENCES Products(product_id)
        )
    ''',
    
    'Favorites': '''
        CREATE TABLE IF NOT EXISTS Favorites (
            favorite_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(user_id, product_id),
            FOREIGN KEY (user_id) REFERENCES Users(user_id),
            FOREIGN KEY (product_id) REFERENCES Products(product_id) ON DELETE CASCADE
        )
    ''',
    
    'Messages': '''
        CREATE TABLE IF NOT EXISTS Messages (
            message_id INTEGER PRIMARY KEY AUTOINCREMENT,
            sender_id INTEGER NOT NULL,
            receiver_id INTEGER NOT NULL,
            content TEXT NOT NULL,
            is_read INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (sender_id) REFERENCES Users(user_id),
            FOREIGN KEY (receiver_id) REFERENCES Users(user_id)
        )
    ''',
    
    'SystemLogs': '''
        CREATE TABLE IF NOT EXISTS SystemLogs (
            log_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            action TEXT NOT NULL,
            description TEXT,
            ip_address TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES Users(user_id)
        )
    ''',
    
    'Configurations': '''
        CREATE TABLE IF NOT EXISTS Configurations (
            config_id INTEGER PRIMARY KEY AUTOINCREMENT,
            config_key TEXT UNIQUE NOT NULL,
            config_value TEXT,
            description TEXT,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    '''
}

# 索引定义
INDEXES = [
    'CREATE INDEX IF NOT EXISTS idx_users_username ON Users(username)',
    'CREATE INDEX IF NOT EXISTS idx_users_email ON Users(email)',
    'CREATE INDEX IF NOT EXISTS idx_products_seller ON Products(seller_id)',
    'CREATE INDEX IF NOT EXISTS idx_products_category ON Products(category_id)',
    'CREATE INDEX IF NOT EXISTS idx_products_status ON Products(status)',
    'CREATE INDEX IF NOT EXISTS idx_orders_buyer ON Orders(buyer_id)',
    'CREATE INDEX IF NOT EXISTS idx_orders_seller ON Orders(seller_id)',
    'CREATE INDEX IF NOT EXISTS idx_comments_seller ON Comments(seller_id)', 
    'CREATE INDEX IF NOT EXISTS idx_comments_buyer ON Comments(buyer_id)',        
    'CREATE INDEX IF NOT EXISTS idx_comments_order ON Comments(order_id)',        
    'CREATE INDEX IF NOT EXISTS idx_comments_product ON Comments(product_id)',
    'CREATE INDEX IF NOT EXISTS idx_messages_receiver ON Messages(receiver_id)',
]