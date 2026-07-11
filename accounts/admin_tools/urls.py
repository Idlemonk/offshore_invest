"""
Separate admin URLs for the custom admin dashboard
Access at: /admin-login/ (not /admin/)
"""
from django.urls import path
from django.contrib.auth import views as auth_views
from django.shortcuts import render
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.decorators import user_passes_test 
from accounts.admin_tools.dashboard import dashboard
from accounts.admin_tools import (
    kyc_approver,
    order_approver,
    user_manager,
    price_manager,
    feedback,
    withdrawal_approver,
    company_manager,
)

app_name = 'admin_tools'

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
    path('',dashboard, name='dashboard'),
    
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
    
    # Feedback Management
    path('feedback/', feedback.feedback_list, name='feedback_list'),
    path('feedback/<int:feedback_id>/', feedback.feedback_detail, name='feedback_detail'),
    path('feedback/bulk-action/', feedback.feedback_bulk_action, name='feedback_bulk_action'),
    
    # Withdrawal Management
    path('withdrawals/', withdrawal_approver.withdrawal_list, name='withdrawal_list'),
    path('withdrawals/<int:withdrawal_id>/', withdrawal_approver.withdrawal_detail, name='withdrawal_detail'),
    
    # Company Management
    path('company/settings/', company_manager.company_settings, name='company_settings'),
    path('company/contact/', company_manager.contact_messages, name='contact_messages'),
    path('company/contact/<int:message_id>/', company_manager.contact_message_detail, name='contact_message_detail'),
    path('company/careers/', company_manager.career_positions, name='career_positions'),
    path('company/careers/add/', company_manager.career_position_add, name='career_position_add'),
    path('company/careers/edit/<int:position_id>/', company_manager.career_position_edit, name='career_position_edit'),
    path('company/careers/delete/<int:position_id>/', company_manager.career_position_delete, name='career_position_delete'),
    path('company/reviews/', company_manager.company_reviews_admin, name='company_reviews'),
    path('company/reviews/approve/<int:review_id>/', company_manager.company_review_approve, name='company_review_approve'),
    path('company/reviews/delete/<int:review_id>/', company_manager.company_review_delete, name='company_review_delete'),
    path('company/reviews/feature/<int:review_id>/', company_manager.company_review_feature, name='company_review_feature'),
]


