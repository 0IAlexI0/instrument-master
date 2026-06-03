import os
import uuid
from decimal import Decimal, ROUND_HALF_UP
from flask import Flask, render_template, request, redirect, url_for, flash, session
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.utils import secure_filename
from sqlalchemy import or_

from config import Config
from models import db, User, Product, Order, OrderItem, PickupPoint, Cart, CartItem
from forms import (LoginForm, RegistrationForm, ChangePasswordForm, ProductForm,
                   OrderForm, UserEditForm, AddToCartForm)
from utils import role_required, generate_random_password, send_email

app = Flask(__name__)
app.config.from_object(Config)
db.init_app(app)

login_manager = LoginManager(app)
login_manager.login_view = 'login'
login_manager.login_message = 'Пожалуйста, войдите для доступа к этой странице'

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))

# ---------- Корзина (БД для авторизованных, сессия для гостей) ----------
def get_cart_db():
    if current_user.is_authenticated:
        cart = Cart.query.filter_by(user_id=current_user.id).first()
        if not cart:
            cart = Cart(user_id=current_user.id)
            db.session.add(cart)
            db.session.commit()
        return cart
    return None

def add_to_cart(product_id, quantity=1):
    if current_user.is_authenticated:
        cart = get_cart_db()
        if cart:
            item = CartItem.query.filter_by(cart_id=cart.id, product_id=product_id).first()
            if item:
                item.quantity += quantity
            else:
                item = CartItem(cart_id=cart.id, product_id=product_id, quantity=quantity)
                db.session.add(item)
            db.session.commit()
    else:
        cart = session.get('cart', {})
        pid = str(product_id)
        cart[pid] = cart.get(pid, 0) + quantity
        session['cart'] = cart

def remove_from_cart(product_id):
    if current_user.is_authenticated:
        cart = get_cart_db()
        if cart:
            item = CartItem.query.filter_by(cart_id=cart.id, product_id=product_id).first()
            if item:
                db.session.delete(item)
                db.session.commit()
    else:
        cart = session.get('cart', {})
        cart.pop(str(product_id), None)
        session['cart'] = cart

def update_cart_quantity(product_id, quantity):
    if current_user.is_authenticated:
        cart = get_cart_db()
        if cart:
            item = CartItem.query.filter_by(cart_id=cart.id, product_id=product_id).first()
            if item:
                if quantity <= 0:
                    db.session.delete(item)
                else:
                    item.quantity = quantity
                db.session.commit()
    else:
        cart = session.get('cart', {})
        pid = str(product_id)
        if quantity <= 0:
            cart.pop(pid, None)
        else:
            cart[pid] = quantity
        session['cart'] = cart

def clear_cart():
    if current_user.is_authenticated:
        cart = get_cart_db()
        if cart:
            CartItem.query.filter_by(cart_id=cart.id).delete()
            db.session.commit()
    else:
        session.pop('cart', None)

def get_cart_items():
    items = []
    total = Decimal('0')
    if current_user.is_authenticated:
        cart = get_cart_db()
        if cart:
            for ci in cart.items:
                p = ci.product
                # Расчёт цены со скидкой как Decimal
                price = (p.price * (Decimal('100') - p.discount) / Decimal('100')).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
                line_total = (price * ci.quantity).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
                items.append({
                    'product': p,
                    'quantity': ci.quantity,
                    'line_total': line_total,
                    'price': price
                })
                total += line_total
    else:
        cart = session.get('cart', {})
        for pid, qty in cart.items():
            p = db.session.get(Product, int(pid))
            if p:
                price = (p.price * (Decimal('100') - p.discount) / Decimal('100')).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
                line_total = (price * qty).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
                items.append({
                    'product': p,
                    'quantity': qty,
                    'line_total': line_total,
                    'price': price
                })
                total += line_total
    total = total.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    return items, total

def merge_cart_from_session():
    session_cart = session.get('cart', {})
    if not session_cart:
        return
    cart = get_cart_db()
    if not cart:
        return
    for pid, qty in session_cart.items():
        item = CartItem.query.filter_by(cart_id=cart.id, product_id=int(pid)).first()
        if item:
            item.quantity += qty
        else:
            item = CartItem(cart_id=cart.id, product_id=int(pid), quantity=qty)
            db.session.add(item)
    db.session.commit()
    session.pop('cart', None)

