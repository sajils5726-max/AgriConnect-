from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from farmer.models import Product, Message as FarmerQuery
from .models import CartItem, Order, OrderItem, Review
from user.models import Complaint, Feedback, Notification
import random

def customer_required(view_func):
    @login_required
    def _wrapped_view(request, *args, **kwargs):
        if request.user.role != 'customer':
            messages.error(request, "Access denied. Only customers are allowed.")
            return redirect('guest:home')
        return view_func(request, *args, **kwargs)
    return _wrapped_view

@customer_required
def browse_products_view(request):
    # Simply redirect customer to the main guest browse view but with customer context
    return redirect('guest:browse')

@customer_required
def cart_view(request):
    cart_items = CartItem.objects.filter(customer=request.user).select_related('product')
    total = sum(item.total_price() for item in cart_items)
    return render(request, 'customer/cart.html', {
        'cart_items': cart_items,
        'total': total
    })

@customer_required
def add_to_cart_view(request, product_id):
    if request.method == 'POST':
        product = get_object_or_404(Product, id=product_id, is_active=True)
        
        # Check stock
        if product.stock <= 0:
            messages.error(request, "Sorry, this product is currently out of stock.")
            return redirect(request.META.get('HTTP_REFERER', 'guest:browse'))
            
        cart_item, created = CartItem.objects.get_or_create(customer=request.user, product=product)
        if not created:
            cart_item.quantity += 1
            cart_item.save()
            
        messages.success(request, f"{product.name} added to your cart.")
        return redirect(request.META.get('HTTP_REFERER', 'guest:browse'))
    return redirect('guest:browse')

@customer_required
def update_cart_view(request, item_id, action):
    cart_item = get_object_or_404(CartItem, id=item_id, customer=request.user)
    if action == 'increase':
        # Check stock limits
        if cart_item.quantity < cart_item.product.stock:
            cart_item.quantity += 1
            cart_item.save()
        else:
            messages.warning(request, f"Cannot add more. Only {cart_item.product.stock} units available.")
    elif action == 'decrease':
        if cart_item.quantity > 1:
            cart_item.quantity -= 1
            cart_item.save()
        else:
            cart_item.delete()
            messages.info(request, "Item removed from cart.")
    return redirect('coustomer:cart')

@customer_required
def remove_from_cart_view(request, item_id):
    cart_item = get_object_or_404(CartItem, id=item_id, customer=request.user)
    cart_item.delete()
    messages.success(request, "Item removed from cart.")
    return redirect('coustomer:cart')

@customer_required
def checkout_view(request):
    cart_items = CartItem.objects.filter(customer=request.user).select_related('product')
    if not cart_items.exists():
        messages.error(request, "Your cart is empty.")
        return redirect('guest:browse')
        
    total = sum(item.total_price() for item in cart_items)
    
    if request.method == 'POST':
        delivery_name = request.POST.get('delivery_name')
        delivery_phone = request.POST.get('delivery_phone')
        delivery_address = request.POST.get('delivery_address')
        payment_method = request.POST.get('payment_method')
        
        # Save order details in session temporarily for checkout/payment flows
        request.session['checkout_info'] = {
            'delivery_name': delivery_name,
            'delivery_phone': delivery_phone,
            'delivery_address': delivery_address,
            'payment_method': payment_method
        }
        
        if payment_method == 'online':
            return redirect('coustomer:payment')
        else:
            # Place Cash on Delivery order immediately
            create_orders(request, 'cod')
            messages.success(request, "Order placed successfully (Cash on Delivery)!")
            return redirect('coustomer:track_orders')
            
    return render(request, 'customer/checkout.html', {
        'cart_items': cart_items,
        'total': total
    })

@customer_required
def payment_view(request):
    checkout_info = request.session.get('checkout_info')
    if not checkout_info:
        messages.error(request, "Invalid checkout request.")
        return redirect('coustomer:checkout')
        
    cart_items = CartItem.objects.filter(customer=request.user).select_related('product')
    total = sum(item.total_price() for item in cart_items)
    
    if request.method == 'POST':
        # Simulate payment gateway approval
        card_number = request.POST.get('card_number')
        card_cvv = request.POST.get('cvv')
        
        if card_number and card_cvv:
            create_orders(request, 'online', payment_status='paid')
            # Clear session checkout cache
            del request.session['checkout_info']
            messages.success(request, "Payment successful! Order processed.")
            return redirect('coustomer:track_orders')
        else:
            messages.error(request, "Payment failed. Please provide card credentials.")
            
    return render(request, 'customer/payment.html', {'total': total})

