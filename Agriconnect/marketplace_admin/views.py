from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from user.models import CustomUser, Complaint, Feedback, Notification
from farmer.models import Category, Product
from coustomer.models import Order, OrderItem
from django.db.models import Sum, Count
from django.utils import timezone

def admin_required(view_func):
    @login_required
    def _wrapped_view(request, *args, **kwargs):
        if request.user.role != 'admin' and not request.user.is_superuser:
            messages.error(request, "Access denied. Only Administrators are allowed.")
            return redirect('guest:home')
        return view_func(request, *args, **kwargs)
    return _wrapped_view

@admin_required
def dashboard_view(request):
    # Metrics
    farmers_count = CustomUser.objects.filter(role='farmer').count()
    customers_count = CustomUser.objects.filter(role='customer').count()
    delivery_count = CustomUser.objects.filter(role='delivery').count()
    products_count = Product.objects.all().count()
    orders_count = Order.objects.all().count()
    
    completed_orders = Order.objects.filter(status='delivered')
    total_sales = completed_orders.aggregate(Sum('total_price'))['total_price__sum'] or 0.00
    
    pending_verifications = CustomUser.objects.filter(role__in=['farmer', 'delivery'], is_verified=False)
    pending_complaints = Complaint.objects.filter(status='pending')
    
    return render(request, 'admin/dashboard.html', {
        'farmers_count': farmers_count,
        'customers_count': customers_count,
        'delivery_count': delivery_count,
        'products_count': products_count,
        'orders_count': orders_count,
        'total_sales': total_sales,
        'pending_verifications': pending_verifications,
        'pending_complaints': pending_complaints
    })

@admin_required
def manage_users_view(request):
    users = CustomUser.objects.exclude(role='admin').order_by('role', '-created_at')
    
    # Get list of verified delivery agents for assignment
    delivery_agents = CustomUser.objects.filter(role='delivery', is_verified=True)
    
    # We can also manage orders here or in a separate tab. Let's send orders too.
    unassigned_orders = Order.objects.filter(status='ready', delivery_agent=None)
    assigned_orders = Order.objects.exclude(delivery_agent=None).order_by('-created_at')
    
    return render(request, 'admin/users.html', {
        'users': users,
        'delivery_agents': delivery_agents,
        'unassigned_orders': unassigned_orders,
        'assigned_orders': assigned_orders
    })

@admin_required
def verify_user_action(request, user_id):
    if request.method == 'POST':
        user = get_object_or_404(CustomUser, id=user_id)
        user.is_verified = True
        user.save()
        messages.success(request, f"User {user.username} registration verified successfully.")
    return redirect('marketplace_admin:manage_users')

@admin_required
def toggle_user_action(request, user_id):
    if request.method == 'POST':
        user = get_object_or_404(CustomUser, id=user_id)
        user.is_active = not user.is_active
        user.save()
        status_str = "unblocked" if user.is_active else "blocked"
        messages.success(request, f"User {user.username} has been {status_str}.")
    return redirect('marketplace_admin:manage_users')

@admin_required
def manage_categories_view(request):
    categories = Category.objects.all()
    if request.method == 'POST':
        name = request.POST.get('name')
        description = request.POST.get('description')
        image = request.FILES.get('image')
        
        if name:
            Category.objects.create(name=name, description=description, image=image)
            messages.success(request, f"Category '{name}' created successfully.")
        else:
            messages.error(request, "Category name is required.")
        return redirect('marketplace_admin:manage_categories')
        
    return render(request, 'admin/categories.html', {'categories': categories})

@admin_required
def edit_category_view(request, cat_id):
    category = get_object_or_404(Category, id=cat_id)
    if request.method == 'POST':
        category.name = request.POST.get('name')
        category.description = request.POST.get('description')
        if request.FILES.get('image'):
            category.image = request.FILES.get('image')
        category.save()
        messages.success(request, "Category updated successfully.")
        return redirect('marketplace_admin:manage_categories')
    return render(request, 'admin/edit_category.html', {'category': category})

