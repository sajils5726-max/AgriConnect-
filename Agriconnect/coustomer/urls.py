from django.urls import path
from . import views

app_name = 'coustomer'
urlpatterns = [
    path('shop/', views.browse_products_view, name='browse_products'),
    path('cart/', views.cart_view, name='cart'),
    path('cart/add/<int:product_id>/', views.add_to_cart_view, name='add_to_cart'),
    path('cart/update/<int:item_id>/<str:action>/', views.update_cart_view, name='update_cart'),
    path('cart/remove/<int:item_id>/', views.remove_from_cart_view, name='remove_from_cart'),
    path('checkout/', views.checkout_view, name='checkout'),
    path('payment/', views.payment_view, name='payment'),
    path('track/', views.track_orders_view, name='track_orders'),
    path('order/cancel/<int:order_id>/', views.order_cancel_view, name='order_cancel'),
    path('review/<int:product_id>/', views.add_review_view, name='add_review'),
    path('support/', views.support_view, name='support'),
]
