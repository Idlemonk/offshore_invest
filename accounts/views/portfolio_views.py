"""
Portfolio Views - User portfolio page with holdings and charts
"""
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from decimal import Decimal
from accounts.services.portfolio_service import PortfolioService
from accounts.services.price_service import PriceService
from accounts.models.portfolio import Holding, Portfolio


@login_required
def portfolio_page(request):
    """
    User portfolio page with holdings and charts
    """
    # Get portfolio summary
    portfolio_summary = PortfolioService.get_portfolio_summary(request.user)
    
    # Get holdings data
    holdings = []
    try:
        portfolio = request.user.portfolio
        holdings_qs = portfolio.holdings.all()
        
        for holding in holdings_qs:
            current_price = PriceService.get_price(holding.asset_type)
            holdings.append({
                'asset_type': holding.asset_type,
                'asset_name': holding.get_asset_type_display(),
                'quantity': holding.quantity,
                'avg_price': holding.average_price_usd,
                'current_price': current_price,
                'current_value': holding.current_value_usd,
                'cost_basis': holding.cost_basis_usd,
                'profit_loss': holding.profit_loss_usd,
                'profit_loss_pct': holding.profit_loss_percentage,
            })
    except Portfolio.DoesNotExist:
        pass
    
    # Get cash balances
    cash_balances = {
        'BTC': 0,
        'ETH': 0,
        'USDT': 0,
    }
    try:
        portfolio = request.user.portfolio
        cash_balances['BTC'] = portfolio.btc_balance
        cash_balances['ETH'] = portfolio.eth_balance
        cash_balances['USDT'] = portfolio.usdt_balance
    except Portfolio.DoesNotExist:
        pass
    
    # Calculate total cash value in USD
    btc_price = PriceService.get_btc_price()
    eth_price = PriceService.get_eth_price()
    cash_value_usd = (cash_balances['BTC'] * btc_price) + (cash_balances['ETH'] * eth_price) + cash_balances['USDT']
    
    context = {
        'holdings': holdings,
        'cash_balances': cash_balances,
        'cash_value_usd': cash_value_usd,
        'total_invested': portfolio_summary.get('total_invested', 0),
        'current_value': portfolio_summary.get('current_value', 0),
        'total_profit_loss': portfolio_summary.get('total_profit_loss_usd', 0),
        'total_profit_loss_pct': portfolio_summary.get('total_profit_loss_percentage', 0),
        'has_holdings': len(holdings) > 0,
    }
    return render(request, 'accounts/portfolio.html', context)
