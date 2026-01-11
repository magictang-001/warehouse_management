from app import create_app, db
from models import User
import os

def init_database():
    app = create_app('development')
    
    with app.app_context():
        # Create all tables
        db.create_all()
        
        # Create default admin user if not exists
        admin = User.query.filter_by(username='admin').first()
        if not admin:
            admin = User(
                username='admin',
                email='admin@warehouse.com',
                role='admin',
                full_name='系统管理员',
                is_active=True
            )
            admin.set_password('admin123')
            db.session.add(admin)
            db.session.commit()
            print('默认管理员账户已创建：')
            print('用户名：admin')
            print('密码：admin123')
        else:
            print('管理员账户已存在。')
        
        print('数据库初始化完成！')

if __name__ == '__main__':
    init_database()