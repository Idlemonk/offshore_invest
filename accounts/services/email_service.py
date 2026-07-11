"""
Email Service - Complete email sending with templates
Handles all user notifications and communications
"""
from django.core.mail import send_mail, EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from django.conf import settings
from django.contrib.sites.models import Site
import logging

logger = logging.getLogger(__name__)


class EmailService:
    """
    Centralized email service for all user notifications
    """
    
    @staticmethod
    def _send_email(subject, template_name, context, recipient_list, attachment=None):
        """
        Internal method to send email with HTML and plain text versions
        """
        if not recipient_list:
            return False
        
        # Ensure site_url is in context
        context.setdefault('site_url', settings.SITE_URL)
        context.setdefault('site_name', 'Offshore Investment')
        
        # Render HTML email
        html_message = render_to_string(f'accounts/emails/{template_name}.html', context)
        plain_message = strip_tags(html_message)
        
        # Create email
        email = EmailMultiAlternatives(
            subject=subject,
            body=plain_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=recipient_list,
        )
        email.attach_alternative(html_message, "text/html")
        
        # Add attachment if provided
        if attachment:
            email.attach(attachment['name'], attachment['content'], attachment['mime_type'])
        
        try:
            email.send(fail_silently=False)
            logger.info(f"Email sent to {recipient_list}: {subject}")
            return True
        except Exception as e:
            logger.error(f"Failed to send email to {recipient_list}: {str(e)}")
            return False
    
    # ============================================
    # USER COMMUNICATION EMAILS
    # ============================================
    
    @classmethod
    def send_welcome_email(cls, user):
        """Send welcome email to new user"""
        subject = f"Welcome to Offshore Investment, {user.username}!"
        context = {
            'user': user,
            'username': user.username,
            'first_name': user.first_name or user.username,
        }
        return cls._send_email(subject, 'welcome', context, [user.email])
    
    @classmethod
    def send_kyc_approved_email(cls, user):
        """Send email when KYC is approved"""
        subject = "Your KYC Verification has been Approved!"
        context = {
            'user': user,
            'username': user.username,
            'first_name': user.first_name or user.username,
        }
        return cls._send_email(subject, 'kyc_approved', context, [user.email])
    
    @classmethod
    def send_kyc_rejected_email(cls, user, reason, details):
        """Send email when KYC is rejected with reason"""
        subject = "Your KYC Verification needs attention"
        context = {
            'user': user,
            'username': user.username,
            'first_name': user.first_name or user.username,
            'reason': reason,
            'details': details,
        }
        return cls._send_email(subject, 'kyc_rejected', context, [user.email])
    
    @classmethod
    def send_kyc_expiry_warning_email(cls, user, days_remaining):
        """Send email when KYC is about to expire"""
        subject = f"Your KYC expires in {days_remaining} days"
        context = {
            'user': user,
            'username': user.username,
            'first_name': user.first_name or user.username,
            'days_remaining': days_remaining,
        }
        return cls._send_email(subject, 'kyc_expiry_warning', context, [user.email])
    
    @classmethod
    def send_kyc_expired_email(cls, user):
        """Send email when KYC has expired"""
        subject = "Your KYC has expired - Action Required"
        context = {
            'user': user,
            'username': user.username,
            'first_name': user.first_name or user.username,
        }
        return cls._send_email(subject, 'kyc_expired', context, [user.email])
    
    # ============================================
    # ORDER & INVESTMENT EMAILS
    # ============================================
    
    @classmethod
    def send_order_payment_verified_email(cls, user, order):
        """Send email when payment is verified"""
        subject = f"Payment Verified for Order #{order.id}"
        context = {
            'user': user,
            'username': user.username,
            'first_name': user.first_name or user.username,
            'order': order,
            'order_id': order.id,
            'asset_type': order.asset_type,
            'amount': order.amount_usd,
        }
        return cls._send_email(subject, 'order_payment_verified', context, [user.email])
    
    @classmethod
    def send_order_completed_email(cls, user, order, holding):
        """Send email when order is completed"""
        subject = f"Order #{order.id} Completed - Portfolio Updated"
        context = {
            'user': user,
            'username': user.username,
            'first_name': user.first_name or user.username,
            'order': order,
            'order_id': order.id,
            'asset_type': order.asset_type,
            'amount': order.amount_usd,
            'quantity': holding.quantity if holding else 'N/A',
        }
        return cls._send_email(subject, 'order_completed', context, [user.email])
    
    # ============================================
    # WITHDRAWAL EMAILS
    # ============================================
    
    @classmethod
    def send_withdrawal_request_email(cls, user, withdrawal):
        """Send email when withdrawal is requested"""
        subject = f"Withdrawal Request #{withdrawal.id} Submitted"
        context = {
            'user': user,
            'username': user.username,
            'first_name': user.first_name or user.username,
            'withdrawal': withdrawal,
            'amount': withdrawal.amount_usd,
            'withdrawal_type': withdrawal.get_withdrawal_type_display(),
        }
        return cls._send_email(subject, 'withdrawal_request', context, [user.email])
    
    @classmethod
    def send_withdrawal_completed_email(cls, user, withdrawal):
        """Send email when withdrawal is completed"""
        subject = f"Withdrawal #{withdrawal.id} Completed"
        context = {
            'user': user,
            'username': user.username,
            'first_name': user.first_name or user.username,
            'withdrawal': withdrawal,
            'amount': withdrawal.amount_usd,
            'withdrawal_type': withdrawal.get_withdrawal_type_display(),
            'destination': withdrawal.destination_address or 'Your ATM Card',
        }
        return cls._send_email(subject, 'withdrawal_completed', context, [user.email])
    
    @classmethod
    def send_withdrawal_rejected_email(cls, user, withdrawal, reason):
        """Send email when withdrawal is rejected"""
        subject = f"Withdrawal #{withdrawal.id} Rejected"
        context = {
            'user': user,
            'username': user.username,
            'first_name': user.first_name or user.username,
            'withdrawal': withdrawal,
            'amount': withdrawal.amount_usd,
            'reason': reason,
        }
        return cls._send_email(subject, 'withdrawal_rejected', context, [user.email])
    
    # ============================================
    # MONTHLY STATEMENT EMAIL
    # ============================================
    
    @classmethod
    def send_monthly_statement_email(cls, user, statement_pdf, month_year):
        """Send monthly statement email with PDF attachment"""
        subject = f"Your Monthly Statement - {month_year}"
        context = {
            'user': user,
            'username': user.username,
            'first_name': user.first_name or user.username,
            'month_year': month_year,
        }
        
        attachment = {
            'name': f'Statement_{month_year}_{user.username}.pdf',
            'content': statement_pdf,
            'mime_type': 'application/pdf',
        }
        return cls._send_email(subject, 'monthly_statement', context, [user.email], attachment)
    
    # ============================================
    # ATM CARD EMAILS
    # ============================================
    
    @classmethod
    def send_card_request_email(cls, user, card_request):
        """Send email when ATM card is requested"""
        subject = "Your ATM Card Request has been Received"
        context = {
            'user': user,
            'username': user.username,
            'first_name': user.first_name or user.username,
            'card_request': card_request,
        }
        return cls._send_email(subject, 'card_request', context, [user.email])
    
    @classmethod
    def send_card_shipped_email(cls, user, card_request, tracking_number):
        """Send email when ATM card is shipped"""
        subject = "Your ATM Card has been Shipped!"
        context = {
            'user': user,
            'username': user.username,
            'first_name': user.first_name or user.username,
            'tracking_number': tracking_number,
            'estimated_delivery': card_request.estimated_delivery,
        }
        return cls._send_email(subject, 'card_shipped', context, [user.email])
    
    # ============================================
    # INACTIVE ACCOUNT EMAIL
    # ============================================
    
    @classmethod
    def send_inactive_account_email(cls, user, days_inactive):
        """Send email when account is inactive"""
        subject = "Your Account is Inactive - Login to Reactivate"
        context = {
            'user': user,
            'username': user.username,
            'first_name': user.first_name or user.username,
            'days_inactive': days_inactive,
        }
        return cls._send_email(subject, 'inactive_account', context, [user.email])
    
    # ============================================
    # DEPOSIT REMINDER EMAIL (KYC)
    # ============================================
    
    @classmethod
    def send_kyc_reminder_email(cls, user):
        """Send reminder to complete KYC after deposit"""
        subject = "Complete KYC to have unlimited access"
        context = {
            'user': user,
            'username': user.username,
            'first_name': user.first_name or user.username,
        }
        return cls._send_email(subject, 'kyc_reminder', context, [user.email])