from django.urls import path
from . import views

urlpatterns = [
    # Auth
    path('', views.login_view, name='index'),
    path('login/', views.login_view, name='index'),
    path('signup/', views.signup_view, name='signup'),
    path('logout/', views.logout_view, name='logout'),
    path('forgot-password/', views.forgot_password_view, name='forgot_password'),
    
    # Dashboard
    path('dashboard/', views.dashboard_view, name='dashboard'),
    
    # Suppliers
    path('suppliers/', views.suppliers_view, name='suppliers'),
    path('suppliers/add/', views.add_supplier_view, name='add_supplier'),
    path('suppliers/edit/<int:pk>/', views.edit_supplier_view, name='edit_supplier'),
    path('suppliers/delete/<int:pk>/', views.delete_supplier_view, name='delete_supplier'),
    
    # Transactions
    path('transactions/', views.transactions_view, name='transactions'),
    path('transactions/add/', views.add_transaction_view, name='add_transaction'),
    path('transactions/delete/<int:pk>/', views.delete_transaction_view, name='delete_transaction'),
    
    # Balances
    path('balances/', views.balances_view, name='balances'),
    path('balances/pay/<int:supplier_id>/', views.quick_payment_view, name='quick_payment'),
    
    # API
    path('api/supplier/<int:supplier_id>/balance/', views.get_supplier_balance, name='api_supplier_balance'),
    path('api/suppliers/transaction/', views.get_suppliers_for_transaction, name='api_suppliers_transaction'),
]