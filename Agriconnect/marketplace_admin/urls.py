from django.urls import path
from . import views

app_name = 'marketplace_admin'
urlpatterns = [
    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('users/', views.manage_users_view, name='manage_users'),
    path('users/verify/<int:user_id>/', views.verify_user_action, name='verify_user'),
    path('users/toggle/<int:user_id>/', views.toggle_user_action, name='toggle_user'),
    path('users/assign/<int:order_id>/', views.assign_delivery_action, name='assign_delivery'),
    path('categories/', views.manage_categories_view, name='manage_categories'),
    path('categories/<int:cat_id>/edit/', views.edit_category_view, name='edit_category'),
    path('categories/<int:cat_id>/delete/', views.delete_category_action, name='delete_category'),
    path('complaints/', views.manage_complaints_view, name='manage_complaints'),
    path('reports/', views.reports_view, name='reports'),
    path('products/', views.manage_products_view, name='manage_products'),
    path('orders/', views.manage_orders_view, name='manage_orders'),
]
