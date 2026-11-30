from decimal import Decimal
from django.shortcuts import render, get_object_or_404, redirect
from django.views.decorators.http import require_POST
from .models import Category, Product
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required


def _get_cart(request):
    return request.session.get('cart', {})


def _save_cart(request, cart):
    request.session['cart'] = cart
    request.session.modified = True


def _get_favorites(request):
    return request.session.get('favorites', [])


def _save_favorites(request, favorites):
    request.session['favorites'] = favorites
    request.session.modified = True


def index(request, category_slug=None):
    category = None
    categories = Category.objects.all()
    products = Product.objects.filter(available=True)
    if category_slug:
        category = get_object_or_404(Category, slug=category_slug)
        products = products.filter(category=category)
    return render(request, 'catalog/index.html', {
        'categories': categories,
        'category': category,
        'products': products,
        'favorites': _get_favorites(request),
    })


def product_detail(request, product_id):
    product = get_object_or_404(Product, id=product_id, available=True)
    return render(request, 'catalog/product_detail.html', {
        'product': product,
        'favorites': _get_favorites(request),
    })

@login_required(login_url='catalog:login')
@require_POST
def add_to_cart(request, product_id):
    product = get_object_or_404(Product, id=product_id, available=True)
    cart = _get_cart(request)
    key = str(product.id)
    cart[key] = cart.get(key, 0) + 1
    _save_cart(request, cart)
    return redirect(request.META.get('HTTP_REFERER', 'catalog:index'))

@login_required(login_url='catalog:login')
@require_POST
def update_cart(request, product_id):
    cart = _get_cart(request)
    key = str(product_id)
    try:
        qty = int(request.POST.get('quantity', 1))
    except (TypeError, ValueError):
        qty = 1
    if qty > 0:
        cart[key] = qty
    else:
        cart.pop(key, None)
    _save_cart(request, cart)
    return redirect('catalog:cart')

@login_required(login_url='catalog:login')
@require_POST
def remove_from_cart(request, product_id):
    cart = _get_cart(request)
    cart.pop(str(product_id), None)
    _save_cart(request, cart)
    return redirect('catalog:cart')

@login_required(login_url='catalog:login')
def cart_view(request):
    cart = _get_cart(request)
    products = Product.objects.filter(id__in=cart.keys())
    items = []
    total = Decimal('0')
    for p in products:
        qty = cart.get(str(p.id), 0)
        subtotal = p.price * qty
        total += subtotal
        items.append({'product': p, 'quantity': qty, 'subtotal': subtotal})
    return render(request, 'catalog/cart.html', {'items': items, 'total': total})


@require_POST
def toggle_favorite(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    favorites = _get_favorites(request)
    if product.id in favorites:
        favorites.remove(product.id)
    else:
        favorites.append(product.id)
    _save_favorites(request, favorites)
    return redirect(request.META.get('HTTP_REFERER', 'catalog:index'))


def favorites_view(request):
    favorites = _get_favorites(request)
    products = Product.objects.filter(id__in=favorites, available=True)
    return render(request, 'catalog/favorites.html', {
        'products': products,
        'favorites': favorites,
    })
def register_view(request):
    next_url = request.GET.get('next') or request.POST.get('next')

    if request.method == 'POST':
        name = request.POST.get('name')
        last_name = request.POST.get('last_name')
        email = request.POST.get('email')
        password = request.POST.get('password')
        
        if User.objects.filter(username=email).exists():
            return render(request, 'catalog/register.html', {'error': 'Пользователь с таким email уже существует.'})
        
        user = User.objects.create_user(username=email, email=email, password=password, first_name=name, last_name=last_name)
        login(request, user)
        
        if next_url:
            if 'cart/add' in next_url:
                return redirect('catalog:cart')
            return redirect(next_url)
        return redirect('catalog:index')
    return render(request, 'catalog/register.html')


def login_view(request):
    next_url = request.GET.get('next') or request.POST.get('next')

    if request.method == 'POST':
        email = request.POST.get('email')
        password = request.POST.get('password')
        user = authenticate(request, username=email, password=password)
        
        if user is not None:
            login(request, user)
            if not request.POST.get('remember_me'):
                request.session.set_expiry(0)
                
            if next_url:
                if 'cart/add' in next_url:
                    return redirect('catalog:cart')
                return redirect(next_url)
            return redirect('catalog:index')
        else:
            return render(request, 'catalog/login.html', {'error': 'Неверный email или пароль.'})
    return render(request, 'catalog/login.html')

def logout_view(request):
    logout(request)
    return redirect('catalog:index')