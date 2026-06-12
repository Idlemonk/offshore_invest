"""
User Manager - Complete user management for admin
"""
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.models import User
from django.contrib import messages
from django.contrib.auth import login as auth_login
from django.core.paginator import Paginator
from decimal import Decimal
from accounts.models.kyc import KYC, KYCDocument
from accounts.models.portfolio import Portfolio, Holding
from accounts.models.orders import InvestmentOrder
from accounts.models.transactions import Transaction
from accounts.models.audit_logs import AuditLog
from accounts.services.price_service import PriceService
from accounts.admin_tools.decorators import superuser_required


@superuser_required
def user_list(request):
    """
    List all users with search and pagination
    """
    search_query = request.GET.get('search', '')
    
    if search_query:
        users = User.objects.filter(
            username__icontains=search_query
        ) | User.objects.filter(
            email__icontains=search_query
        )
    else:
        users = User.objects.all()
    
    users = users.order_by('-date_joined')
    
    paginator = Paginator(users, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'search_query': search_query,
        'total_users': User.objects.count(),
    }
    return render(request, 'admin/user_list.html', context)


@superuser_required
def user_detail(request, user_id):
    """
    Complete user detail view with all management options
    """
    user_obj = get_object_or_404(User, id=user_id)
    
    # Basic user info
    user_info = {
        'username': user_obj.username,
        'email': user_obj.email,
        'first_name': user_obj.first_name,
        'last_name': user_obj.last_name,
        'date_joined': user_obj.date_joined,
        'last_login': user_obj.last_login,
        'is_active': user_obj.is_active,
    }
    
    # KYC status and documents
    try:
        kyc = user_obj.kyc
        kyc_documents = kyc.documents.all()
        kyc_status = kyc.status
    except KYC.DoesNotExist:
        kyc = None
        kyc_documents = []
        kyc_status = 'NOT_STARTED'
    
    # Portfolio holdings
    try:
        portfolio = user_obj.portfolio
        holdings = portfolio.holdings.all()
        cash_btc = portfolio.btc_balance
        cash_eth = portfolio.eth_balance
        cash_usdt = portfolio.usdt_balance
    except Portfolio.DoesNotExist:
        portfolio = None
        holdings = []
        cash_btc = cash_eth = cash_usdt = Decimal('0')
    
    # Order history
    orders = InvestmentOrder.objects.filter(user=user_obj).order_by('-created_at')[:20]
    
    # Transaction history
    transactions = Transaction.objects.filter(user=user_obj).order_by('-created_at')[:20]
    
    # Current prices for calculations
    current_prices = {
        'BTC': PriceService.get_btc_price(),
        'GOLD': PriceService.get_gold_price(),
        'TSLA': PriceService.get_tesla_price(),
    }
    
    context = {
        'user_obj': user_obj,
        'user_info': user_info,
        'kyc': kyc,
        'kyc_documents': kyc_documents,
        'kyc_status': kyc_status,
        'portfolio': portfolio,
        'holdings': holdings,
        'cash_btc': cash_btc,
        'cash_eth': cash_eth,
        'cash_usdt': cash_usdt,
        'orders': orders,
        'transactions': transactions,
        'current_prices': current_prices,
    }
    return render(request, 'admin/user_detail.html', context)


