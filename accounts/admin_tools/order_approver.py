"""
Order Approver - Admin interface for verifying investment orders
"""
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.utils import timezone
from django.core.paginator import Paginator
from accounts.models.orders import InvestmentOrder, OrderHistory
from accounts.models.audit_logs import AuditLog
from accounts.services.order_service import OrderService
from accounts.services.portfolio_service import PortfolioService
from accounts.admin_tools.decorators import superuser_required


@superuser_required
def order_list(request):
    """
    List all orders awaiting verification (Simple List View)
    """
    # Only show AWAITING_VERIFICATION orders by default
    status_filter = request.GET.get('status', 'AWAITING_VERIFICATION')
    
    if status_filter == 'AWAITING_VERIFICATION':
        orders = InvestmentOrder.objects.filter(status='AWAITING_VERIFICATION').order_by('created_at')
    elif status_filter == 'VERIFIED':
        orders = InvestmentOrder.objects.filter(status='VERIFIED').order_by('-verified_at')
    elif status_filter == 'COMPLETED':
        orders = InvestmentOrder.objects.filter(status='COMPLETED').order_by('-completed_at')
    elif status_filter == 'REJECTED':
        orders = InvestmentOrder.objects.filter(status='REJECTED').order_by('-rejected_at')
    else:
        orders = InvestmentOrder.objects.all().order_by('-created_at')
    
    # Pagination
    paginator = Paginator(orders, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Get counts
    awaiting_count = InvestmentOrder.objects.filter(status='AWAITING_VERIFICATION').count()
    verified_count = InvestmentOrder.objects.filter(status='VERIFIED').count()
    completed_count = InvestmentOrder.objects.filter(status='COMPLETED').count()
    
    context = {
        'page_obj': page_obj,
        'status_filter': status_filter,
        'awaiting_count': awaiting_count,
        'verified_count': verified_count,
        'completed_count': completed_count,
    }
    return render(request, 'admin/order_list.html', context)


@superuser_required
def order_verify(request, order_id):
    """
    Mark order as verified (after manual TXID check)
    Then automatically complete the order (Option B)
    """
    if request.method != 'POST':
        return redirect('admin_tools:order_list')
    
    order = get_object_or_404(InvestmentOrder, id=order_id)
    
    if order.status != 'AWAITING_VERIFICATION':
        messages.error(request, f"Cannot verify order with status: {order.status}")
        return redirect('admin_tools:order_list')
    
    try:
        # Get crypto amount received (from form or use expected amount)
        crypto_received = request.POST.get('crypto_received', order.crypto_amount_expected)
        usd_received = request.POST.get('usd_received', order.amount_usd)
        
        # Mark as verified
        OrderService.verify_payment(order.id, request.user, crypto_received, usd_received)
        
        # Log verification
        AuditLog.log(
            admin_user=request.user,
            action='ORDER_VERIFIED',
            affected_user=order.user,
            details={'order_id': order.id, 'amount': float(usd_received)},
            ip_address=request.META.get('REMOTE_ADDR')
        )
        
        messages.success(request, f"Order #{order.id} verified!")
        
        # Option B: Automatically complete the order (updates portfolio)
        OrderService.complete_order(order.id, request.user)
        
        # Refresh portfolio value
        PortfolioService.refresh_portfolio_value(order.user)
        
        # Log completion
        AuditLog.log(
            admin_user=request.user,
            action='ORDER_COMPLETED',
            affected_user=order.user,
            details={'order_id': order.id, 'asset': order.asset_type},
            ip_address=request.META.get('REMOTE_ADDR')
        )
        
        messages.success(request, f"Order #{order.id} completed! Portfolio updated.")
        
    except Exception as e:
        messages.error(request, f"Error processing order: {str(e)}")
    
    return redirect('admin_tools:order_list')


@superuser_required
def order_reject(request, order_id):
    """
    Reject an order
    """
    if request.method != 'POST':
        return redirect('admin_tools:order_list')
    
    order = get_object_or_404(InvestmentOrder, id=order_id)
    reason = request.POST.get('rejection_reason', 'No reason provided')
    
    if order.status not in ['AWAITING_VERIFICATION', 'PENDING']:
        messages.error(request, f"Cannot reject order with status: {order.status}")
        return redirect('admin_tools:order_list')
    
    OrderService.reject_order(order.id, request.user, reason)
    
    AuditLog.log(
        admin_user=request.user,
        action='ORDER_REJECTED',
        affected_user=order.user,
        details={'order_id': order.id, 'reason': reason},
        ip_address=request.META.get('REMOTE_ADDR')
    )
    
    messages.warning(request, f"Order #{order.id} rejected.")
    return redirect('admin_tools:order_list')
