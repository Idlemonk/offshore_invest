"""
Portfolio models - tracks what users own
"""
from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator
from decimal import Decimal

class Portfolio(models.Model):
    """
    Main portfolio container for a user
    Tracks total value and cash balances by crypto type
    """
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='portfolio')
    
    # Cash balances in different cryptocurrencies
    btc_balance = models.DecimalField(max_digits=20, decimal_places=8, default=0, help_text="BTC balance")
    eth_balance = models.DecimalField(max_digits=20, decimal_places=8, default=0, help_text="ETH balance")
    usdt_balance = models.DecimalField(max_digits=20, decimal_places=2, default=0, help_text="USDT balance")
    
    # Total invested and current value (in USD)
    total_invested_usd = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    current_value_usd = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'accounts_portfolio'
    
    def __str__(self):
        return f"{self.user.username}'s Portfolio"
    
    @property
    def total_profit_loss_usd(self):
        """Calculate total profit/loss"""
        return self.current_value_usd - self.total_invested_usd
    
    @property
    def total_profit_loss_percentage(self):
        """Calculate total profit/loss percentage"""
        if self.total_invested_usd > 0:
            return (self.total_profit_loss_usd / self.total_invested_usd) * 100
        return Decimal('0')


class Holding(models.Model):
    """
    Individual asset holdings within a portfolio
    """
    ASSET_TYPES = [
        ('BTC', 'Bitcoin'),
        ('GOLD', 'Gold'),
        ('TSLA', 'Tesla Synthetic'),
    ]
    
    portfolio = models.ForeignKey(Portfolio, on_delete=models.CASCADE, related_name='holdings')
    asset_type = models.CharField(max_length=10, choices=ASSET_TYPES)
    
    # Quantity held
    quantity = models.DecimalField(max_digits=20, decimal_places=8, default=0)
    
    # Average purchase price (in USD)
    average_price_usd = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    
    # Total cost basis (quantity * average price)
    cost_basis_usd = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    
    # Current value (updated by price service)
    current_value_usd = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'accounts_holding'
        unique_together = ['portfolio', 'asset_type']
    
    def __str__(self):
        return f"{self.portfolio.user.username} - {self.asset_type}: {self.quantity}"
    
    @property
    def profit_loss_usd(self):
        """Calculate profit/loss for this holding"""
        return self.current_value_usd - self.cost_basis_usd
    
    @property
    def profit_loss_percentage(self):
        """Calculate profit/loss percentage"""
        if self.cost_basis_usd > 0:
            return (self.profit_loss_usd / self.cost_basis_usd) * 100
        return Decimal('0')
    
    def update_current_value(self, current_price_usd):
        """Update current value based on latest price"""
        self.current_value_usd = self.quantity * current_price_usd
        self.save(update_fields=['current_value_usd'])
    
    def add_quantity(self, quantity_added, price_usd):
        """
        Add to holding (when buying more)
        Updates average price using weighted average
        """
        new_cost = (self.quantity * self.average_price_usd) + (quantity_added * price_usd)
        self.quantity += quantity_added
        if self.quantity > 0:
            self.average_price_usd = new_cost / self.quantity
        self.cost_basis_usd = self.quantity * self.average_price_usd
        self.save()
    
    def remove_quantity(self, quantity_removed):
        """
        Remove from holding (when selling)
        """
        if quantity_removed > self.quantity:
            raise ValueError("Cannot remove more than owned")
        
        self.quantity -= quantity_removed
        # Average price stays the same (FIFO would be different)
        self.cost_basis_usd = self.quantity * self.average_price_usd
        self.save()


class InvestmentProduct(models.Model):
    """
    Available investment products with their details
    """
    PRODUCT_TYPES = [
        ('BTC', 'Bitcoin'),
        ('GOLD', 'Gold'),
        ('TSLA', 'Tesla Synthetic'),
    ]
    
    name = models.CharField(max_length=50)
    product_type = models.CharField(max_length=10, choices=PRODUCT_TYPES, unique=True)
    
    # Accepted payment methods for this product
    accepted_payments = models.JSONField(default=list)  # e.g., ['BTC', 'ETH', 'USDT']
    
    # Minimum and maximum purchase amounts (USD)
    min_purchase_usd = models.DecimalField(max_digits=10, decimal_places=2, default=50)
    max_purchase_usd = models.DecimalField(max_digits=10, decimal_places=2, default=100000)
    
    # Display settings
    icon = models.CharField(max_length=50, default='fas fa-chart-line')
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    
    # Ordering
    display_order = models.IntegerField(default=0)
    
    class Meta:
        db_table = 'accounts_investment_product'
        ordering = ['display_order']
    
    def __str__(self):
        return self.name
    
    def get_accepted_payments_display(self):
        """Return list of accepted payment methods as display strings"""
        payment_map = {
            'BTC': 'Bitcoin',
            'ETH': 'Ethereum',
            'USDT': 'USDT',
        }
        return [payment_map.get(p, p) for p in self.accepted_payments]
    