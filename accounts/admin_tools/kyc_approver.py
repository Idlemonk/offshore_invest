"""
Admin tools for KYC approval
"""
from django.contrib.admin.views.decorators import staff_member_required
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.utils import timezone
from datetime import timedelta
from accounts.models.kyc import KYC, KYCDocument, KYCFailedAttempt
from accounts.services.kyc_service import calculate_business_hours_pending
from accounts.models.audit_logs import AuditLog
from django.core.paginator import Paginator
from accounts.admin_tools.decorators import superuser_required

@staff_member_required
def kyc_dashboard(request):
        """
        Dashboard for admin to review pending KYC verifications
        only superusers can access this
        """

        if not request.user.is_superuser:
                messages.error(request, "Access denied. Superuser privileges required. ")
                return redirect('admin:index')
        
        # Get all pending KYC applications
        pending_kyc = KYC.objects.filter(status='PENDING').select_related('user')

        # Prepare dashboard data
        pending_list = []
        for kyc in pending_kyc:
                #Get documents
                documents = kyc.documents.all()

                #Calculate business hours pending
                hours_pending = calculate_business_hours_pending(kyc.submitted_at)
                is_overdue = hours_pending > 48 if kyc.submitted_at else False

                #Get failed attempts
                failed_attempts = kyc.user.kyc_failed_attempts.all()[:3] #Last 3 attempts

                pending_list.append({
                        'kyc': kyc,
                        'user': kyc.user,
                        'documents': documents,
                        'hours_pending': hours_pending,
                        'is_overdue' : is_overdue,
                        'failed_attempts' : failed_attempts,
                })

        context = {
                'pending_list' : pending_list,
                'total_pending' : len(pending_list),
                'overdue_count' : sum(1 for p in pending_list if p ['is_overdue']),
        }
        return render (request, 'admin/kyc_dashboard.html', context)

@staff_member_required
def kyc_review(request, kyc_id):
        """
        Review a sepcific kyc application
        """
        if not request.user.is_superuser:
                messages.error(request, "Access denied. Superuser privileges required. ")
                return redirect('admin : index')
        
        kyc = get_object_or_404(KYC, id = kyc_id)
        documents = kyc.documents.all()

        if request.method == 'POST':
                action = request.POST.get('action')

        if action == 'approve':
                #Mark all documents as approved
                for doc in documents:
                        doc.approve()

                #Mark KYC as verified
                kyc.mark_verified(request.user)

                # TODO: Send approval email to user
                messages.success(request, f"KYC for {kyc.user.username} approved successfully!")
                return redirect('accounts : kyc_dashboard')
        elif action == 'reject':
                # Get rejection reason form
                rejection_reason = request.POST.get('rejection_reason')
                rejection_details = request.POST.get('rejection_details', '')
                document_id = request.POST.get('document_id')

                if document_id:
                        doc = get_object_or_404(KYCDocument, id = document_id)
                        doc.reject(rejection_reason, rejection_details)

                        # Create failed attempt record
                        from accounts.models.kyc import KYCFailedAttempt
                        KYCFailedAttempt.objects.create(
                                user = kyc.user,
                                document_type = doc.document_type,
                                failure_reason = rejection_reason,
                                failure_details = rejection_details
                        )
                        messages.success(request, f"Document rejected for {kyc.user.username}")

                        #If all documents are rejected, mark KYC as rejected 
                        pending_docs = kyc.documents.filter(status = 'PENDING')
                        if pending_docs.count() == 0:
                                kyc.mark_rejected(request.user)
                                messages.info(request, f" All documents rejected. KYC marked as rejected.")

                        return redirect('accounts:kyc_dashboard')
                
                context = {
                        'kyc' : kyc,
                        'user' : kyc.user,
                        'documents' : documents,
                }
                return render(request, 'admin/kyc_review.html', context)
        
@staff_member_required
def check_overdue_kyc(request):
        """
        Check for overdue KYC applications and send alerts
        This can be called by a scheduled task
        """        
        pending_kyc = KYC.objects.filter(status='PENDING')
        overdue_list = []

        for kyc in pending_kyc:
                if kyc.submitted_at:
                        hours_pending = calculate_business_hours_pending(kyc.submitted_at)
                        if hours_pending > 48:
                                overdue_list.append(kyc)
                                #TODO: Send alert to admin email

        return overdue_list

"""
KYC Approver - Admin interface for reviewing KYC submissions
"""
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.utils import timezone
from django.core.paginator import Paginator
from accounts.models.kyc import KYC, KYCDocument, KYCFailedAttempt
from accounts.models.audit_logs import AuditLog
from accounts.admin_tools.decorators import superuser_required


