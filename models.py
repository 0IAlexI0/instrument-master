from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    role = db.Column(db.String(20), default='client')          # admin, manager, client
    fio = db.Column(db.String(100), nullable=False)
    login = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    orders = db.relationship('Order', backref='user', lazy=True)
    cart = db.relationship('Cart', backref='user', uselist=False, lazy=True)


class Product(db.Model):
    __tablename__ = 'products'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    price = db.Column(db.Numeric(10, 2), nullable=False)       # точное хранение цены
    discount = db.Column(db.Numeric(10, 2), default=0.00)      # скидка в процентах
    category = db.Column(db.String(50), nullable=False)
    article = db.Column(db.String(50), unique=True, nullable=False)
    stock = db.Column(db.Integer, default=0)
    image_path = db.Column(db.String(200), default='static/uploads/default.jpg')
    description = db.Column(db.Text, default='')


class Cart(db.Model):
    __tablename__ = 'carts'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), unique=True, nullable=False)
    items = db.relationship('CartItem', backref='cart', lazy=True, cascade='all, delete-orphan')


class CartItem(db.Model):
    __tablename__ = 'cart_items'
    id = db.Column(db.Integer, primary_key=True)
    cart_id = db.Column(db.Integer, db.ForeignKey('carts.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    quantity = db.Column(db.Integer, default=1)
    product = db.relationship('Product')


class Order(db.Model):
    __tablename__ = 'orders'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    user_fio = db.Column(db.String(100), nullable=False)
    user_email = db.Column(db.String(120), nullable=False)
    total = db.Column(db.Numeric(10, 2), default=0.00)         # точная сумма заказа
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(50), default='Новый')
    delivery_address = db.Column(db.String(200), nullable=False)
    pickup_point_id = db.Column(db.Integer, db.ForeignKey('pickup_points.id'))
    pickup_point = db.relationship('PickupPoint')
    items = db.relationship('OrderItem', backref='order', lazy=True, cascade='all, delete-orphan')


class OrderItem(db.Model):
    __tablename__ = 'order_items'
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('orders.id'), nullable=False)
    product_name = db.Column(db.String(100), nullable=False)
    price = db.Column(db.Numeric(10, 2), nullable=False)       # цена на момент покупки
    discount = db.Column(db.Numeric(10, 2), default=0.00)      # скидка на момент покупки
    quantity = db.Column(db.Integer, default=1)
    line_total = db.Column(db.Numeric(10, 2), nullable=False)  # итог по строке


class PickupPoint(db.Model):
    __tablename__ = 'pickup_points'
    id = db.Column(db.Integer, primary_key=True)
    address = db.Column(db.String(200), nullable=False, unique=True)