# ---------- Маршруты ----------
@app.route('/')
def index():
    page = request.args.get('page', 1, type=int)
    per_page = 12
    search = request.args.get('search', '')
    category = request.args.get('category', '')
    query = Product.query
    if search:
        query = query.filter(or_(Product.name.ilike(f'%{search}%'), Product.article.ilike(f'%{search}%')))
    if category:
        query = query.filter(Product.category == category)
    categories = [c[0] for c in db.session.query(Product.category).distinct().all()]
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    products = pagination.items
    return render_template('index.html', products=products, pagination=pagination,
                           search=search, category=category, categories=categories)

@app.route('/product/<int:id>', methods=['GET', 'POST'])
def product_detail(id):
    product = db.session.get(Product, id)
    if not product:
        flash('Товар не найден', 'danger')
        return redirect(url_for('index'))
    form = AddToCartForm()
    if form.validate_on_submit():
        qty = form.quantity.data
        if qty <= 0:
            flash('Количество должно быть положительным', 'danger')
        elif qty > product.stock:
            flash(f'Недостаточно товара на складе (доступно {product.stock})', 'danger')
        else:
            add_to_cart(product.id, qty)
            flash(f'Товар добавлен в корзину ({qty} шт.)', 'success')
        return redirect(url_for('product_detail', id=product.id))
    return render_template('product_detail.html', product=product, form=form)

@app.route('/add_to_cart/<int:product_id>')
def add_to_cart_route(product_id):
    qty = request.args.get('quantity', 1, type=int)
    product = db.session.get(Product, product_id)
    if not product:
        flash('Товар не найден', 'danger')
    elif qty <= 0:
        flash('Количество должно быть больше 0', 'danger')
    elif product.stock < qty:
        flash(f'Недостаточно товара на складе. Доступно: {product.stock}', 'danger')
    else:
        add_to_cart(product_id, qty)
        flash(f'Товар добавлен в корзину ({qty} шт.)', 'success')
    return redirect(request.referrer or url_for('index'))

@app.route('/cart')
def cart():
    items, total = get_cart_items()
    return render_template('cart.html', items=items, total=total)

@app.route('/update_cart', methods=['POST'])
def update_cart():
    product_id = request.form.get('product_id')
    quantity = int(request.form.get('quantity', 0))
    update_cart_quantity(product_id, quantity)
    flash('Корзина обновлена', 'info')
    return redirect(url_for('cart'))

@app.route('/remove_from_cart/<int:product_id>')
def remove_from_cart_route(product_id):
    remove_from_cart(product_id)
    flash('Товар удалён из корзины', 'info')
    return redirect(url_for('cart'))

