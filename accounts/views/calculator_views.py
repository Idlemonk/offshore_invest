"""
Investment Calculator View
"""
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from decimal import Decimal
from accounts.services.plan_service import PlanService
from accounts.services.price_service import PriceService


def calculator_page(request):
    """
    Dedicated Investment Calculator page
    """
    plans = PlanService.get_plans_with_roi()
    
    context = {
        'plans': plans,
        'is_dedicated': True,
    }
    return render(request, 'accounts/calculator.html', context)


@login_required
def calculate_roi(request):
    """
    AJAX endpoint for investment calculator
    """
    from django.http import JsonResponse
    
    amount = Decimal(request.GET.get('amount', 0))
    plan_type = request.GET.get('plan', 'BASIC')
    
    if amount < 50:
        return JsonResponse({'error': 'Minimum investment is $50'}, status=400)
    
    plan = PlanService.get_plan_by_type(plan_type)
    if not plan:
        return JsonResponse({'error': 'Invalid plan selected'}, status=400)
    
    # Calculate ROI
    annual_roi = plan.expected_roi_percentage / 100
    lock_months = plan.min_lock_months
    
    # Simple calculation (not compounding for simplicity)
    total_return = amount * (annual_roi * (lock_months / 12))
    total_value = amount + total_return
    
    # Break-even calculation (based on early withdrawal fee)
    early_withdrawal_fee = plan.early_withdrawal_fee / 100
    break_even_amount = amount * early_withdrawal_fee
    break_even_months = lock_months * 0.5  # Approximate
    
    return JsonResponse({
        'amount': float(amount),
        'plan_name': plan.display_name,
        'annual_roi': float(plan.expected_roi_percentage),
        'lock_months': lock_months,
        'total_return': float(total_return),
        'total_value': float(total_value),
        'break_even_fee': float(break_even_amount),
        'break_even_months': round(break_even_months, 1),
    })

