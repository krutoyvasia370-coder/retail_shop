from decimal import Decimal
from functools import wraps
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login
from django.contrib.auth.models import User as AuthUser
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import F, Q, Sum
from django.utils import timezone
from .models import Product, Supplier, UserProfile, Supply, SupplyItem, Sale, SaleItem
from .forms import ProductForm, SupplierForm, RegisterForm, RoleEditForm


def get_user_role(user):
    if user.is_superuser:
        return 'admin'
    profile = getattr(user, 'profile', None)
    return profile.role if profile is not None else 'pending'


def is_admin(user):
    return get_user_role(user) == 'admin'


def role_assigned_required(view_func):
    @wraps(view_func)
    @login_required
    def _wrapped(request, *args, **kwargs):
        if get_user_role(request.user) == 'pending':
            return redirect('pending_approval')
        return view_func(request, *args, **kwargs)
    return _wrapped


def admin_required(view_func):
    @wraps(view_func)
    @login_required
    def _wrapped(request, *args, **kwargs):
        if get_user_role(request.user) == 'pending':
            return redirect('pending_approval')
        if not is_admin(request.user):
            raise PermissionDenied('Доступ разрешён только администратору.')
        return view_func(request, *args, **kwargs)
    return _wrapped


def register_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    form = RegisterForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = AuthUser.objects.create_user(
            username=form.cleaned_data['username'],
            password=form.cleaned_data['password1'],
        )
        UserProfile.objects.create(user=user, role='pending')
        login(request, user)
        messages.info(
            request,
            f'Аккаунт «{user.username}» создан и ожидает назначения роли администратором.'
        )
        return redirect('pending_approval')
    return render(request, 'shop/register.html', {'form': form})


@login_required
def pending_approval(request):
    if get_user_role(request.user) != 'pending':
        return redirect('dashboard')
    return render(request, 'shop/pending_approval.html', {'user_is_admin': False})


@role_assigned_required
def dashboard(request):
    today = timezone.localdate()
    today_sales = Sale.objects.filter(created_at__date=today)
    revenue_today = today_sales.aggregate(total=Sum('total_amount'))['total'] or Decimal('0.00')
    checks_today = today_sales.count()
    low_stock_products = Product.objects.filter(stock__lt=F('min_stock'))
    pending_users_count = UserProfile.objects.filter(role='pending').count() if is_admin(request.user) else 0

    return render(request, 'shop/dashboard.html', {
        'revenue_today': revenue_today,
        'checks_today': checks_today,
        'low_stock_products': low_stock_products,
        'total_products': Product.objects.count(),
        'user_is_admin': is_admin(request.user),
        'pending_users_count': pending_users_count,
    })


@role_assigned_required
def product_list(request):
    q = request.GET.get('q', '').strip()
    low_only = request.GET.get('low') == '1'
    products = Product.objects.select_related('supplier').all()
    if q:
        products = products.filter(
            Q(name__icontains=q)
            | Q(barcode__icontains=q)
            | Q(category__icontains=q)
            | Q(supplier__name__icontains=q)
        )
    if low_only:
        products = products.filter(stock__lt=F('min_stock'))
    return render(request, 'shop/product_list.html', {
        'products': products,
        'q': q,
        'low_only': low_only,
        'user_is_admin': is_admin(request.user),
    })


@admin_required
def product_create(request):
    form = ProductForm(request.POST or None)
    if form.is_valid():
        form.save()
        messages.success(request, 'Товар успешно добавлен.')
        return redirect('product_list')
    return render(request, 'shop/product_form.html', {
        'form': form,
        'title': 'Добавить товар',
        'user_is_admin': True,
    })


@admin_required
def product_edit(request, pk):
    product = get_object_or_404(Product, pk=pk)
    form = ProductForm(request.POST or None, instance=product)
    if form.is_valid():
        form.save()
        messages.success(request, 'Товар обновлён.')
        return redirect('product_list')
    return render(request, 'shop/product_form.html', {
        'form': form,
        'title': f'Редактировать: {product.name}',
        'user_is_admin': True,
    })


