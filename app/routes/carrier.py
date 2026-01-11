from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from models import db, Product, ShippingOrder, User
from app.forms import ShippingOrderForm
from datetime import datetime

carrier_bp = Blueprint('carrier', __name__, url_prefix='/carrier')

def carrier_required(f):
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role not in ['admin', 'carrier']:
            flash('您没有权限访问此页面。', 'danger')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    decorated_function.__name__ = f.__name__
    return decorated_function

@carrier_bp.route('/dashboard')
@login_required
@carrier_required
def dashboard():
    stats = {
        'my_orders_count': ShippingOrder.query.filter_by(carrier_id=current_user.id).count(),
        'pending_orders': ShippingOrder.query.filter_by(carrier_id=current_user.id, status='pending').count(),
        'shipped_orders': ShippingOrder.query.filter_by(carrier_id=current_user.id, status='shipped').count(),
        'recent_orders': ShippingOrder.query.filter_by(carrier_id=current_user.id).order_by(ShippingOrder.created_at.desc()).limit(5).all()
    }
    return render_template('carrier/dashboard.html', stats=stats)

@carrier_bp.route('/inventory')
@login_required
@carrier_required
def inventory():
    search = request.args.get('search', '')
    query = Product.query
    if search:
        query = query.filter(Product.name.contains(search) | Product.sku.contains(search))
    
    page = request.args.get('page', 1, type=int)
    pagination = query.order_by(Product.name).paginate(page=page, per_page=10)
    products = pagination.items
    return render_template('carrier/inventory.html', products=products, pagination=pagination, search=search)

@carrier_bp.route('/orders')
@login_required
@carrier_required
def orders():
    page = request.args.get('page', 1, type=int)
    pagination = ShippingOrder.query.filter_by(carrier_id=current_user.id).order_by(ShippingOrder.created_at.desc()).paginate(page=page, per_page=10)
    orders = pagination.items
    return render_template('carrier/orders.html', orders=orders, pagination=pagination)

@carrier_bp.route('/orders/add', methods=['GET', 'POST'])
@login_required
@carrier_required
def add_order():
    product_id = request.args.get('product_id', type=int)
    form = ShippingOrderForm()
    if product_id:
        form.product_id.data = product_id
        
    form.product_id.choices = [(p.id, f"{p.name} (库存: {p.quantity})") for p in Product.query.all()]
    
    if form.validate_on_submit():
        product = Product.query.get(form.product_id.data)
        if product.quantity < form.quantity.data:
            flash(f'库存不足！当前库存仅剩 {product.quantity}', 'danger')
            return render_template('carrier/order_form.html', form=form, title='录入运单', now=datetime.now())
        
        order = ShippingOrder(
            order_number=form.order_number.data,
            product_id=form.product_id.data,
            carrier_id=current_user.id,
            quantity=form.quantity.data,
            destination=form.destination.data,
            status=form.status.data,
            remark=form.remark.data
        )
        
        # If status is shipped, we should probably reduce inventory
        if order.status == 'shipped':
            product.quantity -= order.quantity
        
        db.session.add(order)
        db.session.commit()
        flash('运单已成功记录。', 'success')
        return redirect(url_for('carrier.orders'))
    
    return render_template('carrier/order_form.html', form=form, title='录入运单', now=datetime.now())

@carrier_bp.route('/orders/edit/<int:id>', methods=['GET', 'POST'])
@login_required
@carrier_required
def edit_order(id):
    order = ShippingOrder.query.get_or_404(id)
    if order.carrier_id != current_user.id and current_user.role != 'admin':
        flash('您没有权限编辑此运单。', 'danger')
        return redirect(url_for('carrier.orders'))
    
    form = ShippingOrderForm(obj=order)
    form.product_id.choices = [(p.id, f"{p.name} (库存: {p.quantity})") for p in Product.query.all()]
    
    if form.validate_on_submit():
        old_status = order.status
        old_quantity = order.quantity
        
        form.populate_obj(order)
        
        # Logic for inventory adjustment if status changes to shipped or quantity changes
        product = Product.query.get(order.product_id)
        if old_status != 'shipped' and order.status == 'shipped':
            if product.quantity < order.quantity:
                flash(f'库存不足，无法标记为已发货！当前库存: {product.quantity}', 'danger')
                return render_template('carrier/order_form.html', form=form, title='编辑运单', now=datetime.now())
            product.quantity -= order.quantity
        elif old_status == 'shipped' and order.status != 'shipped':
            product.quantity += old_quantity
        elif old_status == 'shipped' and order.status == 'shipped' and old_quantity != order.quantity:
            # Adjust difference
            diff = order.quantity - old_quantity
            if product.quantity < diff:
                flash(f'库存不足以支持增加的发货量！', 'danger')
                return render_template('carrier/order_form.html', form=form, title='编辑运单', now=datetime.now())
            product.quantity -= diff

        db.session.commit()
        flash('运单已更新。', 'success')
        return redirect(url_for('carrier.orders'))
    
    return render_template('carrier/order_form.html', form=form, title='编辑运单', now=datetime.now())

@carrier_bp.route('/orders/delete/<int:id>', methods=['POST'])
@login_required
@carrier_required
def delete_order(id):
    order = ShippingOrder.query.get_or_404(id)
    if order.carrier_id != current_user.id and current_user.role != 'admin':
        return jsonify({'success': False, 'message': '无权限'}), 403
    
    # If it was shipped, return inventory? (Depends on business logic, let's say yes for now if deleted)
    if order.status == 'shipped':
        product = Product.query.get(order.product_id)
        product.quantity += order.quantity
        
    db.session.delete(order)
    db.session.commit()
    return jsonify({'success': True})
