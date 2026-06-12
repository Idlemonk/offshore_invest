"""
Investment products and assest types
"""

from django.db import models

#Main investment products
# Investment Products Configuration
INVESTMENT_PRODUCTS = {
    'BTC': {
        'name': 'Bitcoin',
        'display_name': 'Bitcoin (BTC)',
        'icon': 'fab fa-bitcoin',
        'accepted_payments': ['BTC'],
        'min_purchase_usd': 50,
        'max_purchase_usd': 100000,
        'is_active': True,
        'display_order': 1,
    },
    'GOLD': {
        'name': 'Gold',
        'display_name': 'Gold (XAU)',
        'icon': 'fas fa-coins',
        'accepted_payments': ['BTC', 'ETH', 'USDT'],
        'min_purchase_usd': 50,
        'max_purchase_usd': 100000,
        'is_active': True,
        'display_order': 2,
    },
    'TSLA': {
        'name': 'Tesla Synthetic',
        'display_name': 'Tesla (TSLA)',
        'icon': 'fab fa-tesla',
        'accepted_payments': ['USDT'],
        'min_purchase_usd': 50,
        'max_purchase_usd': 100000,
        'is_active': True,
        'display_order': 3,
    },
}

#Payment methods accepted
PAYMENT_METHODS = {
    'BTC': {'name': 'Bitcoin', 'icon': 'fab fa-bitcoin'},
    'ETH': {'name': 'Ethereum', 'icon': 'fab fa-ethereum'},
    'USDT': {'name': 'USDT (ERC20)', 'icon': 'fas fa-dollar-sign'},
}

# Company wallet addresses (configure these in settings or enviroment variables)
# For now, these are placeholders - **** update your real addresses
WALLET_ADDRESSES = {
        'BTC': 'bc1qxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx',
        'ETH': 'bc1qxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx',
        'USDT': 'bc1qxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx'
}

# Order Statuses
ORDER_STATUSES = [
        ('PENDING', 'Pending Payment'),
        ('AWAITING_VERIFICATION', 'Awaiting verification'),
        ('VERIFIED', 'Payment Verified'),
        ('COMPLETED', 'Order Completed'),
        ('REJECTED', 'Order Rejected'),
        ('EXPIRED', 'Order Expired'),
        ('CANCELLED', 'Cancelled by User'),
]

# Order expiration time in hours
ORDER_EXPIRY_HOURS = 1

# Tesla synthetic ratio (1000 tokens = 1 real Tesla share)
TESLA_TOKEN_RATIO = 1000 # 1 token = 1/1000 0f a share 
