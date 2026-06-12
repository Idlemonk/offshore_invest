"""
Order Views - Display user orders
"""
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from accounts.models.orders import InvestmentOrder


@login_required
def order_list(request):
    """
    Display all orders for the logged-in user
    """
    orders = InvestmentOrder.objects.filter(user=request.user).order_by('-created_at')
    
    context = {
        'orders': orders,
    }
    return render(request, 'accounts/order_status.html', context)
