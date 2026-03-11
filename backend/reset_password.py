# backend/reset_password.py
from database.db_manager import db_instance
from utils.auth_helpers import AuthHelper

# 重置 admin 的密码为 admin123
username = 'admin'
new_password = 'admin123'

hashed = AuthHelper.hash_password(new_password)

db_instance.execute_update(
    'UPDATE Users SET password = ? WHERE username = ?',
    (hashed, username)
)

print(f"✅ 用户 {username} 的密码已重置为:  {new_password}")