from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SelectField, BooleanField, TextAreaField, SubmitField, IntegerField, FloatField
from wtforms.validators import DataRequired, Email, Length, EqualTo, ValidationError, NumberRange
from models import User, Product

class LoginForm(FlaskForm):
    username = StringField('用户名', validators=[DataRequired(), Length(min=3, max=80)])
    password = PasswordField('密码', validators=[DataRequired()])
    submit = SubmitField('登录')

class UserForm(FlaskForm):
    username = StringField('用户名', validators=[DataRequired(), Length(min=3, max=80)])
    email = StringField('邮箱', validators=[DataRequired(), Email(), Length(max=120)])
    password = PasswordField('密码', validators=[DataRequired(), Length(min=6)])
    confirm_password = PasswordField('确认密码', validators=[DataRequired(), EqualTo('password')])
    role = SelectField('角色', choices=[
        ('admin', '管理员'),
        ('warehouse', '仓库管理人员'),
        ('carrier', '承运商')
    ], validators=[DataRequired()])
    full_name = StringField('姓名', validators=[Length(max=100)])
    phone = StringField('电话', validators=[Length(max=20)])
    address = TextAreaField('地址')
    is_active = BooleanField('激活状态', default=True)
    submit = SubmitField('提交')
    
    def validate_username(self, username):
        user = User.query.filter_by(username=username.data).first()
        if user:
            raise ValidationError('用户名已存在。')
    
    def validate_email(self, email):
        user = User.query.filter_by(email=email.data).first()
        if user:
            raise ValidationError('邮箱已存在。')

class EditUserForm(FlaskForm):
    username = StringField('用户名', validators=[DataRequired(), Length(min=3, max=80)])
    email = StringField('邮箱', validators=[DataRequired(), Email(), Length(max=120)])
    password = PasswordField('新密码', validators=[Length(min=6)])
    confirm_password = PasswordField('确认新密码', validators=[EqualTo('password')])
    role = SelectField('角色', choices=[
        ('admin', '管理员'),
        ('warehouse', '仓库管理人员'),
        ('carrier', '承运商')
    ], validators=[DataRequired()])
    full_name = StringField('姓名', validators=[Length(max=100)])
    phone = StringField('电话', validators=[Length(max=20)])
    address = TextAreaField('地址')
    is_active = BooleanField('激活状态', default=True)
    submit = SubmitField('更新')
    
    def __init__(self, user_id=None, *args, **kwargs):
        super(EditUserForm, self).__init__(*args, **kwargs)
        self.user_id = user_id
    
    def validate_username(self, username):
        if self.user_id:
            user = User.query.filter(User.username == username.data, User.id != self.user_id).first()
            if user:
                raise ValidationError('用户名已存在。')
    
    def validate_email(self, email):
        if self.user_id:
            user = User.query.filter(User.email == email.data, User.id != self.user_id).first()
            if user:
                raise ValidationError('邮箱已存在。')

class ProductForm(FlaskForm):
    name = StringField('产品名称', validators=[DataRequired(), Length(max=100)])
    sku = StringField('SKU/编号', validators=[DataRequired(), Length(max=50)])
    description = TextAreaField('描述')
    price = FloatField('单价', default=0.0, validators=[NumberRange(min=0)])
    quantity = IntegerField('初始库存', default=0, validators=[NumberRange(min=0)])
    min_stock = IntegerField('最低库存预警值', default=10, validators=[NumberRange(min=0)])
    submit = SubmitField('提交')

    def __init__(self, product_id=None, *args, **kwargs):
        super(ProductForm, self).__init__(*args, **kwargs)
        self.product_id = product_id

    def validate_sku(self, sku):
        query = Product.query.filter_by(sku=sku.data)
        if self.product_id:
            query = query.filter(Product.id != self.product_id)
        if query.first():
            raise ValidationError('该SKU已存在。')

class TransactionForm(FlaskForm):
    type = SelectField('操作类型', choices=[
        ('inbound', '入库'),
        ('outbound', '出库'),
        ('damage', '报损'),
        ('return', '退货')
    ], validators=[DataRequired()])
    quantity = IntegerField('数量', validators=[DataRequired(), NumberRange(min=1)])
    remark = StringField('备注', validators=[Length(max=255)])
    submit = SubmitField('提交操作')

class ShippingOrderForm(FlaskForm):
    product_id = SelectField('选择产品', coerce=int, validators=[DataRequired()])
    quantity = IntegerField('发货数量', validators=[DataRequired(), NumberRange(min=1)])
    destination = StringField('目的地', validators=[DataRequired(), Length(max=255)])
    order_number = StringField('运单编号', validators=[DataRequired(), Length(max=50)])
    status = SelectField('状态', choices=[
        ('pending', '待发货'),
        ('shipped', '已发货'),
        ('delivered', '已送达'),
        ('cancelled', '已取消')
    ], default='pending')
    remark = TextAreaField('备注')
    submit = SubmitField('保存运单')