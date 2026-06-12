"""
Price Manager - Admin interface for manual price updates
"""
from django.shortcuts import render, redirect
from django.contrib import messages
from django.utils import timezone
from decimal import Decimal
from accounts.services.price_service import PriceService, ManualPriceUpdater
from accounts.models.transactions import PriceHistory
from accounts.models.audit_logs import AuditLog
from accounts.admin_tools.decorators import superuser_required


@superuser_required
def price_list(request):
    """
    Table view of all asset prices with manual override option
    """
    assets = ['BTC', 'GOLD', 'TSLA', 'ETH']
    price_data = []
    
    for asset in assets:
        # Get current price from service (with cache)
        current_price = PriceService.get_price(asset)
        
        # Get last price from history
        last_history = PriceHistory.objects.filter(asset_type=asset).first()
        last_update = last_history.recorded_at if last_history else None
        
        # Get manual override if exists
        manual_price = None
        manual_time = None
        
        price_data.append({
            'asset': asset,
            'display_name': {
                'BTC': 'Bitcoin',
                'GOLD': 'Gold',
                'TSLA': 'Tesla (TSLA)',
                'ETH': 'Ethereum'
            }[asset],
            'current_price': current_price,
            'last_update': last_update,
            'manual_price': manual_price,
            'manual_time': manual_time,
        })
    
    context = {
        'price_data': price_data,
        'last_updated': timezone.now(),
    }
    return render(request, 'admin/price_list.html', context)


@superuser_required
def update_price(request):
    """
    Update a single asset price manually
    """
    if request.method != 'POST':
        return redirect('admin_tools:price_list')
    
    asset_type = request.POST.get('asset_type')
    new_price = Decimal(request.POST.get('new_price', '0'))
    
    if new_price <= 0:
        messages.error(request, "Price must be greater than zero")
        return redirect('admin_tools:price_list')
    
    # Update price using manual updater
    ManualPriceUpdater.update_price(asset_type, new_price, request.user)
    
    # Clear cache for this asset
    from django.core.cache import cache
    cache_key = f'price_{asset_type.lower()}'
    cache.delete(cache_key)

    # Change "user=" to 'admin_user='
    AuditLog.log(
        admin_user=request.user,
        action='PRICE_UPDATED',
        affected_user=None,
        details={'asset': asset_type, 'new_price': float(new_price)},
        ip_address=request.META.get('REMOTE_ADDR')
    )
    
    
    messages.success(request, f"{asset_type} price updated to ${new_price:,.2f}")
    return redirect('admin_tools:price_list')


@superuser_required
def refresh_prices(request):
    """
    Refresh all prices from APIs
    """
    assets = ['BTC', 'GOLD', 'TSLA']
    
    for asset in assets:
        # Clear cache
        from django.core.cache import cache
        cache_key = f'price_{asset.lower()}'
        cache.delete(cache_key)
        
        # Fetch fresh price
        PriceService.get_price(asset)
    
    AuditLog.log(
        admin_user=request.user,
        action='PRICE_UPDATED',
        details={'action': 'batch_refresh'},
        ip_address=request.META.get('REMOTE_ADDR')
    )
    
    messages.success(request, "All prices refreshed from APIs")
    return redirect('admin_tools:price_list')
