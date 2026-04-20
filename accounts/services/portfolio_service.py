"""
Portfolio Service - Calculates portfolio values and profit/loss
"""
from decimal import Decimal
from accounts.models.portfolio import Portfolio, Holding
from accounts.models.transactions import PriceHistory
from accounts.services.price_service import PriceService


class PortfolioService:
    """
    Service to manage portfolio calculations
    """
    
    @classmethod
    def refresh_portfolio_value(cls, user):
        """
        Refresh the current value of a user's entire portfolio
        """
        try:
            portfolio = user.portfolio
        except Portfolio.DoesNotExist:
            portfolio = Portfolio.objects.create(user=user)
        
        total_value = Decimal('0')
        
        for holding in portfolio.holdings.all():
            # Get current price for this asset
            current_price = PriceService.get_price(holding.asset_type)
            
            # Update holding's current value
            holding.current_value_usd = holding.quantity * current_price
            holding.save(update_fields=['current_value_usd'])
            
            total_value += holding.current_value_usd
        
        # Add cash balances (already in USD equivalent for USDT, but BTC/ETH need conversion)
        if portfolio.btc_balance > 0:
            btc_price = PriceService.get_btc_price()
            total_value += portfolio.btc_balance * btc_price
        
        if portfolio.eth_balance > 0:
            eth_price = PriceService.get_eth_price()
            total_value += portfolio.eth_balance * eth_price
        
        if portfolio.usdt_balance > 0:
            total_value += portfolio.usdt_balance
        
        # Update portfolio
        portfolio.current_value_usd = total_value
        portfolio.save()
        
        return portfolio
    
    @classmethod
    def get_portfolio_summary(cls, user):
        """
        Get comprehensive portfolio summary
        """
        portfolio = cls.refresh_portfolio_value(user)
        
        holdings_data = []
        for holding in portfolio.holdings.all():
            current_price = PriceService.get_price(holding.asset_type)
            
            holdings_data.append({
                'asset_type': holding.asset_type,
                'quantity': holding.quantity,
                'average_price': holding.average_price_usd,
                'current_price': current_price,
                'cost_basis': holding.cost_basis_usd,
                'current_value': holding.current_value_usd,
                'profit_loss_usd': holding.profit_loss_usd,
                'profit_loss_percentage': holding.profit_loss_percentage,
            })
        
        # Cash balances in USD
        cash_btc_usd = portfolio.btc_balance * PriceService.get_btc_price() if portfolio.btc_balance > 0 else Decimal('0')
        cash_eth_usd = portfolio.eth_balance * PriceService.get_eth_price() if portfolio.eth_balance > 0 else Decimal('0')
        cash_usdt_usd = portfolio.usdt_balance
        
        total_cash_usd = cash_btc_usd + cash_eth_usd + cash_usdt_usd
        
        return {
            'portfolio': portfolio,
            'holdings': holdings_data,
            'total_invested': portfolio.total_invested_usd,
            'current_value': portfolio.current_value_usd,
            'total_profit_loss_usd': portfolio.total_profit_loss_usd,
            'total_profit_loss_percentage': portfolio.total_profit_loss_percentage,
            'cash_balance_btc': portfolio.btc_balance,
            'cash_balance_eth': portfolio.eth_balance,
            'cash_balance_usdt': portfolio.usdt_balance,
            'cash_balance_usd_total': total_cash_usd,
        }
    
    @classmethod
    def calculate_profit_loss_simple(cls, holding):
        """
        Simple profit/loss calculation
        Formula: (Current Price - Average Purchase Price) × Quantity
        """
        current_price = PriceService.get_price(holding.asset_type)
        return (current_price - holding.average_price_usd) * holding.quantity
    
    @classmethod
    def get_asset_allocation(cls, user):
        """
        Get asset allocation percentages
        """
        portfolio = cls.refresh_portfolio_value(user)
        
        if portfolio.current_value_usd == 0:
            return {}
        
        allocation = {}
        for holding in portfolio.holdings.all():
            percentage = (holding.current_value_usd / portfolio.current_value_usd) * 100
            allocation[holding.asset_type] = round(percentage, 2)
        
        # Add cash as an asset class
        btc_price = PriceService.get_btc_price()
        eth_price = PriceService.get_eth_price()
        
        cash_value = (portfolio.btc_balance * btc_price) + (portfolio.eth_balance * eth_price) + portfolio.usdt_balance
        if cash_value > 0:
            percentage = (cash_value / portfolio.current_value_usd) * 100
            allocation['CASH'] = round(percentage, 2)
        
        return allocation