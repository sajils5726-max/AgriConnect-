from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from coustomer.models import Order
from user.models import Notification

def delivery_required(view_func):
    @login_required
    def _wrapped_view(request, *args, **kwargs):
        if request.user.role != 'delivery':
            messages.error(request, "Access denied. Only delivery agents are allowed.")
            return redirect('guest:home')
        if not request.user.is_verified:
            return render(request, 'delivery/unverified.html')
        return view_func(request, *args, **kwargs)
    return _wrapped_view

@delivery_required
def dashboard_view(request):
    # Active shipments accepted by this courier
    active_deliveries = Order.objects.filter(
        delivery_agent=request.user, 
        delivery_accepted=True,
        status__in=['ready', 'shipping']
    ).select_related('customer', 'farmer')
    
    # New assigned requests
    delivery_requests = Order.objects.filter(
        delivery_agent=request.user,
        delivery_accepted=None,
        status='ready'
    ).select_related('customer', 'farmer')
    
    if request.method == 'POST':
        order_id = request.POST.get('order_id')
        action = request.POST.get('action')
        order = get_object_or_404(Order, id=order_id, delivery_agent=request.user)
        
        if action == 'pickup' and order.status == 'ready' and order.delivery_accepted == True:
            order.status = 'shipping'
            order.save()
            # Notify Customer
            Notification.objects.create(
                user=order.customer,
                message=f"Your order #{order.id} has been picked up by agent {request.user.username} and is on the way!"
            )
            messages.success(request, f"Order #{order.id} picked up and is out for delivery!")
        elif action == 'complete' and order.status == 'shipping' and order.delivery_accepted == True:
            verification_code = request.POST.get('verification_code')
            if verification_code == order.delivery_code:
                order.status = 'delivered'
                order.payment_status = 'paid'  # COD is paid now, Online was already paid
                order.save()
                # Notify Customer
                Notification.objects.create(
                    user=order.customer,
                    message=f"Your order #{order.id} was successfully delivered by agent {request.user.username}."
                )
                # Notify Farmer
                Notification.objects.create(
                    user=order.farmer,
                    message=f"Order #{order.id} has been delivered and payment processed."
                )
                messages.success(request, f"Order #{order.id} delivery verified and completed successfully!")
            else:
                messages.error(request, f"Invalid delivery verification code for Order #{order.id}.")
                
        return redirect('delivery:dashboard')
        
    return render(request, 'delivery/dashboard.html', {
        'active_deliveries': active_deliveries,
        'delivery_requests': delivery_requests
    })

@delivery_required
def accept_delivery_view(request, order_id):
    order = get_object_or_404(Order, id=order_id, delivery_agent=request.user, delivery_accepted=None)
    order.delivery_accepted = True
    order.save()
    
    # Notify Customer
    Notification.objects.create(
        user=order.customer,
        message=f"Delivery agent {request.user.username} has accepted your delivery request. Status: Preparing pickup."
    )
    
    messages.success(request, f"You have accepted delivery request #{order.id}.")
    return redirect('delivery:dashboard')

@delivery_required
def reject_delivery_view(request, order_id):
    order = get_object_or_404(Order, id=order_id, delivery_agent=request.user, delivery_accepted=None)
    order.delivery_accepted = False
    order.delivery_agent = None
    order.save()
    
    # Notify Admins
    from user.models import CustomUser
    admins = CustomUser.objects.filter(role='admin')
    for admin in admins:
        Notification.objects.create(
            user=admin,
            message=f"Delivery agent {request.user.username} rejected the request for Order #{order.id}."
        )
        
    messages.warning(request, f"You have rejected delivery request #{order.id}.")
    return redirect('delivery:dashboard')

@delivery_required
def reports_view(request):
    completed_deliveries = Order.objects.filter(
        delivery_agent=request.user, 
        status='delivered'
    ).select_related('customer', 'farmer').order_by('-updated_at')
    
    total_deliveries = completed_deliveries.count()
    # Simple earnings metric: $5 flat fee per delivery
    total_earnings = total_deliveries * 5.00
    
    return render(request, 'delivery/reports.html', {
        'deliveries': completed_deliveries,
        'total_deliveries': total_deliveries,
        'total_earnings': total_earnings
    })
