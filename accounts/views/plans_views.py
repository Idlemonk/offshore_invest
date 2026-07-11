"""
Investment Plans Views - Display and manage plans
"""
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from decimal import Decimal
from accounts.services.plan_service import PlanService
from accounts.services.portfolio_service import PortfolioService


def plans_page(request):
    """
    Display all investment plans with comparison
    """
    plan_data = PlanService.get_plan_comparison_data()
    
    # Get user's current subscription if logged in
    user_plan = None
    if request.user.is_authenticated:
        user_plan = PlanService.get_active_subscription(request.user)
    
    context = {
        'plans': plan_data,
        'user_plan': user_plan,
        'has_kyc': request.user.is_authenticated and PlanService.user_has_kyc(request.user),
    }
    return render(request, 'accounts/plans.html', context)


@login_required
def plan_subscribe(request, plan_type):
    """
    Subscribe to a specific investment plan
    """
    if request.method != 'POST':
        return redirect('accounts:plans')
    
    amount_str = request.POST.get('amount', '0')
    try:
        amount = Decimal(amount_str)
    except:
        messages.error(request, "Invalid amount")
        return redirect('accounts:plans')
    
    # Check KYC
    if not PlanService.user_has_kyc(request.user):
        messages.warning(request, 'KYC verification required before subscribing to a plan.')
        return redirect('accounts:kyc_status')
    
    try:
        subscription = PlanService.subscribe_to_plan(request.user, plan_type, amount)
        messages.success(
            request,
            f"Successfully subscribed to {subscription.plan.display_name} Plan! "
            f"Your funds are locked until {subscription.locked_until.strftime('%B %d, %Y')}"
        )
        return redirect('accounts:dashboard')
    
    except ValueError as e:
        messages.error(request, str(e))
        return redirect('accounts:plans')


@login_required
def plan_details(request, plan_type):
    """
    Detailed view of a specific plan
    """
    plan = PlanService.get_plan_by_type(plan_type)
    if not plan:
        messages.error(request, "Plan not found")
        return redirect('accounts:plans')
    
    # Get portfolio value for eligibility
    portfolio_summary = PortfolioService.get_portfolio_summary(request.user)
    portfolio_value = portfolio_summary.get('current_value', 0)
    
    # Check if user is eligible
    is_eligible = PlanService.user_has_kyc(request.user) and \
                  plan.min_investment <= portfolio_value <= plan.max_investment
    
    context = {
        'plan': plan,
        'portfolio_value': portfolio_value,
        'is_eligible': is_eligible,
        'has_kyc': PlanService.user_has_kyc(request.user),
    }
    return render(request, 'accounts/plan_detail.html', context)

