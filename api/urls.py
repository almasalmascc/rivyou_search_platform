from django.urls import path
from api.views import (
    RegisterView, LoginView, LogoutView,
    ProductSearchView, ProductDetailView, CategoryProductListView, ProductCreateView
)

urlpatterns = [
    path('auth/register', RegisterView.as_view(), name='auth_register'),
    path('auth/login', LoginView.as_view(), name='auth_login'),
    path('auth/logout', LogoutView.as_view(), name='auth_logout'),
    
    path('products', ProductCreateView.as_view(), name='product_create'),
    path('products/search', ProductSearchView.as_view(), name='product_search'),
    path('products/<int:pk>', ProductDetailView.as_view(), name='product_detail'),
    path('products/category/<str:category>', CategoryProductListView.as_view(), name='category_products'),
]