@admin_required
def delete_category_action(request, cat_id):
    if request.method == 'POST':
        category = get_object_or_404(Category, id=cat_id)
        category.delete()
        messages.success(request, "Category deleted successfully.")
    return redirect('marketplace_admin:manage_categories')

@admin_required
def manage_complaints_view(request):
    complaints = Complaint.objects.all().select_related('user').order_by('-created_at')
    feedbacks = Feedback.objects.all().select_related('user').order_by('-created_at')
    
    if request.method == 'POST':
        complaint_id = request.POST.get('complaint_id')
        notes = request.POST.get('resolution_notes')
        
        complaint = get_object_or_404(Complaint, id=complaint_id)
        complaint.status = 'resolved'
        complaint.resolution_notes = notes
        complaint.resolved_at = timezone.now()
        complaint.save()
        
        messages.success(request, f"Complaint #{complaint.id} resolved successfully.")
        return redirect('marketplace_admin:manage_complaints')
        
    return render(request, 'admin/complaints.html', {
        'complaints': complaints,
        'feedbacks': feedbacks
    })

@admin_required
def assign_delivery_action(request, order_id):
    if request.method == 'POST':
        agent_id = request.POST.get('delivery_agent_id')
        order = get_object_or_404(Order, id=order_id)
        agent = get_object_or_404(CustomUser, id=agent_id, role='delivery', is_verified=True)
        
        order.delivery_agent = agent
        order.delivery_accepted = None  # Reset acceptance decision
        order.status = 'ready'  # ensure it stays/becomes ready
        order.save()
        
        # Notify the buyer
        Notification.objects.create(
            user=order.customer,
            message=f"Order #{order.id} has been assigned to delivery agent {agent.username}."
        )
        # Notify the delivery agent
        Notification.objects.create(
            user=agent,
            message=f"You have been assigned to deliver Order #{order.id}. Please accept or reject."
        )
        
        messages.success(request, f"Order #{order.id} assigned to courier {agent.username}.")
    return redirect('marketplace_admin:manage_users')

@admin_required
def reports_view(request):
    # Aggregated metrics for printable report
    total_sales = Order.objects.filter(status='delivered').aggregate(Sum('total_price'))['total_price__sum'] or 0.00
    total_orders = Order.objects.count()
    completed_orders_count = Order.objects.filter(status='delivered').count()
    cancelled_orders_count = Order.objects.filter(status='cancelled').count()
    
    category_sales = OrderItem.objects.filter(order__status='delivered').values('product__category__name').annotate(
        sales=Sum('price'), count=Count('id')
    ).order_by('-sales')
    
    farmer_performance = Order.objects.filter(status='delivered').values('farmer__username').annotate(
        sales=Sum('total_price'), orders=Count('id')
    ).order_by('-sales')
    
    return render(request, 'admin/reports.html', {
        'total_sales': total_sales,
        'total_orders': total_orders,
        'completed_orders_count': completed_orders_count,
        'cancelled_orders_count': cancelled_orders_count,
        'category_sales': category_sales,
        'farmer_performance': farmer_performance,
        'report_date': timezone.now()
    })

@admin_required
def manage_products_view(request):
    products = Product.objects.all().select_related('farmer', 'category').order_by('-created_at')
    
    if request.method == 'POST':
        product_id = request.POST.get('product_id')
        action = request.POST.get('action')
        product = get_object_or_404(Product, id=product_id)
        
        if action == 'toggle':
            product.is_active = not product.is_active
            product.save()
            status_str = "activated" if product.is_active else "deactivated"
            messages.success(request, f"Product '{product.name}' has been {status_str}.")
        elif action == 'delete':
            product_name = product.name
            product.delete()
            messages.success(request, f"Product '{product_name}' has been deleted.")
        return redirect('marketplace_admin:manage_products')
        
    return render(request, 'admin/products.html', {'products': products})

@admin_required
def manage_orders_view(request):
    orders = Order.objects.all().select_related('customer', 'farmer', 'delivery_agent').order_by('-created_at')
    return render(request, 'admin/orders_list.html', {'orders': orders})
