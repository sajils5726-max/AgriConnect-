from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import Category, Product, Message
from coustomer.models import Order, OrderItem, Review
from django.db.models import Sum, Avg
from user.models import Notification, CustomUser

def farmer_required(view_func):
    @login_required
    def _wrapped_view(request, *args, **kwargs):
        if request.user.role != 'farmer':
            messages.error(request, "Access denied. Only farmers are allowed.")
            return redirect('guest:home')
        if not request.user.is_verified:
            return render(request, 'farmer/unverified.html')
        return view_func(request, *args, **kwargs)
    return _wrapped_view

@farmer_required
def dashboard_view(request):
    products_count = Product.objects.filter(farmer=request.user).count()
    pending_orders = Order.objects.filter(farmer=request.user, status='pending')
    active_orders_count = Order.objects.filter(farmer=request.user).exclude(status__in=['delivered', 'cancelled']).count()
    
    # Calculate earnings
    completed_orders = Order.objects.filter(farmer=request.user, status='delivered')
    total_earnings = completed_orders.aggregate(Sum('total_price'))['total_price__sum'] or 0.00
    
    recent_orders = Order.objects.filter(farmer=request.user).order_by('-created_at')[:5]
    
    return render(request, 'farmer/dashboard.html', {
        'products_count': products_count,
        'active_orders_count': active_orders_count,
        'pending_orders_count': pending_orders.count(),
        'total_earnings': total_earnings,
        'recent_orders': recent_orders
    })

@farmer_required
def products_view(request):
    products = Product.objects.filter(farmer=request.user).select_related('category')
    return render(request, 'farmer/products.html', {'products': products})

@farmer_required
def product_add_view(request):
    categories = Category.objects.all()
    if request.method == 'POST':
        name = request.POST.get('name')
        category_id = request.POST.get('category')
        description = request.POST.get('description')
        price = request.POST.get('price')
        unit = request.POST.get('unit')
        stock = request.POST.get('stock')
        image = request.FILES.get('image')
        
        category = get_object_or_404(Category, id=category_id)
        
        Product.objects.create(
            farmer=request.user,
            category=category,
            name=name,
            description=description,
            price=price,
            unit=unit,
            stock=stock,
            image=image
        )
        messages.success(request, "Product added successfully!")
        return redirect('farmer:products')
        
    return render(request, 'farmer/product_form.html', {'categories': categories, 'action': 'Add'})

@farmer_required
def product_edit_view(request, pk):
    product = get_object_or_404(Product, pk=pk, farmer=request.user)
    categories = Category.objects.all()
    if request.method == 'POST':
        product.name = request.POST.get('name')
        category_id = request.POST.get('category')
        product.category = get_object_or_404(Category, id=category_id)
        product.description = request.POST.get('description')
        product.price = request.POST.get('price')
        product.unit = request.POST.get('unit')
        product.stock = request.POST.get('stock')
        product.is_active = 'is_active' in request.POST
        
        if request.FILES.get('image'):
            product.image = request.FILES.get('image')
            
        product.save()
        messages.success(request, "Product updated successfully!")
        return redirect('farmer:products')
        
    return render(request, 'farmer/product_form.html', {'product': product, 'categories': categories, 'action': 'Edit'})

@farmer_required
def product_delete_view(request, pk):
    product = get_object_or_404(Product, pk=pk, farmer=request.user)
    if request.method == 'POST':
        product.delete()
        messages.success(request, "Product deleted successfully.")
        return redirect('farmer:products')
    return render(request, 'farmer/product_confirm_delete.html', {'product': product})

@farmer_required
def inventory_view(request):
    products = Product.objects.filter(farmer=request.user)
    if request.method == 'POST':
        # Quick update stock
        for key, value in request.POST.items():
            if key.startswith('stock_'):
                try:
                    product_id = int(key.replace('stock_', ''))
                    prod = Product.objects.get(pk=product_id, farmer=request.user)
                    prod.stock = float(value)
                    prod.save()
                except (ValueError, Product.DoesNotExist):
                    pass
        messages.success(request, "Inventory updated successfully.")
        return redirect('farmer:inventory')
        
    return render(request, 'farmer/inventory.html', {'products': products})

@farmer_required
def orders_view(request):
    orders = Order.objects.filter(farmer=request.user).order_by('-created_at')
    return render(request, 'farmer/orders.html', {'orders': orders})

@farmer_required
def order_action_view(request, order_id, action):
    order = get_object_or_404(Order, id=order_id, farmer=request.user)
    if action == 'accept' and order.status == 'pending':
        order.status = 'accepted'
        order.save()
        # Notify buyer
        Notification.objects.create(
            user=order.customer,
            message=f"Your order #{order.id} has been accepted by farmer {request.user.username}."
        )
        messages.success(request, "Order accepted successfully.")
    elif action == 'ready' and order.status == 'accepted':
        order.status = 'ready'
        order.save()
        # Notify buyer
        Notification.objects.create(
            user=order.customer,
            message=f"Your order #{order.id} is prepared and ready for delivery pickup."
        )
        # Notify admins that order needs delivery assignment
        admins = CustomUser.objects.filter(role='admin')
        for admin in admins:
            Notification.objects.create(
                user=admin,
                message=f"Order #{order.id} is ready for delivery assignment."
            )
        messages.success(request, "Order marked as ready for delivery.")
    elif action == 'cancel' and order.status in ['pending', 'accepted']:
        order.status = 'cancelled'
        order.save()
        # Notify buyer
        Notification.objects.create(
            user=order.customer,
            message=f"Your order #{order.id} has been cancelled by farmer {request.user.username}."
        )
        messages.success(request, "Order cancelled successfully.")
    return redirect('farmer:orders')

@farmer_required
def sales_history_view(request):
    completed_orders = Order.objects.filter(farmer=request.user, status='delivered').order_by('-created_at')
    total_sales = completed_orders.aggregate(Sum('total_price'))['total_price__sum'] or 0.00
    return render(request, 'farmer/sales.html', {
        'orders': completed_orders,
        'total_sales': total_sales
    })

@farmer_required
def queries_view(request):
    received_messages = Message.objects.filter(receiver=request.user).order_by('-created_at')
    
    # Mark messages as read
    received_messages.filter(is_read=False).update(is_read=True)
    
    if request.method == 'POST':
        # Reply to message
        parent_id = request.POST.get('parent_message_id')
        reply_text = request.POST.get('reply_text')
        
        parent = get_object_or_404(Message, id=parent_id, receiver=request.user)
        Message.objects.create(
            sender=request.user,
            receiver=parent.sender,
            product=parent.product,
            message=reply_text
        )
        messages.success(request, "Reply sent successfully.")
        return redirect('farmer:queries')
        
    return render(request, 'farmer/queries.html', {
        'queries': received_messages
    })

@farmer_required
def reviews_view(request):
    reviews = Review.objects.filter(product__farmer=request.user).select_related('product', 'customer').order_by('-created_at')
    avg_rating = reviews.aggregate(Avg('rating'))['rating__avg'] or 0.0
    avg_rating = round(avg_rating, 1)
    
    return render(request, 'farmer/reviews.html', {
        'reviews': reviews,
        'avg_rating': avg_rating,
        'reviews_count': reviews.count()
    })
