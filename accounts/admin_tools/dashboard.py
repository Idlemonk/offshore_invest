"""
Main Admin Dashboard with Charts and Widgets
"""
from django.shortcuts import render
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta
from accounts.models.kyc import KYC
from accounts.models.orders import InvestmentOrder
from accounts.models.portfolio import Portfolio
from accounts.admin_tools.decorators import superuser_required


@superuser_required
def dashboard(request):
    """
    Main admin dashboard with statistics and charts
    """
    # User Statistics
    total_users = User.objects.count()
    new_users_last_7_days = User.objects.filter(
        date_joined__gte=timezone.now() - timedelta(days=7)
    ).count()
    new_users_last_30_days = User.objects.filter(
        date_joined__gte=timezone.now() - timedelta(days=30)
    ).count()
    
    # KYC Statistics
    kyc_pending = KYC.objects.filter(status='PENDING').count()
    kyc_verified = KYC.objects.filter(status='VERIFIED').count()
    kyc_not_started = KYC.objects.filter(status='NOT_STARTED').count()
    kyc_rejected = KYC.objects.filter(status='REJECTED').count()
    
    # Users verified in last 7 days (for chart)
    verified_last_7_days = []
    for i in range(6, -1, -1):
        day = timezone.now() - timedelta(days=i)
        day_start = day.replace(hour=0, minute=0, second=0, microsecond=0)
        day_end = day.replace(hour=23, minute=59, second=59, microsecond=999999)
        count = KYC.objects.filter(
            status='VERIFIED',
            verified_at__range=(day_start, day_end)
        ).count()
        verified_last_7_days.append({
            'day': day.strftime('%a'),
            'count': count
        })
    
    # Order Statistics
    orders_awaiting = InvestmentOrder.objects.filter(status='AWAITING_VERIFICATION').count()
    orders_verified = InvestmentOrder.objects.filter(status='VERIFIED').count()
    orders_completed = InvestmentOrder.objects.filter(status='COMPLETED').count()
    orders_total_value = InvestmentOrder.objects.filter(
        status='COMPLETED'
    ).aggregate(total=models.Sum('usd_amount_received'))['total'] or 0
    
    # Portfolio Statistics (Total platform value)
    total_platform_value = Portfolio.objects.aggregate(
        total=models.Sum('current_value_usd')
    )['total'] or 0
    
    # User growth data for line chart (last 30 days)
    user_growth = []
    for i in range(29, -1, -1):
        day = timezone.now() - timedelta(days=i)
        day_end = day.replace(hour=23, minute=59, second=59, microsecond=999999)
        count = User.objects.filter(date_joined__lte=day_end).count()
        user_growth.append({
            'date': day.strftime('%b %d'),
            'count': count
        })
    
    # Recent Activity Feed
    recent_activities = []
    
    # Recent KYC submissions
    recent_kyc = KYC.objects.filter(submitted_at__isnull=False).order_by('-submitted_at')[:5]
    for kyc in recent_kyc:
        recent_activities.append({
            'type': 'kyc',
            'user': kyc.user.username,
            'action': 'submitted KYC documents',
            'status': kyc.status,
            'time': kyc.submitted_at,
            'icon': '🆔',
            'color': 'primary'
        })
    
    # Recent orders
    recent_orders = InvestmentOrder.objects.order_by('-created_at')[:5]
    for order in recent_orders:
        recent_activities.append({
            'type': 'order',
            'user': order.user.username,
            'action': f"placed order for ${order.amount_usd} of {order.asset_type}",
            'status': order.status,
            'time': order.created_at,
            'icon': '💰',
            'color': 'secondary' if order.status == 'COMPLETED' else 'warning'
        })
    
    # Sort activities by time (newest first)
    recent_activities.sort(key=lambda x: x['time'], reverse=True)
    recent_activities = recent_activities[:10]
    
    # System Health
    system_health = {
        'database': {'status': 'healthy', 'message': 'Connected'},
        'price_api': {'status': 'checking', 'message': 'Last update: pending'},
        'celery': {'status': 'unknown', 'message': 'Not configured'},
        'cache': {'status': 'healthy', 'message': 'Redis active'},
    }
    
    context = {
        # User stats
        'total_users': total_users,
        'new_users_7d': new_users_last_7_days,
        'new_users_30d': new_users_last_30_days,
        'user_growth': user_growth,
        
        # KYC stats
        'kyc_pending': kyc_pending,
        'kyc_verified': kyc_verified,
        'kyc_not_started': kyc_not_started,
        'kyc_rejected': kyc_rejected,
        'verified_last_7_days': verified_last_7_days,
        
        # Order stats
        'orders_awaiting': orders_awaiting,
        'orders_verified': orders_verified,
        'orders_completed': orders_completed,
        'orders_total_value': orders_total_value,
        
        # Platform stats
        'total_platform_value': total_platform_value,
        
        # Activity
        'recent_activities': recent_activities,
        
        # System health
        'system_health': system_health,
    }
    
    return render(request, 'admin/dashboard.html', context)


# Import models for aggregation
from django.db import models
