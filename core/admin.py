from django.contrib import admin
from .models import Supplier, Transaction

@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = ['name', 'phone_number', 'item_supplied', 'status', 'date_added']
    list_filter = ['status', 'date_added']
    search_fields = ['name', 'phone_number']

@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ['supplier', 'transaction_type', 'amount', 'item', 'date']
    list_filter = ['transaction_type', 'date']
    search_fields = ['supplier__name', 'item']