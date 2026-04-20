"""
Order Service - Handles investment order creation and processing
"""
from decimal import Decimal
from django.utils import timezone
from django.contrib import messages
from accounts.models.orders import InvestmentOrder, OrderHistory
from accounts.models.portfolio import Portfolio, Holding
from accounts.models.transactions import Transaction
from accounts.services.price_service import PriceService
from accounts.constants.investment_products import WALLET_ADDRESSES, TESLA_TOKEN_RATIO


class OrderService:
    """
    Service to manage investment orders
    """
    
    @classmethod
    def create_order(cls, user, asset_type, amount_usd, payment_method):
        """
        Create a new investment order
        Returns: (order, crypto_amount_expected, wallet_address)
        """
        # Validate amount
        if amount_usd < 50:
            raise ValueError("Minimum investment is $50")
        
        if amount_usd > 100000:
            raise ValueError("Maximum investment is $100,000")
        
        # Get current crypto price for conversion
        crypto_price = PriceService.get_price(payment_method)
        if crypto_price == 0:
            raise ValueError(f"Unable to get price for {payment_method}")
        
        # Calculate crypto amount expected
        crypto_amount_expected = amount_usd / crypto_price
        
        # Get company wallet address for this payment method
        wallet_address = WALLET_ADDRESSES.get(payment_method)
        if not wallet_address:
            raise ValueError(f"No wallet address configured for {payment_method}")
        
        # Create order
        order = InvestmentOrder.objects.create(
            user=user,
            asset_type=asset_type,
            amount_usd=amount_usd,
            payment_method=payment_method,
            crypto_amount_expected=crypto_amount_expected,
            crypto_price_at_order=crypto_price,
            company_wallet_address=wallet_address,
            status='PENDING'
        )
        
        # Create order history entry
        OrderHistory.objects.create(
            order=order,
            old_status='',
            new_status='PENDING',
            notes=f"Order created for ${amount_usd} of {asset_type}"
        )
        
        return order, crypto_amount_expected, wallet_address
    
    @classmethod
    def submit_payment_proof(cls, order_id, user, transaction_hash, screenshot_file=None):
        """
        User submits payment proof after sending crypto
        """
        try:
            order = InvestmentOrder.objects.get(id=order_id, user=user)
        except InvestmentOrder.DoesNotExist:
            raise ValueError("Order not found")
        
        if order.status != 'PENDING':
            raise ValueError(f"Cannot submit proof for order with status: {order.status}")
        
        # Check if order expired
        if order.is_expired():
            order.mark_expired()
            raise ValueError("Order has expired. Please create a new order.")
        
        # Mark as awaiting verification
        order.mark_awaiting_verification(transaction_hash, screenshot_file)
        
        # Create history
        OrderHistory.objects.create(
            order=order,
            old_status='PENDING',
            new_status='AWAITING_VERIFICATION',
            notes=f"Payment proof submitted. TXID: {transaction_hash[:20]}..."
        )
        
        return order
    
    @classmethod
    def verify_payment(cls, order_id, admin_user, crypto_received, usd_received):
        """
        Admin verifies payment on blockchain
        """
        try:
            order = InvestmentOrder.objects.get(id=order_id)
        except InvestmentOrder.DoesNotExist:
            raise ValueError("Order not found")
        
        if order.status != 'AWAITING_VERIFICATION':
            raise ValueError(f"Cannot verify order with status: {order.status}")
        
        # Mark as verified
        order.mark_verified(admin_user, crypto_received, usd_received)
        
        # Create history
        OrderHistory.objects.create(
            order=order,
            old_status='AWAITING_VERIFICATION',
            new_status='VERIFIED',
            changed_by=admin_user,
            notes=f"Payment verified. Received {crypto_received} {order.payment_method} (${usd_received})"
        )
        
        return order
    
    @classmethod
    def complete_order(cls, order_id, admin_user):
        """
        Complete the order and update user's portfolio
        """
        try:
            order = InvestmentOrder.objects.get(id=order_id)
        except InvestmentOrder.DoesNotExist:
            raise ValueError("Order not found")
        
        if order.status != 'VERIFIED':
            raise ValueError(f"Cannot complete order with status: {order.status}")
        
        # Calculate quantity to add based on asset type
        if order.asset_type == 'BTC':
            # For Bitcoin, convert USD to BTC
            btc_price = PriceService.get_btc_price()
            quantity = order.usd_amount_received / btc_price
            
        elif order.asset_type == 'GOLD':
            # For Gold, convert USD to ounces
            gold_price = PriceService.get_gold_price()
            quantity = order.usd_amount_received / gold_price
            
        elif order.asset_type == 'TSLA':
            # For Tesla Synthetic, convert USD to tokens
            tesla_price = PriceService.get_tesla_price()
            # 1 token = 1/1000 of a share
            shares = order.usd_amount_received / tesla_price
            quantity = shares * TESLA_TOKEN_RATIO  # Tokens
            
        else:
            raise ValueError(f"Unknown asset type: {order.asset_type}")
        
        # Get or create portfolio and holding
        portfolio, _ = Portfolio.objects.get_or_create(user=order.user)
        holding, created = Holding.objects.get_or_create(
            portfolio=portfolio,
            asset_type=order.asset_type,
            defaults={
                'quantity': 0,
                'average_price_usd': 0,
                'cost_basis_usd': 0,
                'current_value_usd': 0
            }
        )
        
        # Add to holding
        asset_price = PriceService.get_price(order.asset_type)
        holding.add_quantity(quantity, asset_price)
        
        # Update portfolio total invested
        portfolio.total_invested_usd += order.usd_amount_received
        portfolio.save()
        
        # Also update cash balance (the crypto used for payment)
        cls._update_cash_balance(portfolio, order, order.usd_amount_received)
        
        # Create transaction record
        Transaction.objects.create(
            user=order.user,
            order=order,
            transaction_type='PURCHASE',
            asset_type=order.asset_type,
            amount_usd=order.usd_amount_received,
            quantity=quantity,
            price_usd=asset_price,
            payment_method=order.payment_method,
            crypto_amount=order.crypto_amount_received,
            transaction_hash=order.transaction_hash,
            admin_notes=f"Order completed by {admin_user.username}"
        )
        
        # Mark order as completed
        order.mark_completed()
        
        # Create history
        OrderHistory.objects.create(
            order=order,
            old_status='VERIFIED',
            new_status='COMPLETED',
            changed_by=admin_user,
            notes=f"Order completed. Added {quantity} {order.asset_type} to portfolio."
        )
        
        return order, holding, quantity
    
    @classmethod
    def reject_order(cls, order_id, admin_user, reason):
        """
        Admin rejects an order
        """
        try:
            order = InvestmentOrder.objects.get(id=order_id)
        except InvestmentOrder.DoesNotExist:
            raise ValueError("Order not found")
        
        if order.status not in ['AWAITING_VERIFICATION', 'PENDING']:
            raise ValueError(f"Cannot reject order with status: {order.status}")
        
        order.mark_rejected(admin_user, reason)
        
        # Create history
        OrderHistory.objects.create(
            order=order,
            old_status=order.status,
            new_status='REJECTED',
            changed_by=admin_user,
            notes=f"Order rejected. Reason: {reason}"
        )
        
        return order
    
    @classmethod
    def cancel_order(cls, order_id, user):
        """
        User cancels their own pending order
        """
        try:
            order = InvestmentOrder.objects.get(id=order_id, user=user)
        except InvestmentOrder.DoesNotExist:
            raise ValueError("Order not found")
        
        if order.status != 'PENDING':
            raise ValueError(f"Cannot cancel order with status: {order.status}")
        
        order.mark_cancelled()
        
        # Create history
        OrderHistory.objects.create(
            order=order,
            old_status='PENDING',
            new_status='CANCELLED',
            notes="Order cancelled by user"
        )
        
        return order
    
    @classmethod
    def _update_cash_balance(cls, portfolio, order, usd_amount):
        """
        Update the user's cash balance in the crypto they used
        """
        if order.payment_method == 'BTC':
            # Convert USD to BTC for balance
            btc_price = PriceService.get_btc_price()
            btc_amount = usd_amount / btc_price
            portfolio.btc_balance += btc_amount
            
        elif order.payment_method == 'ETH':
            eth_price = PriceService.get_eth_price()
            eth_amount = usd_amount / eth_price
            portfolio.eth_balance += eth_amount
            
        elif order.payment_method == 'USDT':
            # USDT is 1:1 with USD
            portfolio.usdt_balance += usd_amount
        
        portfolio.save()
    
    @classmethod
    def process_expired_orders(cls):
        """
        Scheduled task to mark expired orders
        """
        expired_orders = InvestmentOrder.objects.filter(status='PENDING')
        count = 0
        for order in expired_orders:
            if order.is_expired():
                order.mark_expired()
                OrderHistory.objects.create(
                    order=order,
                    old_status='PENDING',
                    new_status='EXPIRED',
                    notes="Order expired automatically"
                )
                count += 1
        return count