@admin_required
def supplier_create(request):
    form = SupplierForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        supplier = form.save()
        messages.success(request, f'Поставщик «{supplier.name}» добавлен.')
        return redirect('supply_list')
    return render(request, 'shop/supplier_form.html', {
        'form': form,
        'user_is_admin': True,
    })


@admin_required
def assign_product_supplier(request):
    if request.method == 'POST':
        product_id = request.POST.get('product_id')
        supplier_id = request.POST.get('supplier_id')
        product = get_object_or_404(Product, pk=product_id)
        if supplier_id:
            supplier = get_object_or_404(Supplier, pk=supplier_id)
            product.supplier = supplier
            product.save(update_fields=['supplier'])
            messages.success(request, f'Товар «{product.name}» привязан к поставщику «{supplier.name}».')
        else:
            product.supplier = None
            product.save(update_fields=['supplier'])
            messages.success(request, f'У товара «{product.name}» снята привязка к поставщику.')
    return redirect('supply_list')


@admin_required
def supply_list(request):
    if request.method == 'POST':
        supplier_id = request.POST.get('supplier_id')
        product_id = request.POST.get('product_id')
        qty = int(request.POST.get('quantity') or 0)
        purchase_price = Decimal(request.POST.get('purchase_price') or '0')

        if supplier_id and product_id and qty > 0 and purchase_price >= 0:
            with transaction.atomic():
                supplier = get_object_or_404(Supplier, pk=supplier_id)
                product = get_object_or_404(Product, pk=product_id)
                total = purchase_price * qty
                supply = Supply.objects.create(supplier=supplier, total_cost=total)
                SupplyItem.objects.create(
                    supply=supply,
                    product=product,
                    quantity=qty,
                    purchase_price=purchase_price,
                )
                product.stock += qty
                product.purchase_price = purchase_price
                product.supplier = supplier
                product.save()
            messages.success(request, f'Приход оформлен: +{qty} шт. «{product.name}» от «{supplier.name}».')
            return redirect('supply_list')
        else:
            messages.error(request, 'Проверьте корректность полей поставки.')

    supplies = Supply.objects.select_related('supplier').prefetch_related('items__product')[:20]
    suppliers = Supplier.objects.prefetch_related('products').all()
    products = Product.objects.select_related('supplier').all()
    supplier_form = SupplierForm()
    return render(request, 'shop/supply_list.html', {
        'supplies': supplies,
        'suppliers': suppliers,
        'products': products,
        'supplier_form': supplier_form,
        'user_is_admin': True,
    })


@role_assigned_required
def pos_view(request):
    products = Product.objects.select_related('supplier').all()
    if request.method == 'POST':
        product_ids = request.POST.getlist('product_id')
        quantities = request.POST.getlist('quantity')
        payment_method = request.POST.get('payment_method', 'card')

        line_items = []
        for pid, q_raw in zip(product_ids, quantities):
            if not pid:
                continue
            try:
                qty = int(q_raw or 0)
            except ValueError:
                qty = 0
            if qty > 0:
                line_items.append((int(pid), qty))

        if not line_items:
            messages.error(request, 'Добавьте хотя бы один товар с количеством больше 0.')
            return redirect('pos')

        merged = {}
        for pid, qty in line_items:
            merged[pid] = merged.get(pid, 0) + qty

        with transaction.atomic():
            product_map = {p.id: p for p in Product.objects.filter(id__in=merged.keys())}
            for pid, qty in merged.items():
                product = product_map.get(pid)
                if not product:
                    messages.error(request, f'Товар с ID {pid} не найден.')
                    return redirect('pos')
                if product.stock < qty:
                    messages.error(
                        request,
                        f'Недостаточно товара «{product.name}» на складе (доступно {product.stock} шт., нужно {qty} шт.).'
                    )
                    return redirect('pos')

            total = Decimal('0.00')
            sale = Sale.objects.create(
                cashier=request.user,
                payment_method=payment_method,
                total_amount=Decimal('0.00'),
            )
            for pid, qty in merged.items():
                product = product_map[pid]
                line_total = product.selling_price * qty
                total += line_total
                SaleItem.objects.create(
                    sale=sale,
                    product=product,
                    quantity=qty,
                    price=product.selling_price,
                    cost_price=product.purchase_price,
                )
                product.stock -= qty
                product.save()
            sale.total_amount = total
            sale.save()

        messages.success(request, f'Чек №{sale.id} пробит на сумму {total} ₽.')
        return redirect(f"/pos/?receipt={sale.id}")

    receipt_id = request.GET.get('receipt')
    last_receipt = None
    if receipt_id and receipt_id.isdigit():
        last_receipt = Sale.objects.select_related('cashier').prefetch_related('items__product').filter(pk=int(receipt_id)).first()

    recent_sales = Sale.objects.select_related('cashier').prefetch_related('items__product')[:15]
    return render(request, 'shop/pos.html', {
        'products': products,
        'recent_sales': recent_sales,
        'last_receipt': last_receipt,
        'user_is_admin': is_admin(request.user),
    })


