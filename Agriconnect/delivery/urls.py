from django.urls import path
from . import views

app_name = 'delivery'
urlpatterns = [
    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('reports/', views.reports_view, name='reports'),
    path('orders/<int:order_id>/accept/', views.accept_delivery_view, name='accept_delivery'),
    path('orders/<int:order_id>/reject/', views.reject_delivery_view, name='reject_delivery'),
]
