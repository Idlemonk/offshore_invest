"""
Price Service - Fetches real-time prices for BTC, Gold, and Tesla
Uses free APIs with fallback to manual prices
"""
#import requests
import json
from decimal import Decimal
from django.core.cache import cache
from django.conf import settings
from accounts.models.transactions import PriceHistory
from datetime import datetime, timedelta


class PriceService:
    """
    Service to fetch and cache current prices for all assets
    """
    
    # API endpoints (free tiers)
    COINGECKO_BTC_URL = "https://api.coingecko.com/api/v3/simple/price?ids=bitcoin&vs_currencies=usd"
    COINGECKO_ETH_URL = "https://api.coingecko.com/api/v3/simple/price?ids=ethereum&vs_currencies=usd"
    GOLD_API_URL = "https://api.gold-api.com/price/XAU"  # Alternative: metalpriceapi.com
    TESLA_API_URL = "https://www.alphavantage.co/query?function=GLOBAL_QUOTE&symbol=TSLA&apikey={}"
    
    # Fallback prices (in case API fails)
    FALLBACK_PRICES = {
        'BTC': 65000,
        'ETH': 3200,
        'GOLD': 2350,
        'TSLA': 175,
        'USDT': 1,
    }
    
    @classmethod
    def get_btc_price(cls):
        """Get current Bitcoin price in USD"""
        # Try cache first
        cache_key = 'price_btc'
        cached_price = cache.get(cache_key)
        if cached_price:
            return Decimal(str(cached_price))
        
        try:
            response = requests.get(cls.COINGECKO_BTC_URL, timeout=10)
            if response.status_code == 200:
                data = response.json()
                price = Decimal(str(data['bitcoin']['usd']))
                # Cache for 5 minutes
                cache.set(cache_key, float(price), 300)
                cls._save_price_history('BTC', price)
                return price
        except Exception as e:
            print(f"Error fetching BTC price: {e}")
        
        # Return fallback price
        fallback = Decimal(str(cls.FALLBACK_PRICES['BTC']))
        return fallback
    
    @classmethod
    def get_eth_price(cls):
        """Get current Ethereum price in USD"""
        cache_key = 'price_eth'
        cached_price = cache.get(cache_key)
        if cached_price:
            return Decimal(str(cached_price))
        
        try:
            response = requests.get(cls.COINGECKO_ETH_URL, timeout=10)
            if response.status_code == 200:
                data = response.json()
                price = Decimal(str(data['ethereum']['usd']))
                cache.set(cache_key, float(price), 300)
                cls._save_price_history('ETH', price)
                return price
        except Exception as e:
            print(f"Error fetching ETH price: {e}")
        
        fallback = Decimal(str(cls.FALLBACK_PRICES['ETH']))
        return fallback
    
    @classmethod
    def get_gold_price(cls):
        """Get current Gold price per ounce in USD"""
        cache_key = 'price_gold'
        cached_price = cache.get(cache_key)
        if cached_price:
            return Decimal(str(cached_price))
        
        # Try alternative: metalpriceapi (requires API key)
        # For now, use fallback with option to manually update in admin
        fallback = Decimal(str(cls.FALLBACK_PRICES['GOLD']))
        cache.set(cache_key, float(fallback), 300)
        return fallback
    
    @classmethod
    def get_tesla_price(cls):
        """Get current Tesla stock price in USD"""
        cache_key = 'price_tesla'
        cached_price = cache.get(cache_key)
        if cached_price:
            return Decimal(str(cached_price))
        
        # Try Alpha Vantage (requires API key)
        api_key = getattr(settings, 'ALPHA_VANTAGE_API_KEY', 'demo')
        try:
            url = cls.TESLA_API_URL.format(api_key)
            response = requests.get(url, timeout=10)
            if response.status_code == 200:
                data = response.json()
                if 'Global Quote' in data and '05. price' in data['Global Quote']:
                    price = Decimal(str(data['Global Quote']['05. price']))
                    cache.set(cache_key, float(price), 300)
                    cls._save_price_history('TSLA', price)
                    return price
        except Exception as e:
            print(f"Error fetching Tesla price: {e}")
        
        # Return fallback price
        fallback = Decimal(str(cls.FALLBACK_PRICES['TSLA']))
        return fallback
    
    @classmethod
    def get_usdt_price(cls):
        """USDT is stablecoin - always $1"""
        return Decimal('1.00')
    
    @classmethod
    def get_price(cls, asset_type):
        """Get price for any asset type"""
        price_map = {
            'BTC': cls.get_btc_price,
            'ETH': cls.get_eth_price,
            'GOLD': cls.get_gold_price,
            'TSLA': cls.get_tesla_price,
            'USDT': cls.get_usdt_price,
        }
        price_func = price_map.get(asset_type)
        if price_func:
            return price_func()
        return Decimal('0')
    
    @classmethod
    def convert_usd_to_crypto(cls, usd_amount, crypto_type):
        """
        Convert USD amount to equivalent crypto amount
        Example: $500 USD to 0.0077 BTC
        """
        crypto_price = cls.get_price(crypto_type)
        if crypto_price == 0:
            return Decimal('0')
        return usd_amount / crypto_price
    
    @classmethod
    def convert_crypto_to_usd(cls, crypto_amount, crypto_type):
        """
        Convert crypto amount to USD
        Example: 0.01 BTC to $650 USD
        """
        crypto_price = cls.get_price(crypto_type)
        return crypto_amount * crypto_price
    
    @classmethod
    def _save_price_history(cls, asset_type, price):
        """Save price to history for future reference"""
        try:
            # Check if we already have a record from the last hour
            one_hour_ago = datetime.now() - timedelta(hours=1)
            recent = PriceHistory.objects.filter(
                asset_type=asset_type,
                recorded_at__gte=one_hour_ago
            ).exists()
            
            if not recent:
                PriceHistory.objects.create(
                    asset_type=asset_type,
                    price_usd=price,
                    source='API'
                )
        except Exception as e:
            print(f"Error saving price history: {e}")


class ManualPriceUpdater:
    """
    Allows admin to manually update prices if APIs fail
    """
    
    @classmethod
    def update_price(cls, asset_type, price_usd, admin_user):
        """Manually update a price"""
        from accounts.models.audit_logs import AuditLog
        
        # Update cache
        cache_key = f'price_{asset_type.lower()}'
        cache.set(cache_key, float(price_usd), 300)
        
        # Save to history
        PriceHistory.objects.create(
            asset_type=asset_type,
            price_usd=price_usd,
            source=f'Manual - {admin_user.username}'
        )
        
        # Log the action
        AuditLog.objects.create(
            user=admin_user,
            action='MANUAL_PRICE_UPDATE',
            details=f"Updated {asset_type} price to ${price_usd}"
        )
        
        return True