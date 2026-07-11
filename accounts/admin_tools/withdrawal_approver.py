"""
Withdrawal Approver - Admin interface for approving withdrawals
"""
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.core.paginator import Paginator
from accounts.models.withdrawal import WithdrawalRequest
from accounts.services.withdrawal_service import WithdrawalService
from accounts.admin_tools.decorators import superuser_required


@superuser_required
def withdrawal_list(request):
    """
    List all pending withdrawals
    """
    status_filter = request.GET.get('status', 'PENDING')
    
    if status_filter == 'PENDING':
        withdrawals = WithdrawalRequest.objects.filter(status='PENDING').order_by('created_at')
    elif status_filter == 'PROCESSING':
        withdrawals = WithdrawalRequest.objects.filter(status='PROCESSING').order_by('-processed_at')
    elif status_filter == 'COMPLETED':
        withdrawals = WithdrawalRequest.objects.filter(status='COMPLETED').order_by('-processed_at')
    elif status_filter == 'REJECTED':
        withdrawals = WithdrawalRequest.objects.filter(status='REJECTED').order_by('-rejected_at')
    else:
        withdrawals = WithdrawalRequest.objects.all().order_by('-created_at')
    
    paginator = Paginator(withdrawals, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Get counts
    pending_count = WithdrawalRequest.objects.filter(status='PENDING').count()
    processing_count = WithdrawalRequest.objects.filter(status='PROCESSING').count()
    completed_count = WithdrawalRequest.objects.filter(status='COMPLETED').count()
    
    context = {
        'page_obj': page_obj,
        'status_filter': status_filter,
        'pending_count': pending_count,
        'processing_count': processing_count,
        'completed_count': completed_count,
    }
    return render(request, 'admin/withdrawal_list.html', context)


@superuser_required
def withdrawal_detail(request, withdrawal_id):
    """
    View withdrawal details for admin
    """
    withdrawal = get_object_or_404(WithdrawalRequest, id=withdrawal_id)
    
    if request.method == 'POST':
        action = request.POST.get('action')
        txid = request.POST.get('transaction_hash', '')
        reason = request.POST.get('rejection_reason', '')
        
        if action == 'approve':
            try:
                WithdrawalService.approve_withdrawal(withdrawal.id, request.user, txid)
                messages.success(request, f"Withdrawal #{withdrawal.id} approved and processed.")
            except Exception as e:
                messages.error(request, f"Error: {str(e)}")
        
        elif action == 'reject':
            try:
                WithdrawalService.reject_withdrawal(withdrawal.id, request.user, reason)
                messages.warning(request, f"Withdrawal #{withdrawal.id} rejected.")
            except Exception as e:
                messages.error(request, f"Error: {str(e)}")
        
        return redirect('admin_tools:withdrawal_list')
    
    context = {
        'withdrawal': withdrawal,
    }
    return render(request, 'admin/withdrawal_detail.html', context)