@superuser_required
def kyc_list(request):
    """
    List all pending KYC submissions (Simple List View)
    """
    # Get filter parameter
    status_filter = request.GET.get('status', 'PENDING')
    
    # Filter KYC records
    if status_filter == 'PENDING':
        kyc_list = KYC.objects.filter(status='PENDING').order_by('submitted_at')
    elif status_filter == 'VERIFIED':
        kyc_list = KYC.objects.filter(status='VERIFIED').order_by('-verified_at')
    elif status_filter == 'REJECTED':
        kyc_list = KYC.objects.filter(status='REJECTED').order_by('-updated_at')
    else:
        kyc_list = KYC.objects.all().order_by('-created_at')
    
    # Pagination (10 per page)
    paginator = Paginator(kyc_list, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Get counts for tabs
    pending_count = KYC.objects.filter(status='PENDING').count()
    verified_count = KYC.objects.filter(status='VERIFIED').count()
    rejected_count = KYC.objects.filter(status='REJECTED').count()
    
    context = {
        'page_obj': page_obj,
        'status_filter': status_filter,
        'pending_count': pending_count,
        'verified_count': verified_count,
        'rejected_count': rejected_count,
    }
    return render(request, 'admin/kyc_list.html', context)


@superuser_required
def kyc_review(request, kyc_id):
    """
    Review a specific KYC submission (Modal view)
    """
    kyc = get_object_or_404(KYC, id=kyc_id)
    documents = kyc.documents.all()
    
    # Get document URLs
    license_doc = documents.filter(document_type='DRIVERS_LICENSE').first()
    selfie_doc = documents.filter(document_type='SELFIE').first()
    
    # Get failed attempts
    failed_attempts = KYCFailedAttempt.objects.filter(user=kyc.user).order_by('-attempted_at')[:5]
    
    context = {
        'kyc': kyc,
        'user': kyc.user,
        'license_doc': license_doc,
        'selfie_doc': selfie_doc,
        'failed_attempts': failed_attempts,
    }
    return render(request, 'admin/kyc_review_modal.html', context)


@superuser_required
def kyc_approve(request, kyc_id):
    """
    Approve KYC submission
    """
    if request.method != 'POST':
        return redirect('admin_tools:kyc_list')
    
    kyc = get_object_or_404(KYC, id=kyc_id)
    
    # Mark all documents as approved
    for doc in kyc.documents.all():
        doc.approve()
    
    # Mark KYC as verified
    kyc.mark_verified(request.user)
    
    # Log the action
    AuditLog.log(
        admin_user=request.user,
        action='KYC_APPROVED',
        affected_user=kyc.user,
        details={'kyc_id': kyc.id, 'user_email': kyc.user.email},
        ip_address=request.META.get('REMOTE_ADDR')
    )
    
    messages.success(request, f"KYC for {kyc.user.username} approved successfully!")
    
    # TODO: Send email notification to user
    # from accounts.services.email_service import send_kyc_approved_email
    # send_kyc_approved_email(kyc.user)
    
    return redirect('admin_tools:kyc_list')


@superuser_required
def kyc_reject(request, kyc_id):
    """
    Reject KYC submission with reason
    """
    if request.method != 'POST':
        return redirect('admin_tools:kyc_list')
    
    kyc = get_object_or_404(KYC, id=kyc_id)
    rejection_reason = request.POST.get('rejection_reason', '')
    rejection_details = request.POST.get('rejection_details', '')
    document_id = request.POST.get('document_id')
    
    if document_id:
        doc = get_object_or_404(KYCDocument, id=document_id)
        doc.reject(rejection_reason, rejection_details)
        
        # Create failed attempt record
        KYCFailedAttempt.objects.create(
            user=kyc.user,
            document_type=doc.document_type,
            failure_reason=rejection_reason,
            failure_details=rejection_details
        )
        
        messages.warning(request, f"Document rejected for {kyc.user.username}")
    
    # Check if all documents are rejected
    pending_docs = kyc.documents.filter(status='PENDING')
    if pending_docs.count() == 0:
        kyc.mark_rejected(request.user)
        
        # Log the action
        AuditLog.log(
            admin_user=request.user,
            action='KYC_REJECTED',
            affected_user=kyc.user,
            details={'kyc_id': kyc.id, 'reason': rejection_reason},
            ip_address=request.META.get('REMOTE_ADDR')
        )
        
        # TODO: Send email notification to user
        # from accounts.services.email_service import send_kyc_rejected_email
        # send_kyc_rejected_email(kyc.user, rejection_reason)
        
        messages.info(request, f"KYC for {kyc.user.username} marked as rejected.")
    
    return redirect('admin_tools:kyc_list')



