"""
API Views - JSON endpoints for frontend
"""
from django.http import JsonResponse
from accounts.services.price_service import PriceService


def price_api(request):
    """
    Return current prices for all assets in JSON format
    """
    prices = {
        'BTC': {'price': float(PriceService.get_btc_price()), 'change': 2.4},
        'ETH': {'price': float(PriceService.get_eth_price()), 'change': 3.1},
        'GOLD': {'price': float(PriceService.get_gold_price()), 'change': -0.3},
        'TSLA': {'price': float(PriceService.get_tesla_price()), 'change': 1.8},
        'XRP': {'price': 0.89, 'change': 5.2},
        'TRX': {'price': 0.12, 'change': 1.8},
    }
    return JsonResponse(prices)
