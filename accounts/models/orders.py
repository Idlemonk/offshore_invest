"""
Investment Order models - tracks purchase requests and payment verification
"""
from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta
from accounts.constants.investment_products import ORDER_EXPIRY_HOURS

class InvestmentOrder(models.Model):
    """
    Order when a user wants to purchase an investment
    Tracks the entire flow from request to completion
    """
    STATUS_CHOICES = [
        ('PENDING', 'Pending Payment'),
        ('AWAITING_VERIFICATION', 'Awaiting Verification'),
        ('VERIFIED', 'Payment Verified'),
        ('COMPLETED', 'Order Completed'),
        ('REJECTED', 'Order Rejected'),
        ('EXPIRED', 'Order Expired'),
        ('CANCELLED', 'Cancelled by User'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='investment_orders')
    
    # Order details
    asset_type = models.CharField(max_length=10, choices=[
        ('BTC', 'Bitcoin'),
        ('GOLD', 'Gold'),
        ('TSLA', 'Tesla Synthetic'),
    ])
    amount_usd = models.DecimalField(max_digits=15, decimal_places=2, help_text="Amount in USD they want to invest")
    
    # Payment details
    payment_method = models.CharField(max_length=10, choices=[
        ('BTC', 'Bitcoin'),
        ('ETH', 'Ethereum'),
        ('USDT', 'USDT'),
    ])
    crypto_amount_expected = models.DecimalField(max_digits=20, decimal_places=8, help_text="Crypto amount they need to send")
    crypto_price_at_order = models.DecimalField(max_digits=15, decimal_places=2, help_text="Price of crypto at order time")
    
    # Wallet address shown to user
    company_wallet_address = models.CharField(max_length=200)
    
    # Proof of payment (submitted by user)
    transaction_hash = models.CharField(max_length=200, blank=True, help_text="TXID from blockchain")
    screenshot = models.FileField(upload_to='payment_proofs/%Y/%m/%d/', null=True, blank=True)
    
    # Actual amounts received (after verification)
    crypto_amount_received = models.DecimalField(max_digits=20, decimal_places=8, null=True, blank=True)
    usd_amount_received = models.DecimalField(max_digits=15, decimal_places=2, null=True, blank=True)
    
    # Status tracking
    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default='PENDING')
    
    # Admin actions
    admin_notes = models.TextField(blank=True, help_text="Internal notes for admin")
    verified_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='verified_orders')
    verified_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    rejected_at = models.DateTimeField(null=True, blank=True)
    rejection_reason = models.TextField(blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'accounts_investment_order'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Order #{self.id} - {self.user.username} - {self.asset_type} - ${self.amount_usd}"
    
    def save(self, *args, **kwargs):
        """Auto-set expiry time on creation"""
        if not self.id:
            self.expires_at = timezone.now() + timedelta(hours=ORDER_EXPIRY_HOURS)
        super().save(*args, **kwargs)
    
    def is_expired(self):
        """Check if order has expired"""
        return timezone.now() > self.expires_at and self.status == 'PENDING'
    
    def mark_awaiting_verification(self, txid, screenshot_file=None):
        """User has submitted payment proof"""
        self.transaction_hash = txid
        if screenshot_file:
            self.screenshot = screenshot_file
        self.status = 'AWAITING_VERIFICATION'
        self.save()
    
    def mark_verified(self, admin_user, crypto_received, usd_received):
        """Admin verified payment on blockchain"""
        self.crypto_amount_received = crypto_received
        self.usd_amount_received = usd_received
        self.status = 'VERIFIED'
        self.verified_by = admin_user
        self.verified_at = timezone.now()
        self.save()
    
    def mark_completed(self):
        """Order completed - portfolio updated"""
        self.status = 'COMPLETED'
        self.completed_at = timezone.now()
        self.save()
    
    def mark_rejected(self, admin_user, reason):
        """Admin rejected the order"""
        self.status = 'REJECTED'
        self.rejection_reason = reason
        self.rejected_at = timezone.now()
        self.save()
    
    def mark_expired(self):
        """Order expired automatically"""
        if self.is_expired():
            self.status = 'EXPIRED'
            self.save()
    
    def mark_cancelled(self):
        """User cancelled the order"""
        if self.status == 'PENDING':
            self.status = 'CANCELLED'
            self.save()


class OrderHistory(models.Model):
    """
    Track all status changes for an order
    """
    order = models.ForeignKey(InvestmentOrder, on_delete=models.CASCADE, related_name='history')
    old_status = models.CharField(max_length=30)
    new_status = models.CharField(max_length=30)
    changed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'accounts_order_history'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Order #{self.order.id}: {self.old_status} → {self.new_status}"