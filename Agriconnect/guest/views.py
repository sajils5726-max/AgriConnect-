from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from farmer.models import Category, Product
from user.models import CustomUser, Feedback

def home_view(request):
    categories = Category.objects.all()[:6]
    featured_products = Product.objects.filter(is_active=True).select_related('farmer', 'category')[:6]
    
    if request.method == 'POST':
        # Feedback form submission from guest
        name = request.POST.get('name')
        email = request.POST.get('email')
        message = request.POST.get('message')
        
        if message:
            user = request.user if request.user.is_authenticated else None
            Feedback.objects.create(
                user=user,
                name=name,
                email=email,
                message=message
            )
            messages.success(request, "Thank you for your feedback! We will review it.")
        else:
            messages.error(request, "Feedback message cannot be empty.")
            
        return redirect('guest:home')
        
    return render(request, 'guest/home.html', {
        'categories': categories,
        'featured_products': featured_products
    })

def browse_view(request):
    query = request.GET.get('q', '')
    category_id = request.GET.get('category', '')
    price_min = request.GET.get('price_min', '')
    price_max = request.GET.get('price_max', '')
    farmer_id = request.GET.get('farmer', '')
    location = request.GET.get('location', '')
    
    products = Product.objects.filter(is_active=True).select_related('farmer', 'category')
    
    if query:
        products = products.filter(name__icontains=query)
    if category_id:
        products = products.filter(category_id=category_id)
    if farmer_id:
        products = products.filter(farmer_id=farmer_id)
    if location:
        products = products.filter(farmer__address__icontains=location)
    if price_min:
        try:
            products = products.filter(price__gte=float(price_min))
        except ValueError:
            pass
    if price_max:
        try:
            products = products.filter(price__lte=float(price_max))
        except ValueError:
            pass
            
    categories = Category.objects.all()
    farmers = CustomUser.objects.filter(role='farmer', is_verified=True)
    
    return render(request, 'guest/browse.html', {
        'products': products,
        'categories': categories,
        'farmers': farmers,
        'query': query,
        'selected_category': category_id,
        'selected_farmer': farmer_id,
        'price_min': price_min,
        'price_max': price_max,
        'location': location
    })

def farmer_detail_view(request, farmer_id):
    farmer = get_object_or_404(CustomUser, id=farmer_id, role='farmer', is_verified=True)
    products = Product.objects.filter(farmer=farmer, is_active=True)
    return render(request, 'guest/farmer_detail.html', {
        'farmer': farmer,
        'products': products
    })
