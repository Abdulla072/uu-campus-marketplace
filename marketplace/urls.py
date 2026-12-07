from django.urls import path
from . import views

urlpatterns = [path('session/', views.session), path('register/', views.register), path('login/', views.sign_in), path('logout/', views.sign_out), path('products/', views.products), path('products/<int:pk>/', views.product), path('wishlist/', views.wishlist), path('requests/', views.requests), path('reports/', views.report)]
urlpatterns += [path('profile/', views.profile), path('requests/<int:pk>/', views.request_status), path('demo-messages/<int:pk>/', views.demo_messages)]
urlpatterns += [path('products/<int:pk>/image/', views.product_image)]
