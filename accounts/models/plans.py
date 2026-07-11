"""
Investment Plans - Basic, Standard, Premium tiers
"""
from django.db import models
from django.contrib.auth.models import User
from decimal import Decimal


class InvestmentPlan(models.Model):
    """
    Investment plan tiers with different benefits
    """
    PLAN_TYPES = [
        ('BASIC', 'Basic'),
        ('STANDARD', 'Standard'),
        ('PREMIUM', 'Premium'),
    ]
    
    plan_type = models.CharField(max_length=20, choices=PLAN_TYPES, unique=True)
    
    # Display name and description
    display_name = models.CharField(max_length=50)
    description = models.TextField(blank=True)
    icon = models.CharField(max_length=50, default='fas fa-star')
    
    # Investment limits (USD)
    min_investment = models.DecimalField(max_digits=15, decimal_places=2, default=50)
    max_investment = models.DecimalField(max_digits=15, decimal_places=2, default=100000)
    
    # Timeframe (in months)
    min_lock_months = models.IntegerField(default=3, help_text="Minimum months funds must stay invested")
    max_lock_months = models.IntegerField(default=12, help_text="Maximum months before forced withdrawal")
    
    # Expected ROI (Annual percentage)
    expected_roi_percentage = models.DecimalField(max_digits=5, decimal_places=2, default=8.0)
    
    # Withdrawal fees
    early_withdrawal_fee = models.DecimalField(max_digits=5, decimal_places=2, default=5.0, help_text="% fee for early withdrawal")
    
    # ATM card benefits
    card_fee_per_month = models.DecimalField(max_digits=5, decimal_places=2, default=4.99, help_text="Monthly ATM card fee")
    card_max_percentage = models.IntegerField(default=40, help_text="% of portfolio loadable to card")
    
    # Order and display
    display_order = models.IntegerField(default=0)
    is_active = models.BooleanField(default=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'accounts_investment_plan'
        ordering = ['display_order']
    
    def __str__(self):
        return f"{self.display_name} - {self.plan_type}"
    
    def get_plan_color(self):
        colors = {
            'BASIC': '#4a90d9',
            'STANDARD': '#5dae87',
            'PREMIUM': '#d97759',
        }
        return colors.get(self.plan_type, '#4a90d9')
    
    def get_featured_badge(self):
        badges = {
            'BASIC': 'Good for beginners',
            'STANDARD': 'Popular choice',
            'PREMIUM': 'Best value',
        }
        return badges.get(self.plan_type, '')


class UserPlanSubscription(models.Model):
    """
    User's subscription to an investment plan
    """
    STATUS_CHOICES = [
        ('ACTIVE', 'Active'),
        ('LOCKED', 'Locked (funds locked)'),
        ('MATURED', 'Matured (ready to withdraw)'),
        ('CANCELLED', 'Cancelled'),
        ('EXPIRED', 'Expired'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='plan_subscriptions')
    plan = models.ForeignKey(InvestmentPlan, on_delete=models.CASCADE, related_name='subscriptions')
    
    # Investment details
    invested_amount = models.DecimalField(max_digits=15, decimal_places=2)
    current_value = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    
    # Timestamps
    started_at = models.DateTimeField(auto_now_add=True)
    matured_at = models.DateTimeField(null=True, blank=True, help_text="When the plan matures")
    locked_until = models.DateTimeField(null=True, blank=True, help_text="When funds become unlocked")
    
    # Status
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='ACTIVE')
    
    # ROI Tracking
    roi_earned = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    roi_percentage = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'accounts_user_plan_subscription'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.username} - {self.plan.display_name} - {self.status}"
    
    def is_locked(self):
        """Check if funds are still locked"""
        if self.locked_until:
            from django.utils import timezone
            return timezone.now() < self.locked_until
        return False
    
    def calculate_roi(self):
        """Calculate ROI based on plan and time invested"""
        from django.utils import timezone
        from datetime import timedelta
        
        if self.started_at:
            days_invested = (timezone.now() - self.started_at).days
            months_invested = days_invested / 30.44  # Average month length
            
            # Annual ROI prorated
            annual_roi = self.plan.expected_roi_percentage
            prorated_roi = (annual_roi / 12) * months_invested
            
            self.roi_percentage = prorated_roi
            self.roi_earned = self.invested_amount * (prorated_roi / 100)
            self.current_value = self.invested_amount + self.roi_earned
            self.save()
            
            return self.roi_earned, self.roi_percentage
        
        return 0, 0
    