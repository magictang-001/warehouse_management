from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from models import User, Product, Transaction, db
from app.forms import ProductForm, TransactionForm
from datetime import datetime

warehouse_bp = Blueprint('warehouse', __name__, url_prefix='/warehouse')

def warehouse_required(f):
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role not in ['admin', 'warehouse']:
            flash('您没有权限访问此页面。', 'danger')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    decorated_function.__name__ = f.__name__
    return decorated_function

@warehouse_bp.route('/dashboard')
@login_required
@warehouse_required
def dashboard():
    stats = {
        'total_products': Product.query.count(),
        'low_stock_count': Product.query.filter(Product.quantity <= Product.min_stock).count(),
        'recent_transactions': Transaction.query.order_by(Transaction.created_at.desc()).limit(5).all(),
        'today_transactions': Transaction.query.filter(db.func.date(Transaction.created_at) == db.func.date(datetime.utcnow())).count()
    }
    return render_template('warehouse/dashboard.html', stats=stats)

@warehouse_bp.route('/inventory')
@login_required
@warehouse_required
def inventory():
    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '', type=str)
    
    query = Product.query
    
    if search:
        query = query.filter(Product.name.contains(search) | Product.sku.contains(search))
    
    products = query.paginate(page=page, per_page=10, error_out=False)
    
    return render_template('warehouse/inventory.html', products=products, search=search)

@warehouse_bp.route('/product/add', methods=['GET', 'POST'])
@login_required
@warehouse_required
def add_product():
    form = ProductForm()
    if form.validate_on_submit():
        product = Product(
            name=form.name.data,
            sku=form.sku.data,
            description=form.description.data,
            price=form.price.data,
            quantity=form.quantity.data,
            min_stock=form.min_stock.data
        )
        try:
            db.session.add(product)
            db.session.commit()
            flash('产品添加成功！', 'success')
            return redirect(url_for('warehouse.inventory'))
        except Exception as e:
            db.session.rollback()
            flash('添加产品时出错，请重试。', 'danger')
    
    return render_template('warehouse/product_form.html', form=form, title='添加产品')

@warehouse_bp.route('/product/edit/<int:product_id>', methods=['GET', 'POST'])
@login_required
@warehouse_required
def edit_product(product_id):
    product = Product.query.get_or_404(product_id)
    form = ProductForm(product_id=product_id)
    
    if form.validate_on_submit():
        product.name = form.name.data
        product.sku = form.sku.data
        product.description = form.description.data
        product.price = form.price.data
        product.quantity = form.quantity.data
        product.min_stock = form.min_stock.data
        
        try:
            db.session.commit()
            flash('产品更新成功！', 'success')
            return redirect(url_for('warehouse.inventory'))
        except Exception as e:
            db.session.rollback()
            flash('更新产品时出错，请重试。', 'danger')
    elif request.method == 'GET':
        form.name.data = product.name
        form.sku.data = product.sku
        form.description.data = product.description
        form.price.data = product.price
        form.quantity.data = product.quantity
        form.min_stock.data = product.min_stock
    
    return render_template('warehouse/product_form.html', form=form, title='编辑产品')

@warehouse_bp.route('/transaction', methods=['GET', 'POST'])
@login_required
@warehouse_required
def transaction():
    product_id = request.args.get('product_id', type=int)
    product = Product.query.get_or_404(product_id) if product_id else None
    
    form = TransactionForm()
    if form.validate_on_submit():
        selected_product_id = request.form.get('product_id', type=int)
        if not selected_product_id:
            flash('请选择一个产品。', 'danger')
            return redirect(url_for('warehouse.inventory'))
            
        target_product = Product.query.get_or_404(selected_product_id)
        qty = form.quantity.data
        op_type = form.type.data
        
        # Check stock for outbound/damage
        if op_type in ['outbound', 'damage'] and target_product.quantity < qty:
            flash(f'库存不足！当前库存: {target_product.quantity}', 'danger')
            return render_template('warehouse/transaction_form.html', form=form, product=target_product)
            
        # Update stock
        if op_type in ['inbound', 'return']:
            target_product.quantity += qty
        else:
            target_product.quantity -= qty
            
        # Create transaction record
        new_transaction = Transaction(
            product_id=target_product.id,
            user_id=current_user.id,
            type=op_type,
            quantity=qty,
            remark=form.remark.data
        )
        
        try:
            db.session.add(new_transaction)
            db.session.commit()
            flash('操作执行成功！', 'success')
            return redirect(url_for('warehouse.inventory'))
        except Exception as e:
            db.session.rollback()
            flash('执行操作时出错，请重试。', 'danger')
            
    return render_template('warehouse/transaction_form.html', form=form, product=product)

@warehouse_bp.route('/history')
@login_required
@warehouse_required
def history():
    page = request.args.get('page', 1, type=int)
    transactions = Transaction.query.order_by(Transaction.created_at.desc()).paginate(page=page, per_page=15, error_out=False)
    return render_template('warehouse/history.html', transactions=transactions)

@warehouse_bp.route('/alerts')
@login_required
@warehouse_required
def alerts():
    # Inventory Alert: quantity <= min_stock
    alert_products = Product.query.filter(Product.quantity <= Product.min_stock).all()
    return render_template('warehouse/alerts.html', products=alert_products)
