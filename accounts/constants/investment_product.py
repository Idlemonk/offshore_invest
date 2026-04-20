"""
Investment products and assest types
"""

from django.db import models

#Main investment products
INVESTMENT_PRODUCTS=[
        ('BTC', 'Bitcoin'),
        ('GOLD', 'Gold'),
        ('TSLA', 'Tesla(synthetic)'), #Change to hybrid 
]

#Payment methods accepted
PAYMENT_METHOD = [
        ('BTC', 'Bitcoin'),
        ('ETH', 'Ethereum'),
        ('USDT','USDT(ERC20)'),
]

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
