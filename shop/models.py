from django.db import models
from django.contrib.auth.models import User as AuthUser


class Supplier(models.Model):
    name = models.CharField('Название поставщика', max_length=200)
    contact = models.CharField('Контакты', max_length=200, blank=True)

    class Meta:
        verbose_name = 'Поставщик'
        verbose_name_plural = 'Поставщики'
        ordering = ['name']

    def __str__(self):
        return self.name


class Product(models.Model):
    name = models.CharField('Название', max_length=200)
    barcode = models.CharField('Штрихкод', max_length=64, unique=True, blank=True, null=True)
    category = models.CharField('Категория', max_length=100)
    supplier = models.ForeignKey(
        Supplier,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='products',
        verbose_name='Поставщик',
    )
    purchase_price = models.DecimalField('Закупочная цена', max_digits=10, decimal_places=2, default=0)
    selling_price = models.DecimalField('Розничная цена', max_digits=10, decimal_places=2, default=0)
    stock = models.PositiveIntegerField('Остаток', default=0)
    min_stock = models.PositiveIntegerField('Минимальный остаток', default=5)

    class Meta:
        verbose_name = 'Товар'
        verbose_name_plural = 'Товары'
        ordering = ['name']

    @property
    def is_low_stock(self):
        return self.stock < self.min_stock

    def __str__(self):
        return f"{self.name} ({self.stock} шт.)"


class UserProfile(models.Model):
    ROLE_CHOICES = [
        ('pending', 'Ожидает назначения'),
        ('admin', 'Администратор'),
        ('cashier', 'Кассир'),
    ]
    ASSIGNABLE_ROLE_CHOICES = [
        ('admin', 'Администратор'),
        ('cashier', 'Кассир'),
    ]
    user = models.OneToOneField(AuthUser, on_delete=models.CASCADE, related_name='profile')
    role = models.CharField('Роль', max_length=20, choices=ROLE_CHOICES, default='pending')

    class Meta:
        verbose_name = 'Профиль сотрудника'
        verbose_name_plural = 'Профили сотрудников'

    def __str__(self):
        return f"{self.user.username} ({self.get_role_display()})"


class Supply(models.Model):
    supplier = models.ForeignKey(Supplier, on_delete=models.RESTRICT, verbose_name='Поставщик')
    created_at = models.DateTimeField('Дата приёмки', auto_now_add=True)
    total_cost = models.DecimalField('Общая сумма', max_digits=12, decimal_places=2, default=0)

    class Meta:
        verbose_name = 'Поставка'
        verbose_name_plural = 'Поставки'
        ordering = ['-created_at']

    def __str__(self):
        return f"Поставка №{self.id} от {self.supplier.name}"


class SupplyItem(models.Model):
    supply = models.ForeignKey(Supply, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.RESTRICT, verbose_name='Товар')
    quantity = models.PositiveIntegerField('Количество')
    purchase_price = models.DecimalField('Закупочная цена', max_digits=10, decimal_places=2)

    class Meta:
        verbose_name = 'Позиция поставки'
        verbose_name_plural = 'Позиции поставки'


class Sale(models.Model):
    PAYMENT_CHOICES = [
        ('cash', 'Наличные'),
        ('card', 'Карта'),
    ]
    created_at = models.DateTimeField('Дата продажи', auto_now_add=True)
    cashier = models.ForeignKey(AuthUser, on_delete=models.RESTRICT, verbose_name='Кассир')
    payment_method = models.CharField('Способ оплаты', max_length=10, choices=PAYMENT_CHOICES, default='card')
    total_amount = models.DecimalField('Итоговая сумма', max_digits=12, decimal_places=2, default=0)

    class Meta:
        verbose_name = 'Продажа'
        verbose_name_plural = 'Продажи'
        ordering = ['-created_at']

    def __str__(self):
        return f"Чек №{self.id} — {self.total_amount} ₽"


class SaleItem(models.Model):
    sale = models.ForeignKey(Sale, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.RESTRICT, verbose_name='Товар')
    quantity = models.PositiveIntegerField('Количество')
    price = models.DecimalField('Цена продажи', max_digits=10, decimal_places=2)
    cost_price = models.DecimalField('Себестоимость', max_digits=10, decimal_places=2)

    class Meta:
        verbose_name = 'Позиция чека'
        verbose_name_plural = 'Позиции чека'
