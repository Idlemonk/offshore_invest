"""
Transaction models - records every financial movement
"""
from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator

class Transaction(models.Model):
    """
    Every financial transaction (purchase, sale, deposit, withdrawal)
    """
    TRANSACTION_TYPES = [
        ('PURCHASE', 'Purchase'),
        ('SALE', 'Sale'),
        ('DEPOSIT', 'Deposit'),
        ('WITHDRAWAL', 'Withdrawal'),
        ('ADMIN_ADJUSTMENT', 'Admin Adjustment'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='transactions')
    order = models.ForeignKey('InvestmentOrder', on_delete=models.SET_NULL, null=True, blank=True, related_name='transactions')
    
    # Transaction details
    transaction_type = models.CharField(max_length=20, choices=TRANSACTION_TYPES)
    asset_type = models.CharField(max_length=10, choices=[
        ('BTC', 'Bitcoin'),
        ('GOLD', 'Gold'),
        ('TSLA', 'Tesla Synthetic'),
        ('CASH', 'Cash'),
    ])
    
    # Amounts
    amount_usd = models.DecimalField(max_digits=15, decimal_places=2)
    quantity = models.DecimalField(max_digits=20, decimal_places=8, default=0)
    price_usd = models.DecimalField(max_digits=15, decimal_places=2, help_text="Price per unit at transaction time")
    
    # For crypto payments
    payment_method = models.CharField(max_length=10, blank=True, choices=[
        ('BTC', 'Bitcoin'),
        ('ETH', 'Ethereum'),
        ('USDT', 'USDT'),
    ])
    crypto_amount = models.DecimalField(max_digits=20, decimal_places=8, null=True, blank=True)
    
    # Tracking
    transaction_hash = models.CharField(max_length=200, blank=True)
    admin_notes = models.TextField(blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'accounts_transaction'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.username} - {self.transaction_type} - {self.asset_type} - ${self.amount_usd}"


class PriceHistory(models.Model):
    """
    Historical prices for all assets
    """
    ASSET_TYPES = [
        ('BTC', 'Bitcoin'),
        ('GOLD', 'Gold'),
        ('TSLA', 'Tesla Synthetic'),
        ('ETH', 'Ethereum'),
        ('USDT', 'USDT'),
    ]
    
    asset_type = models.CharField(max_length=10, choices=ASSET_TYPES)
    price_usd = models.DecimalField(max_digits=15, decimal_places=2)
    source = models.CharField(max_length=50, default='API', help_text="API or Manual")
    recorded_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'accounts_price_history'
        ordering = ['-recorded_at']
        get_latest_by = 'recorded_at'
    
    def __str__(self):
        return f"{self.asset_type}: ${self.price_usd} at {self.recorded_at.strftime('%Y-%m-%d %H:%M')}"
    