@role_assigned_required
def receipt_print(request, pk):
    sale = get_object_or_404(
        Sale.objects.select_related('cashier').prefetch_related('items__product'),
        pk=pk,
    )
    lines = [
        {
            'name': item.product.name,
            'quantity': item.quantity,
            'price': item.price,
            'subtotal': item.price * item.quantity,
        }
        for item in sale.items.all()
    ]
    return render(request, 'shop/receipt_print.html', {
        'sale': sale,
        'lines': lines,
    })


@admin_required
def reports_view(request):
    sales = Sale.objects.select_related('cashier').prefetch_related('items__product')[:50]
    items = SaleItem.objects.select_related('product', 'sale')
    revenue = sum((i.price * i.quantity for i in items), Decimal('0.00'))
    cost = sum((i.cost_price * i.quantity for i in items), Decimal('0.00'))
    profit = revenue - cost
    low_stock_products = Product.objects.filter(stock__lt=F('min_stock'))

    return render(request, 'shop/reports.html', {
        'revenue': revenue,
        'cost': cost,
        'profit': profit,
        'total_sales': Sale.objects.count(),
        'sales': sales,
        'low_stock_products': low_stock_products,
        'user_is_admin': True,
        'generated_at': timezone.localtime(),
    })


@admin_required
def users_list(request):
    pending_users = AuthUser.objects.select_related('profile').filter(profile__role='pending').order_by('-date_joined')
    all_users = AuthUser.objects.select_related('profile').exclude(profile__role='pending').order_by('id')
    return render(request, 'shop/users_list.html', {
        'pending_users': pending_users,
        'users': all_users,
        'user_is_admin': True,
    })


@admin_required
def user_role_edit(request, pk):
    target_user = get_object_or_404(AuthUser, pk=pk)
    profile, _ = UserProfile.objects.get_or_create(user=target_user, defaults={'role': 'pending'})
    initial_role = profile.role if profile.role in ('admin', 'cashier') else 'cashier'
    form = RoleEditForm(request.POST or None, initial={'role': initial_role})
    if request.method == 'POST' and form.is_valid():
        new_role = form.cleaned_data['role']
        profile.role = new_role
        profile.save()
        target_user.is_staff = (new_role == 'admin' or target_user.is_superuser)
        target_user.save()
        messages.success(request, f'Пользователю «{target_user.username}» назначена роль «{profile.get_role_display()}».')
        return redirect('users_list')
    return render(request, 'shop/user_role_form.html', {
        'form': form,
        'target_user': target_user,
        'user_is_admin': True,
    })


@admin_required
def user_delete(request, pk):
    target_user = get_object_or_404(AuthUser, pk=pk)
    if target_user.pk == request.user.pk:
        messages.error(request, 'Нельзя удалить собственный аккаунт.')
        return redirect('users_list')
    if request.method == 'POST':
        username = target_user.username
        try:
            target_user.delete()
            messages.success(request, f'Пользователь «{username}» удалён.')
        except Exception:
            messages.error(request, f'Нельзя удалить «{username}»: по пользователю есть история продаж.')
        return redirect('users_list')
    return render(request, 'shop/user_confirm_delete.html', {
        'target_user': target_user,
        'user_is_admin': True,
    })
