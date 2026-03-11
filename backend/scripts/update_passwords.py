# backend/scripts/update_passwords. py
import sys
import os

# 添加父目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os. path.abspath(__file__))))

from database. db_manager import db_instance
from utils.auth_helpers import AuthHelper

def update_all_passwords():
    """将所有用户的明文密码加密"""
    
    # 获取所有用户
    users = db_instance.execute_query("SELECT user_id, username, password FROM Users")
    
    print(f"找到 {len(users)} 个用户")
    
    for user in users:
        user_id = user['user_id']
        username = user['username']
        old_password = user['password']
        
        # 检查是否已经是加密密码（bcrypt 密码以 $2b$ 开头）
        if old_password.startswith('$2b$'):
            print(f"✓ {username} 的密码已加密，跳过")
            continue
        
        # 加密密码
        hashed_password = AuthHelper.hash_password(old_password)
        
        # 更新数据库
        db_instance. execute_update(
            "UPDATE Users SET password = ? WHERE user_id = ?",
            (hashed_password, user_id)
        )
        
        print(f"✓ 已更新 {username} 的密码:  {old_password} -> [加密]")
    
    print("\n✅ 所有密码已更新完成！")

if __name__ == '__main__':
    update_all_passwords()