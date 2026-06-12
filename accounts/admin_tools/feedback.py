"""
Feedback Management - Admin interface for user feedback and issue reports
"""
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.core.paginator import Paginator
from django.contrib.admin.views.decorators import staff_member_required
from accounts.models.feedback import UserFeedback
from accounts.models.audit_logs import AuditLog
from accounts.admin_tools.decorators import superuser_required


@superuser_required
def feedback_list(request):
    """
    Display all user feedback submissions
    """
    # Get filter parameter
    status_filter = request.GET.get('status', 'NEW')
    
    # Filter feedback based on status
    if status_filter == 'NEW':
        feedback_list = UserFeedback.objects.filter(status='NEW').order_by('-created_at')
    elif status_filter == 'REVIEWED':
        feedback_list = UserFeedback.objects.filter(status='REVIEWED').order_by('-created_at')
    elif status_filter == 'RESOLVED':
        feedback_list = UserFeedback.objects.filter(status='RESOLVED').order_by('-created_at')
    else:
        feedback_list = UserFeedback.objects.all().order_by('-created_at')
    
    # Pagination (15 per page)
    paginator = Paginator(feedback_list, 15)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Get counts for tabs
    new_count = UserFeedback.objects.filter(status='NEW').count()
    reviewed_count = UserFeedback.objects.filter(status='REVIEWED').count()
    resolved_count = UserFeedback.objects.filter(status='RESOLVED').count()
    
    context = {
        'page_obj': page_obj,
        'status_filter': status_filter,
        'new_count': new_count,
        'reviewed_count': reviewed_count,
        'resolved_count': resolved_count,
    }
    return render(request, 'admin/feedback_list.html', context)


@superuser_required
def feedback_detail(request, feedback_id):
    """
    View detailed feedback and mark as reviewed/resolved
    """
    feedback = get_object_or_404(UserFeedback, id=feedback_id)
    
    if request.method == 'POST':
        action = request.POST.get('action')
        admin_response = request.POST.get('admin_response', '')
        
        if action == 'mark_reviewed':
            feedback.status = 'REVIEWED'
            feedback.admin_response = admin_response
            feedback.save()
            
            AuditLog.log(
                admin_user=request.user,
                action='FEEDBACK_REVIEWED',
                affected_user=feedback.user,
                details={'feedback_id': feedback.id, 'response': admin_response[:100]},
                ip_address=request.META.get('REMOTE_ADDR')
            )
            
            messages.success(request, f"Feedback #{feedback.id} marked as reviewed.")
            
        elif action == 'mark_resolved':
            feedback.status = 'RESOLVED'
            feedback.admin_response = admin_response
            feedback.save()
            
            AuditLog.log(
                admin_user=request.user,
                action='FEEDBACK_RESOLVED',
                affected_user=feedback.user,
                details={'feedback_id': feedback.id},
                ip_address=request.META.get('REMOTE_ADDR')
            )
            
            messages.success(request, f"Feedback #{feedback.id} marked as resolved.")
        
        elif action == 'delete':
            feedback_id_copy = feedback.id
            feedback.delete()
            
            AuditLog.log(
                admin_user=request.user,
                action='FEEDBACK_DELETED',
                affected_user=None,
                details={'feedback_id': feedback_id_copy},
                ip_address=request.META.get('REMOTE_ADDR')
            )
            
            messages.success(request, f"Feedback #{feedback_id_copy} deleted.")
            return redirect('admin_tools:feedback_list')
        
        return redirect('admin_tools:feedback_detail', feedback_id=feedback.id)
    
    context = {
        'feedback': feedback,
    }
    return render(request, 'admin/feedback_detail.html', context)


@superuser_required
def feedback_bulk_action(request):
    """
    Bulk actions for multiple feedback items
    """
    if request.method != 'POST':
        return redirect('admin_tools:feedback_list')
    
    feedback_ids = request.POST.getlist('feedback_ids')
    action = request.POST.get('bulk_action')
    
    if not feedback_ids:
        messages.warning(request, "No feedback items selected.")
        return redirect('admin_tools:feedback_list')
    
    if action == 'mark_reviewed':
        count = UserFeedback.objects.filter(id__in=feedback_ids, status='NEW').update(status='REVIEWED')
        messages.success(request, f"{count} feedback items marked as reviewed.")
        
    elif action == 'mark_resolved':
        count = UserFeedback.objects.filter(id__in=feedback_ids).update(status='RESOLVED')
        messages.success(request, f"{count} feedback items marked as resolved.")
        
    elif action == 'delete':
        count = UserFeedback.objects.filter(id__in=feedback_ids).delete()[0]
        messages.success(request, f"{count} feedback items deleted.")
    
    else:
        messages.error(request, "Invalid action selected.")
    
    return redirect('admin_tools:feedback_list')
