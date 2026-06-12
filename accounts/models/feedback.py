"""
Feedback Model - User issue reports and suggestions
"""
from django.db import models
from django.contrib.auth.models import User


class UserFeedback(models.Model):
    STATUS_CHOICES = [
        ('NEW', 'New'),
        ('REVIEWED', 'Reviewed'),
        ('RESOLVED', 'Resolved'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='feedback')
    
    # Feedback content
    message = models.TextField()
    page_url = models.CharField(max_length=500, blank=True)
    browser_info = models.CharField(max_length=200, blank=True)
    screenshot = models.ImageField(upload_to='feedback/', null=True, blank=True)
    
    # Status tracking
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='NEW')
    admin_response = models.TextField(blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'accounts_user_feedback'
        ordering = ['-created_at']
    
    def __str__(self):
        user_name = self.user.username if self.user else 'Anonymous'
        return f"{user_name} - {self.created_at.strftime('%Y-%m-%d')}"
    

