from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from .models import Product


def signup_view(request):
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')
        confirm_password = request.POST.get('confirm_password', '')

        if not username or not email or not password:
            messages.error(request, 'Please fill in all fields.')
        elif password != confirm_password:
            messages.error(request, 'Passwords do not match.')
        elif User.objects.filter(username=username).exists():
            messages.error(request, 'Username already exists.')
        elif User.objects.filter(email=email).exists():
            messages.error(request, 'Email already exists.')
        else:
            User.objects.create_user(
                username=username,
                email=email,
                password=password
            )
            messages.success(request, 'Account created. Please sign in.')
            return redirect('signin')

    return render(request, 'products/signup.html')


def signin_view(request):
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        user = authenticate(request, username=username, password=password)

        if user is not None:
            login(request, user)
            return redirect('product_list')

        messages.error(request, 'Invalid username or password.')

    return render(request, 'products/signin.html')


@login_required
def signout_view(request):
    if request.method == 'POST':
        logout(request)
        messages.success(request, 'You have signed out.')
    return redirect('signin')


@login_required
def product_list(request):
    products = Product.objects.all()

    search = request.GET.get('search', '').strip()
    category = request.GET.get('category', '').strip()

    if search:
        products = products.filter(
            Q(product_name__icontains=search) |
            Q(description__icontains=search)
        )

    if category:
        products = products.filter(category=category)

    context = {
        'products': products,
        'search': search,
        'selected_category': category,
        'categories': Product.CATEGORY_CHOICES,
        'total_products': Product.objects.count(),
        'available_products': Product.objects.filter(
            availability='Available'
        ).count(),
        'unavailable_products': Product.objects.filter(
            availability='Unavailable'
        ).count(),
        'total_categories': Product.objects.values('category').distinct().count(),
    }

    return render(request, 'products/product_list.html', context)


def save_product_from_post(request, product):
    product.product_name = request.POST.get('product_name', '').strip()
    product.category = request.POST.get('category', '')
    product.description = request.POST.get('description', '').strip()
    product.availability = request.POST.get('availability', 'Available')

    try:
        product.price = Decimal(request.POST.get('price', '0'))
        if product.price < 0:
            raise InvalidOperation
    except (InvalidOperation, ValueError):
        raise ValueError('Enter a valid non-negative price.')

    if not product.product_name:
        raise ValueError('Product name is required.')

    valid_categories = dict(Product.CATEGORY_CHOICES)
    if product.category not in valid_categories:
        raise ValueError('Please select a valid category.')

    valid_availability = dict(Product.AVAILABILITY_CHOICES)
    if product.availability not in valid_availability:
        raise ValueError('Please select a valid availability.')

    uploaded_image = request.FILES.get('image')
    if uploaded_image:
        product.image = uploaded_image

    product.full_clean()
    product.save()


@login_required
def product_create(request):
    if request.method == 'POST':
        product = Product()

        try:
            save_product_from_post(request, product)
            messages.success(request, 'Product added successfully.')
            return redirect('product_list')
        except (ValueError, ValidationError) as error:
            messages.error(request, str(error))

    return render(request, 'products/product_form.html', {
        'page_title': 'Add New Product',
        'button_text': 'Add Product',
        'categories': Product.CATEGORY_CHOICES,
        'availability_choices': Product.AVAILABILITY_CHOICES,
    })


@login_required
def product_detail(request, pk):
    product = get_object_or_404(Product, pk=pk)
    return render(request, 'products/product_detail.html', {
        'product': product
    })


@login_required
def product_update(request, pk):
    product = get_object_or_404(Product, pk=pk)

    if request.method == 'POST':
        try:
            save_product_from_post(request, product)
            messages.success(request, 'Product updated successfully.')
            return redirect('product_detail', pk=product.pk)
        except (ValueError, ValidationError) as error:
            messages.error(request, str(error))

    return render(request, 'products/product_form.html', {
        'product': product,
        'page_title': 'Edit Product',
        'button_text': 'Save Changes',
        'categories': Product.CATEGORY_CHOICES,
        'availability_choices': Product.AVAILABILITY_CHOICES,
    })


@login_required
def product_delete(request, pk):
    product = get_object_or_404(Product, pk=pk)

    if request.method == 'POST':
        if product.image:
            product.image.delete(save=False)
        product.delete()
        messages.success(request, 'Product deleted successfully.')
        return redirect('product_list')

    return redirect('product_detail', pk=pk)