def create_orders(request, payment_method, payment_status='pending'):
    checkout_info = request.session.get('checkout_info')
    cart_items = CartItem.objects.filter(customer=request.user).select_related('product')
    
    # We must split orders by farmer, so each farmer manages their own delivery order
    # Group items by farmer
    farmer_items = {}
    for item in cart_items:
        farmer = item.product.farmer
        if farmer not in farmer_items:
            farmer_items[farmer] = []
        farmer_items[farmer].append(item)
        
    for farmer, items in farmer_items.items():
        total_price = sum(item.total_price() for item in items)
        
        # Generate delivery code
        delivery_code = str(random.randint(100000, 999999))
        
        order = Order.objects.create(
            customer=request.user,
            farmer=farmer,
            total_price=total_price,
            payment_status=payment_status,
            payment_method=payment_method,
            delivery_name=checkout_info['delivery_name'],
            delivery_phone=checkout_info['delivery_phone'],
            delivery_address=checkout_info['delivery_address'],
            delivery_code=delivery_code
        )
        
        for item in items:
            OrderItem.objects.create(
                order=order,
                product=item.product,
                product_name=item.product.name,
                price=item.product.price,
                quantity=item.quantity
            )
            # Deduct stock
            item.product.stock -= item.quantity
            item.product.save()
            
        # Notify the farmer
        Notification.objects.create(
            user=farmer,
            message=f"You have received a new order #{order.id} from customer {request.user.username}."
        )
            
    # Clear cart
    cart_items.delete()

@customer_required
def track_orders_view(request):
    orders = Order.objects.filter(customer=request.user).order_by('-created_at')
    return render(request, 'customer/track.html', {'orders': orders})

@customer_required
def order_cancel_view(request, order_id):
    order = get_object_or_404(Order, id=order_id, customer=request.user)
    if order.status == 'pending':
        # Restock items
        for item in order.items.all():
            if item.product:
                item.product.stock += item.quantity
                item.product.save()
        order.status = 'cancelled'
        order.save()
        
        # Notify the farmer
        Notification.objects.create(
            user=order.farmer,
            message=f"Order #{order.id} was cancelled by customer {request.user.username}."
        )
        messages.success(request, "Order cancelled successfully.")
    else:
        messages.error(request, "This order cannot be cancelled anymore.")
    return redirect('coustomer:track_orders')

@customer_required
def add_review_view(request, product_id):
    if request.method == 'POST':
        product = get_object_or_404(Product, id=product_id)
        rating = request.POST.get('rating')
        comment = request.POST.get('comment')
        
        Review.objects.create(
            customer=request.user,
            product=product,
            rating=rating,
            comment=comment
        )
        messages.success(request, "Review submitted successfully.")
    return redirect(request.META.get('HTTP_REFERER', 'guest:browse'))

@customer_required
def support_view(request):
    complaints = Complaint.objects.filter(user=request.user).order_by('-created_at')
    
    if request.method == 'POST':
        # Support ticket submit
        action_type = request.POST.get('action_type')
        if action_type == 'complaint':
            title = request.POST.get('title')
            description = request.POST.get('description')
            
            Complaint.objects.create(
                user=request.user,
                title=title,
                description=description
            )
            messages.success(request, "Complaint ticket submitted to Admin.")
        elif action_type == 'feedback':
            message = request.POST.get('message')
            Feedback.objects.create(
                user=request.user,
                name=request.user.username,
                email=request.user.email,
                message=message
            )
            messages.success(request, "Feedback sent successfully.")
        elif action_type == 'query':
            product_id = request.POST.get('product_id')
            query_text = request.POST.get('query_text')
            product = get_object_or_404(Product, id=product_id)
            
            FarmerQuery.objects.create(
                sender=request.user,
                receiver=product.farmer,
                product=product,
                message=query_text
            )
            messages.success(request, "Query sent directly to Farmer.")
            
        return redirect('coustomer:support')
        
    # Get products user has purchased to allow them to ask questions or review
    orders = Order.objects.filter(customer=request.user, status='delivered')
    purchased_products = Product.objects.filter(
        id__in=OrderItem.objects.filter(order__in=orders).values_list('product_id', flat=True)
    ).distinct()
    
    # Get all products for querying
    all_products = Product.objects.filter(is_active=True).select_related('farmer')
    
    return render(request, 'customer/support.html', {
        'complaints': complaints,
        'purchased_products': purchased_products,
        'all_products': all_products
    })
