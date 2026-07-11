"""
Company Views - About, Contact, Privacy, Terms, Culture, Careers, Reviews
"""
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.mail import send_mail
from django.conf import settings
from accounts.models.company import (
    CompanyInfo, ContactMessage, CareerPosition, CompanyReview
)
from accounts.services.email_service import EmailService


def about_page(request):
    """About Us page"""
    info = CompanyInfo.get_info()
    context = {
        'info': info,
    }
    return render(request, 'accounts/about.html', context)


def contact_page(request):
    """Contact Us page with form"""
    info = CompanyInfo.get_info()
    
    if request.method == 'POST':
        name = request.POST.get('name')
        email = request.POST.get('email')
        subject = request.POST.get('subject')
        message = request.POST.get('message')
        
        if not all([name, email, subject, message]):
            messages.error(request, "All fields are required.")
            return redirect('accounts:contact')
        
        # Save contact message
        contact = ContactMessage.objects.create(
            name=name,
            email=email,
            subject=subject,
            message=message,
            user=request.user if request.user.is_authenticated else None
        )
        
        # Send email notification to admin
        try:
            send_mail(
                subject=f"New Contact Message: {subject}",
                message=f"From: {name} ({email})\n\n{message}",
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[settings.CONTACT_EMAIL or settings.DEFAULT_FROM_EMAIL],
                fail_silently=True,
            )
        except:
            pass
        
        messages.success(
            request,
            "Thank you for your message! We'll get back to you within 24 hours."
        )
        return redirect('accounts:contact')
    
    context = {
        'info': info,
    }
    return render(request, 'accounts/contact.html', context)


def privacy_page(request):
    """Privacy Policy page"""
    return render(request, 'accounts/privacy.html')


def terms_page(request):
    """Terms of Service page"""
    return render(request, 'accounts/terms.html')


def culture_page(request):
    """Our Culture page"""
    info = CompanyInfo.get_info()
    context = {
        'info': info,
    }
    return render(request, 'accounts/culture.html', context)


def careers_page(request):
    """Careers / Employment Opportunities page"""
    positions = CareerPosition.objects.filter(status='OPEN')
    context = {
        'positions': positions,
    }
    return render(request, 'accounts/careers.html', context)


def reviews_page(request):
    """User Reviews page"""
    reviews = CompanyReview.objects.filter(is_approved=True).order_by('-created_at')
    
    # Calculate average rating
    if reviews.exists():
        avg_rating = sum(r.rating for r in reviews) / reviews.count()
    else:
        avg_rating = 0
    
    # Rating distribution
    distribution = {i: 0 for i in range(1, 6)}
    for review in reviews:
        distribution[review.rating] += 1
    
    context = {
        'reviews': reviews,
        'avg_rating': avg_rating,
        'distribution': distribution,
        'total_reviews': reviews.count(),
    }
    return render(request, 'accounts/reviews.html', context)

def faq_page(request):
    """
    Frequently Asked Questions page
    """
    faqs = [
        {
            'question': 'What is the minimum investment amount?',
            'answer': 'The minimum investment amount is $50. This applies to all investment products on our platform.'
        },
        {
            'question': 'How long does KYC verification take?',
            'answer': 'KYC verification typically takes 48 business hours. You will receive an email notification once your verification is complete.'
        },
        {
            'question': 'Can I withdraw my funds anytime?',
            'answer': 'Yes, you can withdraw your funds anytime. However, if you have an active investment plan, early withdrawal fees may apply.'
        },
        {
            'question': 'What payment methods are accepted?',
            'answer': 'We accept Bitcoin (BTC), Ethereum (ETH), and USDT for investments. Withdrawals can be made to crypto wallets or loaded to your ATM card.'
        },
        {
            'question': 'Is there a fee for ATM card?',
            'answer': 'The ATM card has a monthly fee of $4.99. The annual fee is $59.88. Card loading is limited to 40% of your portfolio value.'
        },
        {
            'question': 'How do I swap between assets?',
            'answer': 'You can swap between assets (e.g., Gold to Bitcoin) using the Swap feature in your dashboard. Swap fees range from 0.1% to 0.6% based on the amount.'
        },
        {
            'question': 'What happens if my KYC expires?',
            'answer': 'KYC verification expires after 2 years. You will receive a warning email 30 days before expiry. After expiry, you will need to re-verify to continue investing and withdrawing.'
        },
        {
            'question': 'Is my money safe?',
            'answer': 'Yes, we implement bank-grade security measures including 256-bit SSL encryption, encrypted database storage, and regular security audits. All funds are held in secure wallets.'
        },
    ]
    
    context = {
        'faqs': faqs,
    }
    return render(request, 'accounts/faq.html', context)


@login_required
def submit_review(request):
    """Submit a company review"""
    if request.method != 'POST':
        return redirect('accounts:reviews')
    
    # Check if user already submitted a review
    if CompanyReview.objects.filter(user=request.user, is_approved=True).exists():
        messages.warning(request, "You have already submitted a review.")
        return redirect('accounts:reviews')
    
    rating = request.POST.get('rating')
    title = request.POST.get('title')
    review_text = request.POST.get('review')
    is_anonymous = request.POST.get('is_anonymous', 'off') == 'on'
    
    if not all([rating, title, review_text]):
        messages.error(request, "All fields are required.")
        return redirect('accounts:reviews')
    
    CompanyReview.objects.create(
        user=request.user,
        rating=int(rating),
        title=title,
        review=review_text,
        is_anonymous=is_anonymous,
        is_approved=False  # Requires admin approval
    )
    
    messages.success(
        request,
        "Thank you for your review! It will be published after admin approval."
    )
    return redirect('accounts:reviews')

