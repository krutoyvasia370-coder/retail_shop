from decimal import Decimal
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User as AuthUser
from shop.models import Product, Supplier, UserProfile


class Command(BaseCommand):
    help = 'Заполняет базу данных тестовыми товарами, поставщиками и ролями (admin/123, cashier/123)'

    def handle(self, *args, **options):
        admin_user, created_admin = AuthUser.objects.get_or_create(
            username='admin',
            defaults={'is_staff': True, 'is_superuser': True},
        )
        if created_admin:
            admin_user.set_password('123')
            admin_user.save()
        UserProfile.objects.get_or_create(user=admin_user, defaults={'role': 'admin'})

        cashier_user, created_cashier = AuthUser.objects.get_or_create(
            username='cashier',
            defaults={'is_staff': False, 'is_superuser': False},
        )
        if created_cashier:
            cashier_user.set_password('123')
            cashier_user.save()
        UserProfile.objects.get_or_create(user=cashier_user, defaults={'role': 'cashier'})

        suppliers_data = {
            'ООО «МолПром»': '+7 (495) 111-22-33',
            'АО «ХлебЗавод №1»': '+7 (495) 444-55-66',
            'ООО «АгроФреш»': '+7 (495) 777-88-99',
        }
        suppliers = {}
        for name, contact in suppliers_data.items():
            sup, _ = Supplier.objects.get_or_create(name=name, defaults={'contact': contact})
            suppliers[name] = sup

        products_data = [
            ('Молоко 3.2% 1л', '4607001110011', 'Молочные продукты', 'ООО «МолПром»', Decimal('62.00'), Decimal('89.00'), 14, 5),
            ('Кефир 2.5% 0.9л', '4607001110028', 'Молочные продукты', 'ООО «МолПром»', Decimal('58.00'), Decimal('82.00'), 4, 6),
            ('Сыр Российский 200г', '4607001110035', 'Молочные продукты', 'ООО «МолПром»', Decimal('145.00'), Decimal('210.00'), 9, 4),
            ('Хлеб Бородинский 400г', '4607002220012', 'Хлеб и выпечка', 'АО «ХлебЗавод №1»', Decimal('34.00'), Decimal('52.00'), 18, 5),
            ('Батон Нарезной 380г', '4607002220029', 'Хлеб и выпечка', 'АО «ХлебЗавод №1»', Decimal('29.00'), Decimal('45.00'), 3, 5),
            ('Яйцо куриное С1 10шт', '4607003330013', 'Бакалея', 'ООО «АгроФреш»', Decimal('85.00'), Decimal('124.00'), 12, 4),
            ('Сахар-песок 1кг', '4607003330020', 'Бакалея', 'ООО «АгроФреш»', Decimal('54.00'), Decimal('76.00'), 20, 6),
            ('Макароны спагетти 450г', '4607003330037', 'Бакалея', 'ООО «АгроФреш»', Decimal('48.00'), Decimal('74.00'), 15, 5),
            ('Яблоки Гала 1кг', '4607004440014', 'Овощи и фрукты', 'ООО «АгроФреш»', Decimal('95.00'), Decimal('149.00'), 2, 5),
            ('Сок апельсиновый 1л', '4607005550015', 'Напитки', 'ООО «АгроФреш»', Decimal('82.00'), Decimal('129.00'), 11, 4),
        ]
        for name, barcode, category, sup_name, p_price, s_price, stock, min_stock in products_data:
            prod, created = Product.objects.get_or_create(
                barcode=barcode,
                defaults={
                    'name': name,
                    'category': category,
                    'supplier': suppliers[sup_name],
                    'purchase_price': p_price,
                    'selling_price': s_price,
                    'stock': stock,
                    'min_stock': min_stock,
                },
            )
            if not created and prod.supplier_id is None:
                prod.supplier = suppliers[sup_name]
                prod.save(update_fields=['supplier'])

        self.stdout.write(self.style.SUCCESS(
            'Готово! Созданы тестовые товары с привязкой к поставщикам и аккаунты: admin/123, cashier/123'
        ))
