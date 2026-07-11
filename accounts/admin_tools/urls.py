"""
Separate admin URLs for the custom admin dashboard
Access at: /admin-login/ (not /admin/)
"""
from django.urls import path
from django.contrib.auth import views as auth_views
from django.shortcuts import render
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.decorators import user_passes_test
from accounts.admin_tools import (
    dashboard,
    kyc_approver,
    order_approver,
    user_manager,
    price_manager,
    feedback,
    withdrawal_approver,
)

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
    # Admin Login/Logout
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
    path('kyc/', kyc_approver.kyc_list, name='kyc_list'),
    path('kyc/review/<int:kyc_id>/', kyc_approver.kyc_review, name='kyc_review'),
    path('kyc/approve/<int:kyc_id>/', kyc_approver.kyc_approve, name='kyc_approve'),
    path('kyc/reject/<int:kyc_id>/', kyc_approver.kyc_reject, name='kyc_reject'),
    
    # Order Management
    path('orders/', order_approver.order_list, name='order_list'),
    path('orders/verify/<int:order_id>/', order_approver.order_verify, name='order_verify'),
    path('orders/reject/<int:order_id>/', order_approver.order_reject, name='order_reject'),
    
    # User Management
    path('users/', user_manager.user_list, name='user_list'),
    path('users/<int:user_id>/', user_manager.user_detail, name='user_detail'),
    path('users/<int:user_id>/add-holding/', user_manager.add_holding, name='add_holding'),
    path('users/<int:user_id>/adjust-balance/', user_manager.adjust_balance, name='adjust_balance'),
    path('users/<int:user_id>/freeze/', user_manager.freeze_user, name='freeze_user'),
    path('users/<int:user_id>/impersonate/', user_manager.impersonate_user, name='impersonate_user'),
    
    # Price Management
    path('prices/', price_manager.price_list, name='price_list'),
    path('prices/update/', price_manager.update_price, name='update_price'),
    path('prices/refresh/', price_manager.refresh_prices, name='refresh_prices'),

    # Feedback
    path('feedback/', feedback.feedback_list, name='feedback_list'),
    path('feedback/<int:feedback_id>/', feedback.feedback_detail, name='feedback_detail'),
    path('feedback/bulk-action/', feedback.feedback_bulk_action, name='feedback_bulk_action'),

    # Admin withdrawal Management
    path('withdrawals/', withdrawal_approver.withdrawal_list, name='withdrawal_list'),
    path('withdrawals/<int:withdrawal_id>/', withdrawal_approver.withdrawal_detail, name='withdrawal_detail'),
]

