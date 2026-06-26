from django.urls import path
from .views import (
    ProductSearchView,
    ProductDetailView,
    ProductByCategoryView,
    ProductCreateView,
    ProductListView,
)

urlpatterns = [
    path('', ProductListView.as_view(), name='product-list'),
    path('search', ProductSearchView.as_view(), name='product-search'),
    path('category/<str:category>', ProductByCategoryView.as_view(), name='product-by-category'),
    path('create', ProductCreateView.as_view(), name='product-create'),
    path('<int:pk>', ProductDetailView.as_view(), name='product-detail'),
]
