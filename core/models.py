from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone


class Supplier(models.Model):
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('inactive', 'Inactive'),
    ]
    
    name = models.CharField(max_length=100)
    phone_number = models.CharField(max_length=20)
    item_supplied = models.CharField(max_length=100)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='active')
    date_added = models.DateField(auto_now_add=True)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE)
    
    def __str__(self):
        return self.name
    
    @property
    def last_transaction_date(self):
        last_trans = Transaction.objects.filter(supplier=self).order_by('-date').first()
        if last_trans:
            return last_trans.date
        return None
    
    @property
    def balance_owed(self):
        total_purchases = Transaction.objects.filter(
            supplier=self, 
            transaction_type='purchase'
        ).aggregate(total=models.Sum('amount'))['total'] or 0
        
        total_payments = Transaction.objects.filter(
            supplier=self, 
            transaction_type='payment'
        ).aggregate(total=models.Sum('amount'))['total'] or 0
        
        return total_purchases - total_payments
    
    @property
    def total_purchases(self):
        return Transaction.objects.filter(
            supplier=self, 
            transaction_type='purchase'
        ).aggregate(total=models.Sum('amount'))['total'] or 0
    
    @property
    def total_paid(self):
        return Transaction.objects.filter(
            supplier=self, 
            transaction_type='payment'
        ).aggregate(total=models.Sum('amount'))['total'] or 0


class Transaction(models.Model):
    TRANSACTION_TYPES = [
        ('purchase', 'Purchase'),
        ('payment', 'Payment'),
    ]
    
    supplier = models.ForeignKey(Supplier, on_delete=models.CASCADE)
    transaction_type = models.CharField(max_length=10, choices=TRANSACTION_TYPES)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    item = models.CharField(max_length=100)
    date = models.DateField(default=timezone.now)
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE)
    
    class Meta:
        ordering = ['-date', '-created_at']
    
    def __str__(self):
        return f"{self.supplier.name} - {self.transaction_type} - Ksh {self.amount}"
    
    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
    
    def delete(self, *args, **kwargs):
        super().delete(*args, **kwargs)