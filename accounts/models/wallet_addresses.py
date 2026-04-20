"""
Wallet Addresses - Stores user's saved crypto wallet addresses for withdrawals
"""
from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinLengthValidator


class WalletAddress(models.Model):
    """
    User's saved cryptocurrency wallet addresses
    Users can save multiple addresses per cryptocurrency
    """
    CRYPTO_TYPES = [
        ('BTC', 'Bitcoin'),
        ('ETH', 'Ethereum'),
        ('USDT', 'USDT (ERC20)'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='wallet_addresses')
    
    # Which cryptocurrency this address is for
    crypto_type = models.CharField(max_length=10, choices=CRYPTO_TYPES)
    
    # The wallet address (validation happens at application level)
    address = models.CharField(max_length=200, validators=[MinLengthValidator(26)])
    
    # Label for user to identify this address (e.g., "My Main Wallet", "Exchange")
    label = models.CharField(max_length=100, blank=True, help_text="e.g., 'My Binance Wallet'")
    
    # Is this the default address for this crypto type?
    is_default = models.BooleanField(default=False)
    
    # Has this address been verified by admin? (for security)
    is_verified = models.BooleanField(default=False, help_text="Admin verified this address belongs to user")
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'accounts_wallet_address'
        ordering = ['-is_default', 'created_at']
        # Each user can have only one default address per crypto type
        unique_together = ['user', 'crypto_type', 'is_default']
    
    def __str__(self):
        default_mark = " (Default)" if self.is_default else ""
        return f"{self.user.username} - {self.crypto_type}{default_mark}: {self.address[:10]}..."
    
    def save(self, *args, **kwargs):
        """If this address is set as default, remove default from other addresses of same crypto"""
        if self.is_default:
            WalletAddress.objects.filter(
                user=self.user, 
                crypto_type=self.crypto_type, 
                is_default=True
            ).exclude(id=self.id).update(is_default=False)
        super().save(*args, **kwargs)
        