from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField, IntegerField, FloatField, SelectField, TextAreaField, FileField
from wtforms.validators import DataRequired, Email, EqualTo, Length, ValidationError, NumberRange
from flask_wtf.file import FileAllowed
from models import User, Product


class LoginForm(FlaskForm):
    login = StringField('Логин', validators=[DataRequired()])
    password = PasswordField('Пароль', validators=[DataRequired()])
    submit = SubmitField('Войти')


class RegistrationForm(FlaskForm):
    fio = StringField('ФИО', validators=[DataRequired(), Length(max=100)])
    login = StringField('Логин', validators=[DataRequired(), Length(max=80)])
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Пароль', validators=[DataRequired(), Length(min=6)])
    password2 = PasswordField('Повторите пароль', validators=[DataRequired(), EqualTo('password')])
    submit = SubmitField('Зарегистрироваться')

    def validate_login(self, login):
        if User.query.filter_by(login=login.data).first():
            raise ValidationError('Логин уже используется')

    def validate_email(self, email):
        if User.query.filter_by(email=email.data).first():
            raise ValidationError('Email уже зарегистрирован')


class ChangePasswordForm(FlaskForm):
    old_password = PasswordField('Старый пароль', validators=[DataRequired()])
    new_password = PasswordField('Новый пароль', validators=[DataRequired(), Length(min=6)])
    confirm_new = PasswordField('Подтвердите новый пароль', validators=[DataRequired(), EqualTo('new_password')])
    submit = SubmitField('Сменить пароль')


class ProductForm(FlaskForm):
    name = StringField('Название', validators=[DataRequired()])
    price = FloatField('Цена', validators=[DataRequired(), NumberRange(min=0)])
    discount = FloatField('Скидка (%)', validators=[NumberRange(min=0, max=100)], default=0)
    category = StringField('Категория', validators=[DataRequired()])
    article = StringField('Артикул', validators=[DataRequired()])
    stock = IntegerField('Остаток', validators=[DataRequired(), NumberRange(min=0)], default=0)
    description = TextAreaField('Описание')
    image = FileField('Изображение', validators=[FileAllowed(['jpg', 'png', 'jpeg', 'gif'], 'Только изображения!')])
    submit = SubmitField('Сохранить')

    def __init__(self, original_article=None, *args, **kwargs):
        super(ProductForm, self).__init__(*args, **kwargs)
        self.original_article = original_article

    def validate_article(self, article):
        if self.original_article and article.data == self.original_article:
            return
        if Product.query.filter_by(article=article.data).first():
            raise ValidationError('Артикул должен быть уникальным')


class OrderForm(FlaskForm):
    fio = StringField('ФИО', validators=[DataRequired()])
    email = StringField('Email', validators=[DataRequired(), Email()])
    phone = StringField('Телефон', validators=[DataRequired()])
    delivery_address = StringField('Адрес доставки', validators=[DataRequired()])
    pickup_point_id = SelectField('Пункт выдачи', coerce=int, validators=[DataRequired()])
    submit = SubmitField('Оформить заказ')


class UserEditForm(FlaskForm):
    fio = StringField('ФИО', validators=[DataRequired()])
    login = StringField('Логин', validators=[DataRequired()])
    email = StringField('Email', validators=[DataRequired(), Email()])
    role = SelectField('Роль', choices=[('client', 'Клиент'), ('manager', 'Менеджер'), ('admin', 'Администратор')], validators=[DataRequired()])
    submit = SubmitField('Сохранить изменения')


class AddToCartForm(FlaskForm):
    quantity = IntegerField('Количество', validators=[DataRequired(), NumberRange(min=1)], default=1)
    submit = SubmitField('Добавить в корзину')