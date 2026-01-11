import os
from app import create_app, db
from models import User
from dotenv import load_dotenv

load_dotenv()

app = create_app(os.getenv('FLASK_CONFIG', 'development'))

@app.before_request
def create_tables():
    # Only run once when the first request comes in
    if not hasattr(app, '_db_initialized'):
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
        
        app._db_initialized = True

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)