"""
Company Models - Company information, contact messages, reviews
"""
from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinLengthValidator, EmailValidator


class CompanyInfo(models.Model):
    """
    Company information and settings
    """
    # Company details
    company_name = models.CharField(max_length=200, default='Offshore Investment')
    tagline = models.CharField(max_length=200, blank=True)
    description = models.TextField(blank=True, help_text="About Us content")
    
    # Contact information
    email = models.EmailField(default='support@offshoreinvestment.com')
    phone = models.CharField(max_length=50, default='+1 (555) 000-0000')
    address = models.TextField(blank=True)
    
    # Social media
    facebook_url = models.URLField(blank=True)
    twitter_url = models.URLField(blank=True)
    linkedin_url = models.URLField(blank=True)
    instagram_url = models.URLField(blank=True)
    youtube_url = models.URLField(blank=True)
    
    # Company culture content
    culture_content = models.TextField(blank=True, help_text="Our Culture page content")
    vision = models.TextField(blank=True)
    mission = models.TextField(blank=True)
    values = models.JSONField(default=list, blank=True, help_text="List of company values")
    
    # Timestamps
    updated_at = models.DateTimeField(auto_now=True)
    updated_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    
    class Meta:
        db_table = 'accounts_company_info'
        verbose_name_plural = 'Company Information'
    
    def __str__(self):
        return self.company_name
    
    @classmethod
    def get_info(cls):
        """Get company info, create defaults if none exist"""
        info = cls.objects.first()
        if not info:
            info = cls.objects.create()
        return info


class ContactMessage(models.Model):
    """
    Messages sent through contact form
    """
    STATUS_CHOICES = [
        ('NEW', 'New'),
        ('READ', 'Read'),
        ('REPLIED', 'Replied'),
        ('RESOLVED', 'Resolved'),
    ]
    
    # Sender information
    name = models.CharField(max_length=200, validators=[MinLengthValidator(2)])
    email = models.EmailField(validators=[EmailValidator()])
    subject = models.CharField(max_length=200)
    message = models.TextField()
    
    # User reference (if logged in)
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='contact_messages')
    
    # Status tracking
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='NEW')
    admin_response = models.TextField(blank=True)
    responded_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='contact_responses')
    responded_at = models.DateTimeField(null=True, blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'accounts_contact_message'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.name} - {self.subject[:50]}"
    
    def mark_read(self):
        self.status = 'READ'
        self.save()
    
    def mark_replied(self, admin_user, response):
        self.status = 'REPLIED'
        self.admin_response = response
        self.responded_by = admin_user
        self.responded_at = models.DateTimeField(auto_now=True)
        self.save()


class CareerPosition(models.Model):
    """
    Job positions for Careers page
    """
    STATUS_CHOICES = [
        ('OPEN', 'Open'),
        ('CLOSED', 'Closed'),
        ('FILLED', 'Filled'),
    ]
    
    title = models.CharField(max_length=200)
    department = models.CharField(max_length=100)
    location = models.CharField(max_length=100, help_text="Remote / On-site / Hybrid")
    description = models.TextField()
    requirements = models.TextField()
    responsibilities = models.TextField(blank=True)
    salary_range = models.CharField(max_length=100, blank=True)
    
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='OPEN')
    display_order = models.IntegerField(default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'accounts_career_position'
        ordering = ['display_order', '-created_at']
    
    def __str__(self):
        return f"{self.title} - {self.department} ({self.status})"


class CompanyReview(models.Model):
    """
    User reviews and ratings
    """
    RATING_CHOICES = [(i, f"{i} Stars") for i in range(1, 6)]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reviews')
    
    # Review content
    rating = models.IntegerField(choices=RATING_CHOICES)
    title = models.CharField(max_length=200)
    review = models.TextField()
    
    # Approval
    is_approved = models.BooleanField(default=False)
    featured = models.BooleanField(default=False)
    is_anonymous = models.BooleanField(default=False)
    
    # Investment details (optional)
    amount_invested = models.DecimalField(max_digits=15, decimal_places=2, null=True, blank=True)
    duration_months = models.IntegerField(null=True, blank=True)
    roi_achieved = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    
    # Admin
    approved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='approved_reviews')
    approved_at = models.DateTimeField(null=True, blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'accounts_company_review'
        ordering = ['-featured', '-created_at']
    
    def __str__(self):
        user_name = "Anonymous" if self.is_anonymous else self.user.username
        return f"{user_name} - {self.rating}⭐ - {self.title[:50]}"
    
    def approve(self, admin_user):
        self.is_approved = True
        self.approved_by = admin_user
        self.approved_at = models.DateTimeField(auto_now=True)
        self.save()
        