"""
User Dashboard Views - Phase 4
Displays portfolio, charts, and user statistics
"""
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from datetime import timedelta
from decimal import Decimal
from accounts.services.price_service import PriceService
from accounts.services.portfolio_service import PortfolioService
from accounts.models.portfolio import Holding, Portfolio
from accounts.models.orders import InvestmentOrder
from accounts.models.transactions import Transaction, PriceHistory


@login_required
def dashboard(request):
    """
    Main user dashboard with portfolio overview and charts
    """
    # Get KYC status for the banner
    try:
        kyc = request.user.kyc
        kyc_status = kyc.status
    except KYC.DoesNotExist:
        kyc_status = 'NOT_STARTED'


    # Get portfolio data
    portfolio_summary = PortfolioService.get_portfolio_summary(request.user)
    
    # Get holdings for table display
    holdings = Holding.objects.filter(portfolio__user=request.user).select_related('portfolio')
    
    # Prepare holdings data with current prices
    holdings_data = []
    for holding in holdings:
        current_price = PriceService.get_price(holding.asset_type)
        holdings_data.append({
            'asset': holding.get_asset_type_display(),
            'asset_type': holding.asset_type,
            'quantity': holding.quantity,
            'avg_price': holding.average_price_usd,
            'current_price': current_price,
            'current_value': holding.current_value_usd,
            'profit_loss': holding.profit_loss_usd,
            'profit_loss_pct': holding.profit_loss_percentage,
        })
    
    # Get recent transactions
    recent_transactions = Transaction.objects.filter(
        user=request.user
    ).order_by('-created_at')[:10]
    
    # Get pending orders
    pending_orders = InvestmentOrder.objects.filter(
        user=request.user,
        status__in=['PENDING', 'AWAITING_VERIFICATION', 'VERIFIED']
    ).order_by('-created_at')[:5]
    
    # Get price history for chart (last 30 days)
    price_history = {}
    for asset in ['BTC', 'GOLD', 'TSLA']:
        history = PriceHistory.objects.filter(
            asset_type=asset,
            recorded_at__gte=timezone.now() - timedelta(days=30)
        ).order_by('recorded_at')
        
        price_history[asset] = [
            {'date': h.recorded_at.strftime('%Y-%m-%d'), 'price': float(h.price_usd)}
            for h in history
        ]
    
    # Get current prices
    current_prices = {
        'BTC': PriceService.get_btc_price(),
        'GOLD': PriceService.get_gold_price(),
        'TSLA': PriceService.get_tesla_price(),
    }
    
    context = {
        'portfolio': portfolio_summary,
        'holdings': holdings_data,
        'recent_transactions': recent_transactions,
        'pending_orders': pending_orders,
        'price_history': price_history,
        'current_prices': current_prices,
        'total_value': portfolio_summary.get('current_value', 0),
        'total_profit_loss': portfolio_summary.get('total_profit_loss_usd', 0),
        'total_profit_loss_pct': portfolio_summary.get('total_profit_loss_percentage', 0),
        'kyc_status': kyc_status,
    }
    
    return render(request, 'accounts/dashboard.html', context)


@login_required
def portfolio_data_api(request):
    """
    API endpoint for real-time portfolio updates (for AJAX)
    Returns JSON data for dashboard refresh
    """
    from django.http import JsonResponse
    
    portfolio_summary = PortfolioService.get_portfolio_summary(request.user)
    
    return JsonResponse({
        'total_value': float(portfolio_summary.get('current_value', 0)),
        'total_profit_loss': float(portfolio_summary.get('total_profit_loss_usd', 0)),
        'total_profit_loss_pct': float(portfolio_summary.get('total_profit_loss_percentage', 0)),
        'current_prices': {
            'BTC': float(PriceService.get_btc_price()),
            'GOLD': float(PriceService.get_gold_price()),
            'TSLA': float(PriceService.get_tesla_price()),
        }
    })
