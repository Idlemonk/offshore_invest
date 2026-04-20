"""
Separate admin URLs for the custom admin dashboard
Access at: /admin-login/ (not /admin/)
"""
from django.urls import path
from django.contrib.auth import views as auth_views
from django.shortcuts import render
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.decorators import user_passes_test

app_name = 'admin_tools'

# Simple dashboard view for testing
@staff_member_required
def dashboard(request):
    """Temporary dashboard - will be replaced with full version"""
    from django.contrib.auth.models import User
    from django.utils import timezone
    from datetime import timedelta
    
    context = {
        'total_users': User.objects.count(),
        'new_users_7d': User.objects.filter(date_joined__gte=timezone.now() - timedelta(days=7)).count(),
        'user': request.user,
    }
    return render(request, 'admin/dashboard.html', context)


# Simple KYC placeholder
@staff_member_required
def kyc_list(request):
    return render(request, 'admin/coming_soon.html', {'title': 'KYC Management', 'user': request.user})


# Simple orders placeholder
@staff_member_required
def order_list(request):
    return render(request, 'admin/coming_soon.html', {'title': 'Order Management', 'user': request.user})


# Simple users placeholder
@staff_member_required
def user_list(request):
    return render(request, 'admin/coming_soon.html', {'title': 'User Management', 'user': request.user})


# Simple prices placeholder
@staff_member_required
def price_list(request):
    return render(request, 'admin/coming_soon.html', {'title': 'Price Management', 'user': request.user})


urlpatterns = [
    # Admin Login
    path('login/', auth_views.LoginView.as_view(
        template_name='admin/login.html',
        redirect_authenticated_user=True,
        extra_context={'admin_site': True}
    ), name='login'),
    
    path('logout/', auth_views.LogoutView.as_view(
        next_page='admin_tools:login'
    ), name='logout'),
    
    # Main Dashboard
    path('', dashboard, name='dashboard'),
    
    # KYC Management
    path('kyc/', kyc_list, name='kyc_list'),
    
    # Order Management
    path('orders/', order_list, name='order_list'),
    
    # User Management
    path('users/', user_list, name='user_list'),
    
    # Price Management
    path('prices/', price_list, name='price_list'),
]
