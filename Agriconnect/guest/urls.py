from django.urls import path
from . import views

app_name = 'guest'
urlpatterns = [
    path('', views.home_view, name='home'),
    path('browse/', views.browse_view, name='browse'),
    path('farmer/<int:farmer_id>/', views.farmer_detail_view, name='farmer_detail'),
]