@app.route('/checkout', methods=['GET', 'POST'])
def checkout():
    items, total = get_cart_items()
    if not items:
        flash('Корзина пуста', 'warning')
        return redirect(url_for('index'))

    # Проверка остатков перед показом формы
    for item in items:
        if item['product'].stock < item['quantity']:
            flash(f'Товар "{item["product"].name}" доступен в количестве {item["product"].stock}, а в корзине {item["quantity"]}', 'danger')
            return redirect(url_for('cart'))

    form = OrderForm()
    form.pickup_point_id.choices = [(p.id, p.address) for p in PickupPoint.query.all()]

    if current_user.is_authenticated and request.method == 'GET':
        form.fio.data = current_user.fio
        form.email.data = current_user.email

    if form.validate_on_submit():
        # Повторная проверка остатков
        for item in items:
            if item['product'].stock < item['quantity']:
                flash(f'Извините, товар "{item["product"].name}" закончился', 'danger')
                return redirect(url_for('cart'))

        fio = form.fio.data
        email = form.email.data
        delivery_address = form.delivery_address.data
        pickup_point_id = form.pickup_point_id.data

        user = User.query.filter_by(email=email).first()
        is_guest = False
        if not user:
            is_guest = True
            password = generate_random_password()
            user = User(fio=fio, login=email, email=email, role='client')
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            send_email(email, 'Ваш аккаунт в магазине инструментов',
                       f'<h3>Здравствуйте, {fio}!</h3><p>Логин: {email}<br>Пароль: {password}</p>')

        order = Order(
            user_id=user.id, user_fio=fio, user_email=email, total=total,
            status='Новый', delivery_address=delivery_address, pickup_point_id=pickup_point_id
        )
        db.session.add(order)
        db.session.commit()

        for item in items:
            line_total = (item['price'] * item['quantity']).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
            order_item = OrderItem(
                order_id=order.id, product_name=item['product'].name,
                price=item['price'], discount=item['product'].discount,
                quantity=item['quantity'], line_total=line_total
            )
            db.session.add(order_item)
            item['product'].stock -= item['quantity']
            db.session.add(item['product'])
        db.session.commit()

        send_email(email, f'Заказ №{order.id} оформлен',
                   f'<h3>Заказ №{order.id}</h3><p>Сумма: {total} руб.<br>Статус: Новый</p>')

        clear_cart()
        flash('Заказ успешно оформлен!', 'success')
        if is_guest:
            flash(f'Для вас создан аккаунт. Логин: {email}, пароль отправлен на почту.', 'info')
        return redirect(url_for('index'))

    return render_template('checkout.html', form=form, items=items, total=total)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(login=form.login.data).first()
        if user and user.check_password(form.password.data):
            login_user(user)
            merge_cart_from_session()
            flash(f'Добро пожаловать, {user.fio}!', 'success')
            next_page = request.args.get('next')
            return redirect(next_page or url_for('index'))
        flash('Неверный логин или пароль', 'danger')
    return render_template('login.html', form=form)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    form = RegistrationForm()
    if form.validate_on_submit():
        user = User(fio=form.fio.data, login=form.login.data, email=form.email.data, role='client')
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()
        login_user(user)
        merge_cart_from_session()
        flash('Регистрация успешна!', 'success')
        return redirect(url_for('index'))
    return render_template('register.html', form=form)

@app.route('/logout')
def logout():
    logout_user()
    flash('Вы вышли из системы', 'info')
    return redirect(url_for('index'))

# ---------- Личный кабинет ----------
@app.route('/profile')
@login_required
def profile():
    return render_template('profile.html')

@app.route('/profile/orders')
@login_required
def profile_orders():
    orders = Order.query.filter_by(user_id=current_user.id).order_by(Order.created_at.desc()).all()
    return render_template('profile_orders.html', orders=orders)

@app.route('/profile/change_password', methods=['GET', 'POST'])
@login_required
def change_password():
    form = ChangePasswordForm()
    if form.validate_on_submit():
        if current_user.check_password(form.old_password.data):
            current_user.set_password(form.new_password.data)
            db.session.commit()
            flash('Пароль изменён', 'success')
            return redirect(url_for('profile'))
        flash('Неверный старый пароль', 'danger')
    return render_template('change_password.html', form=form)

# ---------- Админ-панель ----------
@app.route('/admin/products')
@role_required('admin', 'manager')
def admin_products():
    page = request.args.get('page', 1, type=int)
    per_page = 10
    products = Product.query.paginate(page=page, per_page=per_page, error_out=False)
    return render_template('admin_products.html', products=products)

@app.route('/admin/product/add', methods=['GET', 'POST'])
@role_required('admin', 'manager')
def add_product():
    form = ProductForm()
    if form.validate_on_submit():
        image_path = 'static/uploads/default.jpg'
        if form.image.data:
            file = form.image.data
            filename = secure_filename(file.filename)
            unique_name = str(uuid.uuid4()) + '_' + filename
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], unique_name))
            image_path = f'static/uploads/{unique_name}'
        product = Product(
            name=form.name.data, price=form.price.data, discount=form.discount.data,
            category=form.category.data, article=form.article.data, stock=form.stock.data,
            description=form.description.data, image_path=image_path
        )
        db.session.add(product)
        db.session.commit()
        flash('Товар добавлен', 'success')
        return redirect(url_for('admin_products'))
    return render_template('admin_product_form.html', form=form, title='Добавить товар')

