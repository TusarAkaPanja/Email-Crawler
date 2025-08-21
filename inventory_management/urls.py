from django.urls import path
from . import views

app_name = 'inventory_management'

urlpatterns = [
    # Inventory Categories
    path('categories/', views.InventoryCategoryListView.as_view(), name='category-list'),
    path('categories/create/', views.InventoryCategoryCreateView.as_view(), name='category-create'),
    path('categories/<uuid:uuid>/', views.InventoryCategoryDetailView.as_view(), name='category-detail'),
    
    # Inventory Items
    path('items/', views.InventoryItemListView.as_view(), name='item-list'),
    path('items/create/', views.InventoryItemCreateView.as_view(), name='item-create'),
    path('items/<uuid:uuid>/', views.InventoryItemDetailView.as_view(), name='item-detail'),
]
