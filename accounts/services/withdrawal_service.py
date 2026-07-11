"""
Withdrawal Service - Handles all withdrawal logic
"""
from decimal import Decimal
from django.utils import timezone
from django.contrib import messages
from accounts.models.withdrawal import WithdrawalRequest, WithdrawalRule
from accounts.models.portfolio import Portfolio
from accounts.models.transactions import Transaction
from accounts.models.audit_logs import AuditLog
from accounts.services.portfolio_service import PortfolioService
from accounts.services.price_service import PriceService


class WithdrawalService:
    """
    Service to manage user withdrawals
    """
    
    @classmethod
    def get_withdrawal_rules(cls):
        """Get current withdrawal rules, create defaults if none exist"""
        rule = WithdrawalRule.objects.first()
        if not rule:
            rule = WithdrawalRule.objects.create()
        return rule
    
    @classmethod
    def validate_withdrawal(cls, user, amount_usd, withdrawal_type):
        """
        Validate if a withdrawal request is valid
        Returns (is_valid, error_message)
        """
        # Check if user has KYC verified
        try:
            kyc = user.kyc
            if kyc.status != 'VERIFIED':
                return False, "KYC verification required to withdraw. Please complete KYC."
        except:
            return False, "KYC verification required to withdraw. Please complete KYC."
        
        # Check minimum amount
        rules = cls.get_withdrawal_rules()
        if amount_usd < rules.min_withdrawal_usd:
            return False, f"Minimum withdrawal is ${rules.min_withdrawal_usd}"
        
        # Check maximum amount
        if amount_usd > rules.max_withdrawal_usd:
            return False, f"Maximum withdrawal per request is ${rules.max_withdrawal_usd}"
        
        # Check daily limit
        daily_total = cls.get_daily_withdrawal_total(user)
        if daily_total + amount_usd > rules.daily_withdrawal_limit_usd:
            return False, f"Daily withdrawal limit is ${rules.daily_withdrawal_limit_usd}. Remaining: ${rules.daily_withdrawal_limit_usd - daily_total}"
        
        # Check if user has sufficient balance
        portfolio = PortfolioService.get_portfolio_summary(user)
        total_value = portfolio.get('current_value', 0)
        
        if amount_usd > total_value:
            return False, f"Insufficient balance. Available: ${total_value:,.2f}"
        
        # For ATM card withdrawals, check 40% rule
        if withdrawal_type == 'CARD':
            card_max = total_value * Decimal(str(rules.card_max_percentage)) / Decimal('100')
            if amount_usd > card_max:
                return False, f"ATM card withdrawal limit is {rules.card_max_percentage}% of portfolio (${card_max:,.2f})"
        
        return True, None
    
    @classmethod
    def create_withdrawal(cls, user, amount_usd, withdrawal_type, destination_address=None, card_percentage=None):
        """
        Create a new withdrawal request
        """
        # Validate first
        is_valid, error = cls.validate_withdrawal(user, amount_usd, withdrawal_type)
        if not is_valid:
            raise ValueError(error)
        
        # Calculate fee
        rules = cls.get_withdrawal_rules()
        if withdrawal_type == 'CRYPTO':
            fee_percentage = rules.crypto_fee_percentage
        else:
            fee_percentage = rules.card_fee_percentage
        
        fee_amount = amount_usd * (fee_percentage / Decimal('100'))
        net_amount = amount_usd - fee_amount
        
        # Create withdrawal request
        withdrawal = WithdrawalRequest.objects.create(
            user=user,
            withdrawal_type=withdrawal_type,
            amount_usd=amount_usd,
            destination_address=destination_address or '',
            card_percentage=card_percentage or 40,
            card_amount=amount_usd if withdrawal_type == 'CARD' else None,
            status='PENDING'
        )
        
        # Create transaction record
        Transaction.objects.create(
            user=user,
            transaction_type='WITHDRAWAL',
            asset_type='CASH',
            amount_usd=amount_usd,
            quantity=0,
            price_usd=1,
            admin_notes=f"Withdrawal request #{withdrawal.id} - Fee: ${fee_amount:,.2f}"
        )
        
        return withdrawal
    
    @classmethod
    def get_daily_withdrawal_total(cls, user):
        """Calculate total withdrawals today"""
        today = timezone.now().date()
        today_start = timezone.make_aware(
            timezone.datetime.combine(today, timezone.datetime.min.time())
        )
        total = WithdrawalRequest.objects.filter(
            user=user,
            status='COMPLETED',
            created_at__gte=today_start
        ).aggregate(total=models.Sum('amount_usd'))['total'] or Decimal('0')
        return total
    
    @classmethod
    def approve_withdrawal(cls, withdrawal_id, admin_user, txid=None):
        """
        Admin approves and processes a withdrawal
        """
        withdrawal = WithdrawalRequest.objects.get(id=withdrawal_id)
        
        if withdrawal.status != 'PENDING':
            raise ValueError(f"Cannot process withdrawal with status: {withdrawal.status}")
        
        # Mark as processing
        withdrawal.mark_processing(admin_user)
        
        # Calculate fee
        rules = cls.get_withdrawal_rules()
        if withdrawal.withdrawal_type == 'CRYPTO':
            fee_percentage = rules.crypto_fee_percentage
        else:
            fee_percentage = rules.card_fee_percentage
        
        fee_amount = withdrawal.amount_usd * (fee_percentage / Decimal('100'))
        net_amount = withdrawal.amount_usd - fee_amount
        
        # Update user's portfolio (subtract the amount)
        portfolio = Portfolio.objects.get(user=withdrawal.user)
        
        # Determine which balance to deduct from
        if withdrawal.withdrawal_type == 'CRYPTO':
            # For crypto withdrawals, deduct from the cash balance of that crypto
            if withdrawal.crypto_type == 'BTC':
                # Convert USD to BTC
                btc_price = PriceService.get_btc_price()
                btc_amount = withdrawal.amount_usd / btc_price
                portfolio.btc_balance -= btc_amount
            elif withdrawal.crypto_type == 'ETH':
                eth_price = PriceService.get_eth_price()
                eth_amount = withdrawal.amount_usd / eth_price
                portfolio.eth_balance -= eth_amount
            elif withdrawal.crypto_type == 'USDT':
                portfolio.usdt_balance -= withdrawal.amount_usd
        else:
            # For card withdrawals, deduct from USDT (or whichever balance is highest)
            # Simple approach: deduct from USDT first, then fallback
            if portfolio.usdt_balance >= withdrawal.amount_usd:
                portfolio.usdt_balance -= withdrawal.amount_usd
            else:
                # Complex case - would need to sell holdings
                # For now, we'll handle this in the admin interface
                pass
        
        portfolio.save()
        
        # Mark as completed
        withdrawal.mark_completed(admin_user, txid)
        
        # Log the action
        AuditLog.log(
            admin_user=admin_user,
            action='WITHDRAWAL_APPROVED',
            affected_user=withdrawal.user,
            details={
                'withdrawal_id': withdrawal.id,
                'amount': float(withdrawal.amount_usd),
                'type': withdrawal.withdrawal_type,
                'net_amount': float(net_amount),
                'fee': float(fee_amount),
            },
            ip_address=admin_user.profile.last_login_ip if hasattr(admin_user, 'profile') else None
        )
        
        return withdrawal
    
    @classmethod
    def reject_withdrawal(cls, withdrawal_id, admin_user, reason):
        """
        Admin rejects a withdrawal
        """
        withdrawal = WithdrawalRequest.objects.get(id=withdrawal_id)
        
        if withdrawal.status != 'PENDING':
            raise ValueError(f"Cannot reject withdrawal with status: {withdrawal.status}")
        
        withdrawal.mark_rejected(admin_user, reason)
        
        AuditLog.log(
            admin_user=admin_user,
            action='WITHDRAWAL_REJECTED',
            affected_user=withdrawal.user,
            details={
                'withdrawal_id': withdrawal.id,
                'reason': reason,
            },
            ip_address=admin_user.profile.last_login_ip if hasattr(admin_user, 'profile') else None
        )
        
        return withdrawal
    
    @classmethod
    def get_user_withdrawals(cls, user, limit=20):
        """Get user's withdrawal history"""
        return WithdrawalRequest.objects.filter(user=user).order_by('-created_at')[:limit]


# Import models for aggregation
from django.db import models