@app.route('/admin/product/edit/<int:id>', methods=['GET', 'POST'])
@role_required('admin', 'manager')
def edit_product(id):
    product = db.session.get(Product, id)
    if not product:
        flash('Товар не найден', 'danger')
        return redirect(url_for('admin_products'))
    form = ProductForm(obj=product, original_article=product.article)
    if form.validate_on_submit():
        product.name = form.name.data
        product.price = form.price.data
        product.discount = form.discount.data
        product.category = form.category.data
        product.article = form.article.data
        product.stock = form.stock.data
        product.description = form.description.data
        if form.image.data:
            file = form.image.data
            filename = secure_filename(file.filename)
            unique_name = str(uuid.uuid4()) + '_' + filename
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], unique_name))
            product.image_path = f'static/uploads/{unique_name}'
        db.session.commit()
        flash('Товар обновлён', 'success')
        return redirect(url_for('admin_products'))
    return render_template('admin_product_form.html', form=form, title='Редактировать товар')

@app.route('/admin/product/delete/<int:id>')
@role_required('admin', 'manager')
def delete_product(id):
    product = db.session.get(Product, id)
    if product:
        db.session.delete(product)
        db.session.commit()
        flash('Товар удалён', 'success')
    return redirect(url_for('admin_products'))

@app.route('/admin/orders')
@role_required('admin', 'manager')
def admin_orders():
    orders = Order.query.order_by(Order.created_at.desc()).all()
    return render_template('admin_orders.html', orders=orders)

@app.route('/admin/order/status/<int:id>', methods=['POST'])
@role_required('admin', 'manager')
def change_order_status(id):
    order = db.session.get(Order, id)
    if order:
        new_status = request.form.get('status')
        if new_status in ['Новый', 'В обработке', 'Доставлен']:
            order.status = new_status
            db.session.commit()
            flash('Статус обновлён', 'success')
            send_email(order.user_email, f'Статус заказа №{order.id} изменён',
                       f'<p>Новый статус: {new_status}</p>')
    return redirect(url_for('admin_orders'))

@app.route('/admin/users')
@role_required('admin')
def admin_users():
    users = User.query.all()
    return render_template('admin_users.html', users=users)

@app.route('/admin/user/add', methods=['GET', 'POST'])
@role_required('admin')
def add_user():
    form = UserEditForm()
    if form.validate_on_submit():
        if User.query.filter_by(login=form.login.data).first():
            flash('Логин уже существует', 'danger')
        elif User.query.filter_by(email=form.email.data).first():
            flash('Email уже существует', 'danger')
        else:
            user = User(fio=form.fio.data, login=form.login.data, email=form.email.data, role=form.role.data)
            temp_password = generate_random_password()
            user.set_password(temp_password)
            db.session.add(user)
            db.session.commit()
            send_email(user.email, 'Ваш аккаунт создан администратором', f'Временный пароль: {temp_password}')
            flash('Пользователь добавлен', 'success')
            return redirect(url_for('admin_users'))
    return render_template('admin_user_edit.html', form=form, user=None)

@app.route('/admin/user/edit/<int:id>', methods=['GET', 'POST'])
@role_required('admin')
def edit_user(id):
    user = db.session.get(User, id)
    if not user:
        flash('Пользователь не найден', 'danger')
        return redirect(url_for('admin_users'))
    form = UserEditForm(obj=user)
    if form.validate_on_submit():
        user.fio = form.fio.data
        user.login = form.login.data
        user.email = form.email.data
        user.role = form.role.data
        db.session.commit()
        flash('Пользователь обновлён', 'success')
        return redirect(url_for('admin_users'))
    return render_template('admin_user_edit.html', form=form, user=user)

@app.route('/admin/user/delete/<int:id>')
@role_required('admin')
def delete_user(id):
    user = db.session.get(User, id)
    if user and user.id != current_user.id:
        db.session.delete(user)
        db.session.commit()
        flash('Пользователь удалён', 'success')
    else:
        flash('Нельзя удалить себя', 'danger')
    return redirect(url_for('admin_users'))

# ---------- Настройка загрузки ----------
app.config['UPLOAD_FOLDER'] = os.path.join(os.path.dirname(__file__), 'static', 'uploads')
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

if __name__ == '__main__':
    app.run(debug=True)