"""
Withdrawal Models - Handles user withdrawal requests
"""
from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator
from decimal import Decimal


class WithdrawalRequest(models.Model):
    """
    User withdrawal request to crypto wallet or ATM card
    """
    WITHDRAWAL_TYPES = [
        ('CRYPTO', 'Crypto Wallet'),
        ('CARD', 'ATM Card'),
    ]
    
    STATUS_CHOICES = [
        ('PENDING', 'Pending Review'),
        ('PROCESSING', 'Processing'),
        ('COMPLETED', 'Completed'),
        ('REJECTED', 'Rejected'),
        ('CANCELLED', 'Cancelled by User'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='withdrawals')
    
    # Withdrawal details
    withdrawal_type = models.CharField(max_length=10, choices=WITHDRAWAL_TYPES)
    amount_usd = models.DecimalField(max_digits=15, decimal_places=2, validators=[MinValueValidator(10)])
    
    # For crypto withdrawals
    crypto_type = models.CharField(max_length=10, blank=True, choices=[
        ('BTC', 'Bitcoin'),
        ('ETH', 'Ethereum'),
        ('USDT', 'USDT'),
    ])
    destination_address = models.CharField(max_length=200, blank=True, help_text="User's wallet address")
    
    # For ATM card withdrawals (40% rule)
    card_percentage = models.IntegerField(
        default=40, 
        validators=[MinValueValidator(1), MaxValueValidator(40)],
        help_text="Percentage of portfolio to load to card (max 40%)"
    )
    card_amount = models.DecimalField(max_digits=15, decimal_places=2, null=True, blank=True)
    
    # Transaction tracking
    transaction_hash = models.CharField(max_length=200, blank=True, help_text="Blockchain TXID after sent")
    
    # Status tracking
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    
    # Admin actions
    admin_notes = models.TextField(blank=True)
    processed_by = models.ForeignKey(
        User, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name='processed_withdrawals'
    )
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
    
    def mark_completed(self, admin_user, txid=None):
        """Mark withdrawal as completed"""
        self.status = 'COMPLETED'
        if txid:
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
    
    def mark_cancelled(self):
        """User cancels the withdrawal"""
        if self.status == 'PENDING':
            self.status = 'CANCELLED'
            self.save()


class WithdrawalRule(models.Model):
    """
    Platform withdrawal rules and limits (admin configurable)
    """
    # Minimum and maximum withdrawal amounts
    min_withdrawal_usd = models.DecimalField(max_digits=10, decimal_places=2, default=10)
    max_withdrawal_usd = models.DecimalField(max_digits=10, decimal_places=2, default=10000)
    
    # ATM card limit (percentage of portfolio)
    card_max_percentage = models.IntegerField(default=40, help_text="Maximum percentage of portfolio to load to card")
    
    # Withdrawal fees
    crypto_fee_percentage = models.DecimalField(max_digits=5, decimal_places=2, default=0.5)
    card_fee_percentage = models.DecimalField(max_digits=5, decimal_places=2, default=1.0)
    
    # Daily limits
    daily_withdrawal_limit_usd = models.DecimalField(max_digits=10, decimal_places=2, default=5000)
    
    # Timestamps
    updated_at = models.DateTimeField(auto_now=True)
    updated_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    
    class Meta:
        db_table = 'accounts_withdrawal_rule'
        verbose_name_plural = 'Withdrawal Rules'
    
    def __str__(self):
        return f"Withdrawal Rules (Updated: {self.updated_at.strftime('%Y-%m-%d')})"
    