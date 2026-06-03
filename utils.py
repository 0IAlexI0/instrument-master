import random
import string
from functools import wraps
from flask import flash, redirect, url_for
from flask_login import current_user

def role_required(*roles):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated or current_user.role not in roles:
                flash('У вас нет доступа к этой странице', 'danger')
                return redirect(url_for('index'))
            return f(*args, **kwargs)
        return decorated_function
    return decorator

def generate_random_password(length=8):
    return ''.join(random.choices(string.ascii_letters + string.digits, k=length))

def send_email(to_email, subject, body):
    # Заглушка: вывод в консоль
    print(f"\n===== EMAIL TO: {to_email} =====")
    print(f"Subject: {subject}")
    print(f"Body:\n{body}")
    print("===== END EMAIL =====\n")
    # Для реальной отправки раскомментируйте код SMTP
    return True
