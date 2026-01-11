from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from models import User, db
from app.forms import UserForm, EditUserForm

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')

def admin_required(f):
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'admin':
            flash('您没有权限访问此页面。', 'danger')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    decorated_function.__name__ = f.__name__
    return decorated_function

@admin_bp.route('/dashboard')
@login_required
@admin_required
def dashboard():
    stats = {
        'total_users': User.query.count(),
        'admin_users': User.query.filter_by(role='admin').count(),
        'warehouse_users': User.query.filter_by(role='warehouse').count(),
        'carrier_users': User.query.filter_by(role='carrier').count(),
        'active_users': User.query.filter_by(is_active=True).count()
    }
    return render_template('admin/dashboard.html', stats=stats)

@admin_bp.route('/users')
@login_required
@admin_required
def users():
    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '', type=str)
    role_filter = request.args.get('role', '', type=str)
    
    query = User.query
    
    if search:
        query = query.filter(User.username.contains(search) | User.email.contains(search))
    
    if role_filter:
        query = query.filter_by(role=role_filter)
    
    users = query.paginate(page=page, per_page=10, error_out=False)
    
    return render_template('admin/users.html', users=users, search=search, role_filter=role_filter)

@admin_bp.route('/users/add', methods=['GET', 'POST'])
@login_required
@admin_required
def add_user():
    form = UserForm()
    if form.validate_on_submit():
        user = User(
            username=form.username.data,
            email=form.email.data,
            role=form.role.data,
            full_name=form.full_name.data,
            phone=form.phone.data,
            address=form.address.data,
            is_active=form.is_active.data
        )
        user.set_password(form.password.data)
        
        try:
            db.session.add(user)
            db.session.commit()
            flash('用户添加成功！', 'success')
            return redirect(url_for('admin.users'))
        except Exception as e:
            db.session.rollback()
            flash('添加用户时出错，请重试。', 'danger')
    
    return render_template('admin/user_form.html', form=form, title='添加用户')

@admin_bp.route('/users/edit/<int:user_id>', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_user(user_id):
    user = User.query.get_or_404(user_id)
    form = EditUserForm(user_id=user_id)
    
    if form.validate_on_submit():
        user.username = form.username.data
        user.email = form.email.data
        user.role = form.role.data
        user.full_name = form.full_name.data
        user.phone = form.phone.data
        user.address = form.address.data
        user.is_active = form.is_active.data
        
        if form.password.data:
            user.set_password(form.password.data)
        
        try:
            db.session.commit()
            flash('用户更新成功！', 'success')
            return redirect(url_for('admin.users'))
        except Exception as e:
            db.session.rollback()
            flash('更新用户时出错，请重试。', 'danger')
    elif request.method == 'GET':
        form.username.data = user.username
        form.email.data = user.email
        form.role.data = user.role
        form.full_name.data = user.full_name
        form.phone.data = user.phone
        form.address.data = user.address
        form.is_active.data = user.is_active
    
    return render_template('admin/user_form.html', form=form, title='编辑用户')

@admin_bp.route('/users/delete/<int:user_id>', methods=['POST'])
@login_required
@admin_required
def delete_user(user_id):
    user = User.query.get_or_404(user_id)
    
    if user.id == current_user.id:
        return jsonify({'success': False, 'message': '您不能删除自己的账户。'})
    
    try:
        db.session.delete(user)
        db.session.commit()
        return jsonify({'success': True, 'message': '用户删除成功！'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': '删除用户时出错，请重试。'})

@admin_bp.route('/users/toggle/<int:user_id>', methods=['POST'])
@login_required
@admin_required
def toggle_user(user_id):
    user = User.query.get_or_404(user_id)
    
    if user.id == current_user.id:
        return jsonify({'success': False, 'message': '您不能更改自己的账户状态。'})
    
    try:
        user.is_active = not user.is_active
        db.session.commit()
        return jsonify({
            'success': True, 
            'message': f'用户已{"激活" if user.is_active else "禁用"}。',
            'is_active': user.is_active
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': '操作失败，请重试。'})