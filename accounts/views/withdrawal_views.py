"""
Withdrawal Views - User withdrawal interface
"""
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from decimal import Decimal
from accounts.services.withdrawal_service import WithdrawalService
from accounts.services.portfolio_service import PortfolioService
from accounts.models.withdrawal import WithdrawalRequest
from accounts.models.wallet_addresses import WalletAddress


@login_required
def withdrawal_page(request):
    """
    Main withdrawal page
    """
    # Check KYC
    try:
        kyc = request.user.kyc
        if kyc.status != 'VERIFIED':
            messages.warning(request, 'KYC verification required to withdraw funds.')
            return redirect('accounts:kyc_status')
    except:
        messages.warning(request, 'KYC verification required to withdraw funds.')
        return redirect('accounts:kyc_wizard')
    
    # Get user's portfolio summary
    portfolio = PortfolioService.get_portfolio_summary(request.user)
    
    # Get user's saved wallet addresses
    wallet_addresses = WalletAddress.objects.filter(user=request.user, is_verified=True)
    
    # Get withdrawal rules
    rules = WithdrawalService.get_withdrawal_rules()
    
    # Calculate max card withdrawal (40% of portfolio)
    total_value = portfolio.get('current_value', 0)
    card_max = total_value * Decimal(str(rules.card_max_percentage)) / Decimal('100')
    
    context = {
        'portfolio': portfolio,
        'wallet_addresses': wallet_addresses,
        'rules': rules,
        'card_max': card_max,
        'total_value': total_value,
        'min_withdrawal': rules.min_withdrawal_usd,
        'max_withdrawal': rules.max_withdrawal_usd,
        'daily_limit': rules.daily_withdrawal_limit_usd,
    }
    return render(request, 'accounts/withdrawal.html', context)


@login_required
def create_withdrawal(request):
    """
    Create a withdrawal request
    """
    if request.method != 'POST':
        return redirect('accounts:withdrawal')
    
    withdrawal_type = request.POST.get('withdrawal_type')
    amount_usd = Decimal(request.POST.get('amount_usd', '0'))
    destination_address = request.POST.get('destination_address', '')
    crypto_type = request.POST.get('crypto_type', 'BTC')
    
    try:
        withdrawal = WithdrawalService.create_withdrawal(
            user=request.user,
            amount_usd=amount_usd,
            withdrawal_type=withdrawal_type,
            destination_address=destination_address,
            card_percentage=40
        )
        
        messages.success(
            request,
            f"Withdrawal request #{withdrawal.id} created! Please wait for admin approval."
        )
        return redirect('accounts:withdrawal_history')
        
    except ValueError as e:
        messages.error(request, str(e))
        return redirect('accounts:withdrawal')


@login_required
def withdrawal_history(request):
    """
    User's withdrawal history
    """
    withdrawals = WithdrawalService.get_user_withdrawals(request.user)
    
    context = {
        'withdrawals': withdrawals,
    }
    return render(request, 'accounts/withdrawal_history.html', context)


@login_required
def withdrawal_detail(request, withdrawal_id):
    """
    View withdrawal details
    """
    withdrawal = get_object_or_404(WithdrawalRequest, id=withdrawal_id, user=request.user)
    
    context = {
        'withdrawal': withdrawal,
    }
    return render(request, 'accounts/withdrawal_detail.html', context)


@login_required
def cancel_withdrawal(request, withdrawal_id):
    """
    Cancel a pending withdrawal
    """
    withdrawal = get_object_or_404(WithdrawalRequest, id=withdrawal_id, user=request.user)
    
    if withdrawal.status == 'PENDING':
        withdrawal.mark_cancelled()
        messages.success(request, f"Withdrawal #{withdrawal.id} cancelled.")
    else:
        messages.error(request, f"Cannot cancel withdrawal with status: {withdrawal.status}")
    
    return redirect('accounts:withdrawal_history')