@superuser_required
def add_holding(request, user_id):
    """
    Manually add holdings to user's portfolio
    """
    if request.method != 'POST':
        return redirect('admin_tools:user_detail', user_id=user_id)
    
    user_obj = get_object_or_404(User, id=user_id)
    asset_type = request.POST.get('asset_type')
    quantity = Decimal(request.POST.get('quantity', '0'))
    price_usd = Decimal(request.POST.get('price_usd', '0'))
    
    if quantity <= 0 or price_usd <= 0:
        messages.error(request, "Quantity and price must be positive")
        return redirect('admin_tools:user_detail', user_id=user_id)
    
    # Get or create portfolio
    portfolio, _ = Portfolio.objects.get_or_create(user=user_obj)
    
    # Get or create holding
    holding, created = Holding.objects.get_or_create(
        portfolio=portfolio,
        asset_type=asset_type,
        defaults={
            'quantity': 0,
            'average_price_usd': 0,
            'cost_basis_usd': 0,
            'current_value_usd': 0
        }
    )
    
    # Add quantity
    holding.add_quantity(quantity, price_usd)
    
    # Update portfolio total invested
    portfolio.total_invested_usd += quantity * price_usd
    portfolio.save()
    
    # Create transaction record
    Transaction.objects.create(
        user=user_obj,
        transaction_type='ADMIN_ADJUSTMENT',
        asset_type=asset_type,
        amount_usd=quantity * price_usd,
        quantity=quantity,
        price_usd=price_usd,
        admin_notes=f"Manual addition by {request.user.username}"
    )
    
    AuditLog.log(
        admin_user=request.user,
        action='HOLDING_ADDED',
        affected_user=user_obj,
        details={'asset': asset_type, 'quantity': float(quantity), 'price': float(price_usd)},
        ip_address=request.META.get('REMOTE_ADDR')
    )
    
    messages.success(request, f"Added {quantity} {asset_type} to {user_obj.username}")
    return redirect('admin_tools:user_detail', user_id=user_id)


@superuser_required
def adjust_balance(request, user_id):
    """
    Adjust user's cash balance
    """
    if request.method != 'POST':
        return redirect('admin_tools:user_detail', user_id=user_id)
    
    user_obj = get_object_or_404(User, id=user_id)
    currency = request.POST.get('currency')  # BTC, ETH, USDT
    amount = Decimal(request.POST.get('amount', '0'))
    
    portfolio, _ = Portfolio.objects.get_or_create(user=user_obj)
    
    if currency == 'BTC':
        portfolio.btc_balance += amount
    elif currency == 'ETH':
        portfolio.eth_balance += amount
    elif currency == 'USDT':
        portfolio.usdt_balance += amount
    else:
        messages.error(request, "Invalid currency")
        return redirect('admin_tools:user_detail', user_id=user_id)
    
    portfolio.save()
    
    AuditLog.log(
        admin_user=request.user,
        action='CASH_ADJUSTED',
        affected_user=user_obj,
        details={'currency': currency, 'amount': float(amount)},
        ip_address=request.META.get('REMOTE_ADDR')
    )
    
    messages.success(request, f"Adjusted {currency} balance for {user_obj.username}")
    return redirect('admin_tools:user_detail', user_id=user_id)


@superuser_required
def freeze_user(request, user_id):
    """
    Freeze or unfreeze user account
    """
    if request.method != 'POST':
        return redirect('admin_tools:user_detail', user_id=user_id)
    
    user_obj = get_object_or_404(User, id=user_id)
    action = request.POST.get('action')  # 'freeze' or 'unfreeze'
    
    if action == 'freeze':
        user_obj.is_active = False
        user_obj.save()
        action_name = 'USER_FROZEN'
        message = f"User {user_obj.username} has been frozen"
    else:
        user_obj.is_active = True
        user_obj.save()
        action_name = 'USER_UNFROZEN'
        message = f"User {user_obj.username} has been unfrozen"
    
    AuditLog.log(
        admin_user=request.user,
        action=action_name,
        affected_user=user_obj,
        details={},
        ip_address=request.META.get('REMOTE_ADDR')
    )
    
    messages.warning(request, message)
    return redirect('admin_tools:user_detail', user_id=user_id)


@superuser_required
def impersonate_user(request, user_id):
    """
    Impersonate a user (see what they see)
    """
    user_obj = get_object_or_404(User, id=user_id)
    
    # Log the impersonation
    AuditLog.log(
        admin_user=request.user,
        action='USER_IMPERSONATED',
        affected_user=user_obj,
        details={},
        ip_address=request.META.get('REMOTE_ADDR')
    )
    
    # Login as the user
    auth_login(request, user_obj)
    
    messages.info(request, f"You are now impersonating {user_obj.username}. You are seeing what they see.")
    return redirect('accounts:dashboard')
