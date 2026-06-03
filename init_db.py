import os
from app import app, db
from models import User, Product, PickupPoint

def init_db():
    with app.app_context():
        db.drop_all()
        db.create_all()

        # Пункты выдачи
        points = [
            'г. Москва, ул. Тверская, д. 1',
            'г. Санкт-Петербург, Невский пр., д. 100',
            'г. Новосибирск, Красный пр., д. 35'
        ]
        for addr in points:
            db.session.add(PickupPoint(address=addr))

        # Пользователи
        admin = User(fio='Администратор', login='admin', email='admin@example.com', role='admin')
        admin.set_password('admin')
        db.session.add(admin)

        manager = User(fio='Менеджер', login='manager', email='manager@example.com', role='manager')
        manager.set_password('manager')
        db.session.add(manager)

        client = User(fio='Тестовый Клиент', login='client', email='client@example.com', role='client')
        client.set_password('client')
        db.session.add(client)

        # Товары
        products_data = [
            {'name': 'Молоток', 'price': 500, 'discount': 0, 'category': 'Ручной инструмент', 'article': 'HAM001', 'stock': 50, 'description': 'Молоток стальной, 500г'},
            {'name': 'Отвёртка крестовая', 'price': 250, 'discount': 10, 'category': 'Ручной инструмент', 'article': 'SCR002', 'stock': 100, 'description': 'Отвёртка с магнитным наконечником'},
            {'name': 'Дрель аккумуляторная', 'price': 4500, 'discount': 5, 'category': 'Электроинструмент', 'article': 'DRL003', 'stock': 15, 'description': 'Дрель 18В, 2 аккумулятора'},
            {'name': 'Пассатижи', 'price': 350, 'discount': 0, 'category': 'Ручной инструмент', 'article': 'PLR004', 'stock': 30, 'description': 'Пассатижи универсальные'},
            {'name': 'Уровень лазерный', 'price': 2800, 'discount': 0, 'category': 'Измерительный', 'article': 'LVL005', 'stock': 8, 'description': 'Лазерный уровень 360°'},
            {'name': 'Шуруповерт', 'price': 3800, 'discount': 15, 'category': 'Электроинструмент', 'article': 'SCR006', 'stock': 20, 'description': 'Шуруповерт 12В'},
        ]
        for data in products_data:
            product = Product(
                name=data['name'], price=data['price'], discount=data['discount'],
                category=data['category'], article=data['article'], stock=data['stock'],
                description=data['description'], image_path='static/uploads/default.jpg'
            )
            db.session.add(product)

        db.session.commit()
        print("База данных успешно инициализирована с тестовыми данными!")

if __name__ == '__main__':
    init_db()