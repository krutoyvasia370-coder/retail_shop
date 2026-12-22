from django.urls import path
from django.contrib.auth import views as auth_views
from . import views
from .forms import LoginForm

urlpatterns = [
    path('login/', auth_views.LoginView.as_view(template_name='shop/login.html', authentication_form=LoginForm), name='login'),
    path('register/', views.register_view, name='register'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('pending/', views.pending_approval, name='pending_approval'),
    path('', views.dashboard, name='dashboard'),
    path('products/', views.product_list, name='product_list'),
    path('products/add/', views.product_create, name='product_create'),
    path('products/<int:pk>/edit/', views.product_edit, name='product_edit'),
    path('supplies/', views.supply_list, name='supply_list'),
    path('supplies/suppliers/add/', views.supplier_create, name='supplier_create'),
    path('supplies/assign/', views.assign_product_supplier, name='assign_product_supplier'),
    path('pos/', views.pos_view, name='pos'),
    path('receipt/<int:pk>/print/', views.receipt_print, name='receipt_print'),
    path('reports/', views.reports_view, name='reports'),
    path('users/', views.users_list, name='users_list'),
    path('users/<int:pk>/edit/', views.user_role_edit, name='user_role_edit'),
    path('users/<int:pk>/delete/', views.user_delete, name='user_delete'),
]
