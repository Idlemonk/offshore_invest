"""
Third Party Payments - Tracks payments made by someone other than the account holder
Examples: Fiancé, spouse, parent, friend paying on behalf of the investor
"""
from django.db import models
from django.contrib.auth.models import User


class ThirdPartyPayment(models.Model):
    """
    Records when a payment is made by a third party on behalf of a user
    """
    RELATIONSHIP_TYPES = [
        ('SPOUSE', 'Spouse'),
        ('FIANCÉ', 'Fiancé/Fiancée'),
        ('PARENT', 'Parent'),
        ('CHILD', 'Child'),
        ('SIBLING', 'Sibling'),
        ('FRIEND', 'Friend'),
        ('BUSINESS_PARTNER', 'Business Partner'),
        ('OTHER', 'Other'),
    ]
    
    PAYMENT_METHODS = [
        ('BTC', 'Bitcoin'),
        ('ETH', 'Ethereum'),
        ('USDT', 'USDT'),
        ('BANK_TRANSFER', 'Bank Transfer'),
    ]
    
    # The investor who receives the benefit
    beneficiary = models.ForeignKey(User, on_delete=models.CASCADE, related_name='third_party_payments_received')
    
    # Who actually paid (can be name/email, not necessarily a registered user)
    payer_name = models.CharField(max_length=200, help_text="Name of the person who paid")
    payer_email = models.EmailField(blank=True, help_text="Email of the payer (if available)")
    payer_wallet_address = models.CharField(max_length=200, blank=True, help_text="Wallet address used for payment")
    
    # Relationship to the beneficiary
    relationship = models.CharField(max_length=20, choices=RELATIONSHIP_TYPES)
    
    # Payment details
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHODS)
    amount_crypto = models.DecimalField(max_digits=20, decimal_places=8, help_text="Amount in crypto")
    amount_usd = models.DecimalField(max_digits=15, decimal_places=2, help_text="Amount in USD at time of payment")
    
    # Which investment this payment was for
    investment_product = models.CharField(max_length=10, choices=[
        ('BTC', 'Bitcoin'),
        ('GOLD', 'Gold'),
        ('TSLA', 'Tesla Synthetic'),
    ])
    
    # Transaction tracking
    transaction_hash = models.CharField(max_length=200, blank=True, help_text="Blockchain TXID")
    
    # Which order this payment is associated with (if any)
    order = models.ForeignKey('InvestmentOrder', on_delete=models.SET_NULL, null=True, blank=True, related_name='third_party_payments')
    
    # Admin notes
    notes = models.TextField(blank=True, help_text="Internal notes about this third party payment")
    verified_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='verified_third_party_payments')
    verified_at = models.DateTimeField(null=True, blank=True)
    
    # Timestamps
    payment_date = models.DateTimeField(help_text="When the payment was made")
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'accounts_third_party_payment'
        ordering = ['-payment_date']
    
    def __str__(self):
        return f"{self.payer_name} ({self.relationship}) paid ${self.amount_usd} for {self.beneficiary.username}"
    
    def mark_verified(self, admin_user):
        """Mark this third party payment as verified"""
        self.verified_by = admin_user
        self.verified_at = models.DateTimeField(auto_now=True)
        self.save()
        