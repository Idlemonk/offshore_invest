"""
Audit Logs - Records every admin action for compliance and security
"""
from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone


class AuditLog(models.Model):
    """
    Tracks all significant actions by admin users
    """
    ACTION_TYPES = [
        # KYC Actions
        ('KYC_APPROVED', 'KYC Approved'),
        ('KYC_REJECTED', 'KYC Rejected'),
        ('KYC_RESUBMITTED', 'KYC Resubmitted'),
        
        # Order Actions
        ('ORDER_VERIFIED', 'Order Payment Verified'),
        ('ORDER_COMPLETED', 'Order Completed'),
        ('ORDER_REJECTED', 'Order Rejected'),
        
        # User Management Actions
        ('USER_CREATED', 'User Created'),
        ('USER_UPDATED', 'User Updated'),
        ('USER_FROZEN', 'User Account Frozen'),
        ('USER_UNFROZEN', 'User Account Unfrozen'),
        ('USER_IMPERSONATED', 'Admin Impersonated User'),
        
        # Portfolio Actions
        ('BALANCE_UPDATED', 'Portfolio Balance Updated'),
        ('HOLDING_ADDED', 'Asset Added Manually'),
        ('HOLDING_REMOVED', 'Asset Removed'),
        ('CASH_ADJUSTED', 'Cash Balance Adjusted'),
        
        # Price Actions
        ('PRICE_UPDATED', 'Price Manually Updated'),
        ('PRICE_API_FAILED', 'Price API Failed'),
        
        # Withdrawal Actions
        ('WITHDRAWAL_APPROVED', 'Withdrawal Approved'),
        ('WITHDRAWAL_REJECTED', 'Withdrawal Rejected'),
        
        # System Actions
        ('ADMIN_LOGIN', 'Admin Login'),
        ('ADMIN_LOGOUT', 'Admin Logout'),
        ('SETTINGS_CHANGED', 'System Settings Changed'),
    ]
    
    # Who performed the action
    admin_user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='audit_actions')
    
    # What action was performed
    action = models.CharField(max_length=50, choices=ACTION_TYPES)
    
    # Which user was affected (if any)
    affected_user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='audit_affects')
    
    # Details about the action (JSON format for flexibility)
    details = models.JSONField(default=dict, help_text="Additional details about the action")
    
    # IP address of the admin
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    
    # Timestamp
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'accounts_audit_log'
        ordering = ['-created_at']
    
    def __str__(self):
        admin_name = self.admin_user.username if self.admin_user else "System"
        affected = f" on {self.affected_user.username}" if self.affected_user else ""
        return f"{admin_name} - {self.action}{affected} at {self.created_at.strftime('%Y-%m-%d %H:%M')}"
    
    @classmethod
    def log(cls, admin_user, action, affected_user=None, details=None, ip_address=None):
        """Helper method to create an audit log entry"""
        return cls.objects.create(
            admin_user=admin_user,
            action=action,
            affected_user=affected_user,
            details=details or {},
            ip_address=ip_address
        )