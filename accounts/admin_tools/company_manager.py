"""
Company Manager - Admin interface for company pages
"""
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.core.paginator import Paginator
from accounts.models.company import CompanyInfo, ContactMessage, CareerPosition, CompanyReview
from accounts.admin_tools.decorators import superuser_required


@superuser_required
def company_settings(request):
    """Manage company information"""
    info = CompanyInfo.get_info()
    
    if request.method == 'POST':
        info.company_name = request.POST.get('company_name', info.company_name)
        info.tagline = request.POST.get('tagline', info.tagline)
        info.description = request.POST.get('description', info.description)
        info.email = request.POST.get('email', info.email)
        info.phone = request.POST.get('phone', info.phone)
        info.address = request.POST.get('address', info.address)
        info.culture_content = request.POST.get('culture_content', info.culture_content)
        info.vision = request.POST.get('vision', info.vision)
        info.mission = request.POST.get('mission', info.mission)
        
        # Social media
        info.facebook_url = request.POST.get('facebook_url', info.facebook_url)
        info.twitter_url = request.POST.get('twitter_url', info.twitter_url)
        info.linkedin_url = request.POST.get('linkedin_url', info.linkedin_url)
        info.instagram_url = request.POST.get('instagram_url', info.instagram_url)
        info.youtube_url = request.POST.get('youtube_url', info.youtube_url)
        
        # Values (comma separated)
        values_raw = request.POST.get('values', '')
        info.values = [v.strip() for v in values_raw.split(',') if v.strip()]
        
        info.updated_by = request.user
        info.save()
        
        messages.success(request, "Company information updated successfully!")
        return redirect('admin_tools:company_settings')
    
    context = {
        'info': info,
        'values_string': ', '.join(info.values) if info.values else '',
    }
    return render(request, 'admin/company_settings.html', context)


@superuser_required
def contact_messages(request):
    """View contact messages"""
    status_filter = request.GET.get('status', 'NEW')
    
    if status_filter == 'NEW':
        messages_list = ContactMessage.objects.filter(status='NEW').order_by('-created_at')
    elif status_filter == 'READ':
        messages_list = ContactMessage.objects.filter(status='READ').order_by('-created_at')
    elif status_filter == 'REPLIED':
        messages_list = ContactMessage.objects.filter(status='REPLIED').order_by('-created_at')
    else:
        messages_list = ContactMessage.objects.all().order_by('-created_at')
    
    paginator = Paginator(messages_list, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    new_count = ContactMessage.objects.filter(status='NEW').count()
    
    context = {
        'page_obj': page_obj,
        'status_filter': status_filter,
        'new_count': new_count,
    }
    return render(request, 'admin/contact_messages.html', context)


@superuser_required
def contact_message_detail(request, message_id):
    """View and reply to contact message"""
    message = get_object_or_404(ContactMessage, id=message_id)
    
    if request.method == 'POST':
        response = request.POST.get('response', '')
        if response:
            message.mark_replied(request.user, response)
            
            # Send email response
            try:
                send_mail(
                    subject=f"Re: {message.subject}",
                    message=f"Dear {message.name},\n\n{response}\n\nBest regards,\nOffshore Investment Team",
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[message.email],
                    fail_silently=True,
                )
                messages.success(request, f"Reply sent to {message.email}")
            except:
                messages.warning(request, "Reply saved but email could not be sent.")
            
            return redirect('admin_tools:contact_messages')
        else:
            messages.error(request, "Please enter a response.")
    
    context = {
        'message': message,
    }
    return render(request, 'admin/contact_message_detail.html', context)


@superuser_required
def career_positions(request):
    """Manage career positions"""
    positions = CareerPosition.objects.all().order_by('-created_at')
    
    context = {
        'positions': positions,
    }
    return render(request, 'admin/career_positions.html', context)


@superuser_required
def career_position_add(request):
    """Add a new career position"""
    if request.method == 'POST':
        position = CareerPosition.objects.create(
            title=request.POST.get('title'),
            department=request.POST.get('department'),
            location=request.POST.get('location'),
            description=request.POST.get('description'),
            requirements=request.POST.get('requirements'),
            responsibilities=request.POST.get('responsibilities', ''),
            salary_range=request.POST.get('salary_range', ''),
            status=request.POST.get('status', 'OPEN'),
        )
        messages.success(request, f"Position '{position.title}' created!")
        return redirect('admin_tools:career_positions')
    
    return render(request, 'admin/career_position_form.html')


@superuser_required
def career_position_edit(request, position_id):
    """Edit a career position"""
    position = get_object_or_404(CareerPosition, id=position_id)
    
    if request.method == 'POST':
        position.title = request.POST.get('title', position.title)
        position.department = request.POST.get('department', position.department)
        position.location = request.POST.get('location', position.location)
        position.description = request.POST.get('description', position.description)
        position.requirements = request.POST.get('requirements', position.requirements)
        position.responsibilities = request.POST.get('responsibilities', position.responsibilities)
        position.salary_range = request.POST.get('salary_range', position.salary_range)
        position.status = request.POST.get('status', position.status)
        position.save()
        
        messages.success(request, f"Position '{position.title}' updated!")
        return redirect('admin_tools:career_positions')
    
    context = {
        'position': position,
    }
    return render(request, 'admin/career_position_form.html', context)


@superuser_required
def career_position_delete(request, position_id):
    """Delete a career position"""
    position = get_object_or_404(CareerPosition, id=position_id)
    
    if request.method == 'POST':
        title = position.title
        position.delete()
        messages.success(request, f"Position '{title}' deleted!")
    
    return redirect('admin_tools:career_positions')


@superuser_required
def company_reviews_admin(request):
    """Manage company reviews"""
    status_filter = request.GET.get('status', 'PENDING')
    
    if status_filter == 'PENDING':
        reviews = CompanyReview.objects.filter(is_approved=False).order_by('-created_at')
    else:
        reviews = CompanyReview.objects.filter(is_approved=True).order_by('-created_at')
    
    paginator = Paginator(reviews, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    pending_count = CompanyReview.objects.filter(is_approved=False).count()
    
    context = {
        'page_obj': page_obj,
        'status_filter': status_filter,
        'pending_count': pending_count,
    }
    return render(request, 'admin/company_reviews.html', context)


@superuser_required
def company_review_approve(request, review_id):
    """Approve a company review"""
    review = get_object_or_404(CompanyReview, id=review_id)
    review.approve(request.user)
    messages.success(request, f"Review by {review.user.username} approved!")
    return redirect('admin_tools:company_reviews')


@superuser_required
def company_review_delete(request, review_id):
    """Delete a company review"""
    review = get_object_or_404(CompanyReview, id=review_id)
    review.delete()
    messages.success(request, "Review deleted!")
    return redirect('admin_tools:company_reviews')


@superuser_required
def company_review_feature(request, review_id):
    """Feature/unfeature a review"""
    review = get_object_or_404(CompanyReview, id=review_id)
    review.featured = not review.featured
    review.save()
    status = "featured" if review.featured else "unfeatured"
    messages.success(request, f"Review {status}!")
    return redirect('admin_tools:company_reviews')
