"""
Learn Views - Dedicated product information pages
"""
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from accounts.services.price_service import PriceService


def learn_bitcoin(request):
    """Dedicated Bitcoin information page"""
    context = {
        'product_name': 'Bitcoin',
        'product_symbol': 'BTC',
        'current_price': PriceService.get_btc_price(),
        'description': 'Bitcoin is a decentralized digital currency...',
        'how_to_invest': [
            'Create an account',
            'Complete KYC verification',
            'Go to Buy page',
            'Select Bitcoin, enter amount',
            'Send BTC to our wallet',
            'Submit TXID for verification'
        ],
        'faqs': [
            {'q': 'Minimum investment?', 'a': '$50'},
            {'q': 'How long to verify?', 'a': '48 business hours'},
            {'q': 'Can I withdraw anytime?', 'a': 'Yes, after KYC verification'}
        ]
    }
    return render(request, 'accounts/learn_product.html', context)


def learn_gold(request):
    """Dedicated Gold information page"""
    context = {
        'product_name': 'Gold',
        'product_symbol': 'XAU',
        'current_price': PriceService.get_gold_price(),
        'description': 'Gold is a timeless store of value...',
        'how_to_invest': [
            'Create an account',
            'Complete KYC verification',
            'Go to Buy page',
            'Select Gold, enter amount',
            'Send BTC/ETH/USDT to our wallet',
            'Submit TXID for verification'
        ],
        'faqs': [
            {'q': 'Minimum investment?', 'a': '$50'},
            {'q': 'Physical gold backing?', 'a': '100% backed by allocated gold'},
            {'q': 'Can I take delivery?', 'a': 'Coming soon'}
        ]
    }
    return render(request, 'accounts/learn_product.html', context)


def learn_tesla(request):
    """Dedicated Tesla Synthetic information page"""
    context = {
        'product_name': 'Tesla Synthetic',
        'product_symbol': 'TSLA',
        'current_price': PriceService.get_tesla_price(),
        'description': 'Invest in Tesla stock using cryptocurrency...',
        'how_to_invest': [
            'Create an account',
            'Complete KYC verification',
            'Go to Buy page',
            'Select Tesla, enter amount',
            'Send USDT to our wallet',
            'Submit TXID for verification'
        ],
        'faqs': [
            {'q': 'Minimum investment?', 'a': '$50'},
            {'q': 'Is this real Tesla stock?', 'a': 'Synthetic token pegged to TSLA price'},
            {'q': 'Can I convert to real stock?', 'a': 'Coming soon'}
        ]
    }
    return render(request, 'accounts/learn_product.html', context)
