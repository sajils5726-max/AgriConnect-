from django.urls import path
from . import views

app_name = 'farmer'
urlpatterns = [
    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('products/', views.products_view, name='products'),
    path('products/add/', views.product_add_view, name='product_add'),
    path('products/<int:pk>/edit/', views.product_edit_view, name='product_edit'),
    path('products/<int:pk>/delete/', views.product_delete_view, name='product_delete'),
    path('inventory/', views.inventory_view, name='inventory'),
    path('orders/', views.orders_view, name='orders'),
    path('orders/<int:order_id>/<str:action>/', views.order_action_view, name='order_action'),
    path('sales-history/', views.sales_history_view, name='sales_history'),
    path('queries/', views.queries_view, name='queries'),
    path('reviews/', views.reviews_view, name='reviews'),
]
