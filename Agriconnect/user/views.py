from django.shortcuts import render, redirect
from django.contrib.auth import login as auth_login, logout as auth_logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import CustomUser, Complaint, Feedback, Notification
from farmer.models import Category
from django.db.models import Sum

def register_view(request):
    if request.user.is_authenticated:
        return redirect('guest:home')
        
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')
        role = request.POST.get('role')
        phone = request.POST.get('phone')
        address = request.POST.get('address')
        profile_picture = request.FILES.get('profile_picture')
        
        if not username or not email or not password or not role:
            messages.error(request, "All required fields must be filled.")
            return render(request, 'user/register.html')
            
        if password != confirm_password:
            messages.error(request, "Passwords do not match.")
            return render(request, 'user/register.html')
            
        if CustomUser.objects.filter(username=username).exists():
            messages.error(request, "Username is already taken.")
            return render(request, 'user/register.html')
            
        if CustomUser.objects.filter(email=email).exists():
            messages.error(request, "Email is already registered.")
            return render(request, 'user/register.html')
            
        # Create user
        user = CustomUser.objects.create_user(
            username=username,
            email=email,
            password=password,
            role=role,
            phone=phone,
            address=address,
            profile_picture=profile_picture
        )
        
        # Verify all users automatically for convenience
        user.is_verified = True
        user.save()
        auth_login(request, user)
        messages.success(request, f"Welcome to AgriConnect, {user.username}!")
        return redirect('guest:home')
            
    return render(request, 'user/register.html')

def login_view(request):
    if request.user.is_authenticated:
        return redirect('guest:home')
        
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        user = authenticate(request, username=username, password=password)
        if user is not None:
            if user.role != 'customer' and user.role != 'admin' and not user.is_verified:
                messages.error(request, "Your account has not been verified by the Admin yet. Please wait.")
            else:
                auth_login(request, user)
                messages.success(request, f"Welcome back, {user.username}!")
                
                # Redirect based on role
                if user.role == 'admin':
                    return redirect('marketplace_admin:dashboard')
                elif user.role == 'farmer':
                    return redirect('farmer:dashboard')
                elif user.role == 'delivery':
                    return redirect('delivery:dashboard')
                else:
                    return redirect('guest:home')
        else:
            messages.error(request, "Invalid username or password.")
            
    return render(request, 'user/login.html')

def logout_view(request):
    auth_logout(request)
    messages.success(request, "Logged out successfully.")
    return redirect('guest:home')

@login_required
def profile_view(request):
    if request.method == 'POST':
        user = request.user
        user.email = request.POST.get('email', user.email)
        user.phone = request.POST.get('phone', user.phone)
        user.address = request.POST.get('address', user.address)
        
        if request.FILES.get('profile_picture'):
            user.profile_picture = request.FILES.get('profile_picture')
            
        user.save()
        messages.success(request, "Profile updated successfully.")
        return redirect('user:profile')
        
    return render(request, 'user/profile.html')

@login_required
def notifications_view(request):
    notifications = request.user.notifications.all().order_by('-created_at')
    # Mark all as read
    notifications.filter(is_read=False).update(is_read=True)
    return render(request, 'user/notifications.html', {'notifications': notifications})
