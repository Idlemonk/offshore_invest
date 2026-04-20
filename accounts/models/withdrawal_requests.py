"""
Withdrawal Requests - Tracks user withdrawal requests
"""
from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator


class WithdrawalRequest(models.Model):
    """
    When a user wants to withdraw funds from their account
    """
    STATUS_CHOICES = [
        ('PENDING', 'Pending Review'),
        ('PROCESSING', 'Processing'),
        ('COMPLETED', 'Completed'),
        ('REJECTED', 'Rejected'),
        ('CANCELLED', 'Cancelled by User'),
    ]
    
    WITHDRAWAL_TYPES = [
        ('CRYPTO', 'Send to Crypto Wallet'),
        ('CARD', 'Load to ATM Card'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='withdrawal_requests')
    
    # Withdrawal details
    withdrawal_type = models.CharField(max_length=10, choices=WITHDRAWAL_TYPES, default='CRYPTO')
    amount_usd = models.DecimalField(max_digits=15, decimal_places=2, validators=[MinValueValidator(10)])
    
    # For crypto withdrawals
    crypto_type = models.CharField(max_length=10, blank=True, choices=[
        ('BTC', 'Bitcoin'),
        ('ETH', 'Ethereum'),
        ('USDT', 'USDT'),
    ])
    destination_address = models.CharField(max_length=200, blank=True)
    
    # For card withdrawals (40% rule applies)
    card_percentage = models.IntegerField(default=40, validators=[MinValueValidator(1), MaxValueValidator(40)])
    card_amount = models.DecimalField(max_digits=15, decimal_places=2, null=True, blank=True)
    
    # Transaction tracking
    transaction_hash = models.CharField(max_length=200, blank=True, help_text="Blockchain TXID after sent")
    
    # Status tracking
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    
    # Admin actions
    admin_notes = models.TextField(blank=True)
    processed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='processed_withdrawals')
    processed_at = models.DateTimeField(null=True, blank=True)
    rejected_reason = models.TextField(blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'accounts_withdrawal_request'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.username} - ${self.amount_usd} - {self.status}"
    
    def mark_processing(self, admin_user):
        """Mark withdrawal as processing"""
        self.status = 'PROCESSING'
        self.processed_by = admin_user
        self.save()
    
    def mark_completed(self, admin_user, txid):
        """Mark withdrawal as completed with transaction hash"""
        self.status = 'COMPLETED'
        self.transaction_hash = txid
        self.processed_by = admin_user
        self.processed_at = models.DateTimeField(auto_now=True)
        self.save()
    
    def mark_rejected(self, admin_user, reason):
        """Mark withdrawal as rejected"""
        self.status = 'REJECTED'
        self.rejected_reason = reason
        self.processed_by = admin_user
        self.save()
        