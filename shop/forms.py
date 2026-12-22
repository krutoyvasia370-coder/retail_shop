from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.models import User as AuthUser
from .models import Product, Supplier, UserProfile


class LoginForm(AuthenticationForm):
    username = forms.CharField(
        label='Логин',
        widget=forms.TextInput(attrs={'class': 'form-control', 'autofocus': True}),
    )
    password = forms.CharField(
        label='Пароль',
        widget=forms.PasswordInput(attrs={'class': 'form-control'}),
    )

    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)

    def clean(self):
        username = self.cleaned_data.get('username', '').strip()
        if username and not AuthUser.objects.filter(username=username).exists():
            raise forms.ValidationError('Пользователь не найден.')
        return super().clean()


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = ['name', 'barcode', 'category', 'supplier', 'purchase_price', 'selling_price', 'stock', 'min_stock']
        widgets = {
            field: forms.TextInput(attrs={'class': 'form-control'})
            for field in ['name', 'barcode', 'category']
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['supplier'].widget.attrs.update({'class': 'form-select'})
        for field in ['purchase_price', 'selling_price', 'stock', 'min_stock']:
            self.fields[field].widget.attrs.update({'class': 'form-control'})


class SupplierForm(forms.ModelForm):
    class Meta:
        model = Supplier
        fields = ['name', 'contact']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Например, ООО «Север»'}),
            'contact': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Телефон или email'}),
        }


class RegisterForm(forms.Form):
    username = forms.CharField(
        label='Логин',
        max_length=150,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Придумайте логин'}),
    )
    password1 = forms.CharField(
        label='Пароль',
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Введите пароль'}),
    )
    password2 = forms.CharField(
        label='Повтор пароля',
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Повторите пароль'}),
    )

    def clean_username(self):
        username = self.cleaned_data['username'].strip()
        if AuthUser.objects.filter(username=username).exists():
            raise forms.ValidationError('Пользователь с таким логином уже существует.')
        return username

    def clean(self):
        cleaned_data = super().clean()
        p1 = cleaned_data.get('password1')
        p2 = cleaned_data.get('password2')
        if p1 and p2 and p1 != p2:
            self.add_error('password2', 'Пароли не совпадают.')
        return cleaned_data


class RoleEditForm(forms.Form):
    role = forms.ChoiceField(
        label='Роль пользователя',
        choices=UserProfile.ASSIGNABLE_ROLE_CHOICES,
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
