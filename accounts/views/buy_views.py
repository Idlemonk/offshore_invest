"""
Buy Views - Handle investment purchases
"""
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from decimal import Decimal
from accounts.services.price_service import PriceService
from accounts.services.order_service import OrderService
from accounts.models.portfolio import InvestmentProduct
from accounts.models.kyc import KYC


@login_required
def buy_page(request):
    """
    Main buy page - select product and amount
    Note: Users only need to be logged in, NOT KYC verified
    """
    # No KYC check - only login required
    
    # Get available investment products
    products = InvestmentProduct.objects.filter(is_active=True)
    
    # Get current prices
    prices = {
        'BTC': PriceService.get_btc_price(),
        'GOLD': PriceService.get_gold_price(),
        'TSLA': PriceService.get_tesla_price(),
    }
    
    # Attach price to each product
    for product in products:
        product.current_price = prices.get(product.product_type, 0)

        
    context = {
        'products': products,
        'prices': prices,
    }
    return render(request, 'accounts/buy.html', context)
    
    # Get available investment products
    products = InvestmentProduct.objects.filter(is_active=True)
    
    # Get current prices
    prices = {
        'BTC': PriceService.get_btc_price(),
        'GOLD': PriceService.get_gold_price(),
        'TSLA': PriceService.get_tesla_price(),
    }
    
    context = {
        'products': products,
        'prices': prices,
    }
    return render(request, 'accounts/buy.html', context)

@login_required
def create_order(request, product_type):
    """
    Create an investment order
    """
    # No KYC check - only login required
    
    if request.method != 'POST':
        return redirect('accounts:buy')
    
    # ... rest of the code ...

    
    amount_str = request.POST.get('amount')
    payment_method = request.POST.get('payment_method')
    
    if not amount_str or not payment_method:
        messages.error(request, 'Please enter an amount and select payment method.')
        return redirect('accounts:buy')
    
    try:
        amount = Decimal(amount_str)
        if amount < 50:
            messages.error(request, 'Minimum investment is $50.')
            return redirect('accounts:buy')
        if amount > 100000:
            messages.error(request, 'Maximum investment is $100,000.')
            return redirect('accounts:buy')
    except:
        messages.error(request, 'Invalid amount.')
        return redirect('accounts:buy')
    
    try:
        order, crypto_amount, wallet_address = OrderService.create_order(
            user=request.user,
            asset_type=product_type,
            amount_usd=amount,
            payment_method=payment_method
        )
        
        # Store order info in session for the payment proof page
        request.session['pending_order_id'] = order.id
        
        context = {
            'order': order,
            'crypto_amount': crypto_amount,
            'wallet_address': wallet_address,
            'product_type': product_type,
        }
        return render(request, 'accounts/payment_instructions.html', context)
        
    except Exception as e:
        messages.error(request, f'Error creating order: {str(e)}')
        return redirect('accounts:buy')


@login_required
def submit_payment_proof(request, order_id):
    """
    Submit payment proof after sending crypto
    """
    order = get_object_or_404(InvestmentOrder, id=order_id, user=request.user)
    
    if order.status != 'PENDING':
        messages.error(request, f'This order cannot be updated. Current status: {order.status}')
        return redirect('accounts:order_list')
    
    if request.method == 'POST':
        txid = request.POST.get('transaction_hash')
        screenshot = request.FILES.get('screenshot')
        
        if not txid:
            messages.error(request, 'Transaction hash is required.')
            return redirect('accounts:submit_payment_proof', order_id=order.id)
        
        # Validate TXID format (basic check)
        if len(txid) < 40:
            messages.error(request, 'Invealid transaction hash format.')
            return redirect('accounts:submit_payment_proof', order_id=order.id)
        
        try:
            OrderService.submit_payment_proof(order.id, request.user, txid, screenshot)
            messages.success(request, 'Payment proof submitted! Your order is now pending verification.')
            return redirect('accounts:order_status', order_id=order.id)
        except Exception as e:
            messages.error(request, f'Error: {str(e)}')
            return redirect('accounts:submit_payment_proof', order_id=order.id)
    
    context = {
        'order': order,
        'crypto_amount': order.crypto_amount_expected,
        'wallet_address': order.company_wallet_address,
    }
    return render(request, 'accounts/payment_proof.html', context)


@login_required
def payment_instructions(request, order_id):
    """
    Show payment instructions for an order
    """
    order = get_object_or_404(InvestmentOrder, id=order_id, user=request.user)
    
    if order.status != 'PENDING':
        messages.warning(request, 'This order cannot be paid for.')
        return redirect('accounts:order_list')
    
    context = {
        'order': order,
        'crypto_amount': order.crypto_amount_expected,
        'wallet_address': order.company_wallet_address,
    }
    return render(request, 'accounts/payment_instructions.html', context)
