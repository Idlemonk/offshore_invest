"""
Investment Plan Service - Handles plan management and eligibility
"""
from decimal import Decimal
from django.utils import timezone
from datetime import timedelta
from accounts.models.plans import InvestmentPlan, UserPlanSubscription
from accounts.models.portfolio import Portfolio
from accounts.models.kyc import KYC


class PlanService:
    """
    Service to manage investment plans
    """
    
    @classmethod
    def get_active_plans(cls):
        """Get all active investment plans"""
        return InvestmentPlan.objects.filter(is_active=True)
    
    @classmethod
    def get_plan_by_type(cls, plan_type):
        """Get a specific plan by type"""
        try:
            return InvestmentPlan.objects.get(plan_type=plan_type, is_active=True)
        except InvestmentPlan.DoesNotExist:
            return None
    
    @classmethod
    def get_user_plans(cls, user):
        """Get all subscriptions for a user"""
        return UserPlanSubscription.objects.filter(user=user)
    
    @classmethod
    def get_active_subscription(cls, user):
        """Get user's active plan subscription"""
        try:
            return UserPlanSubscription.objects.get(user=user, status='ACTIVE')
        except UserPlanSubscription.DoesNotExist:
            return None
    
    @classmethod
    def user_has_kyc(cls, user):
        """Check if user has completed KYC"""
        try:
            kyc = user.kyc
            return kyc.status == 'VERIFIED'
        except KYC.DoesNotExist:
            return False
    
    @classmethod
    def get_eligible_plans(cls, user, amount_usd):
        """
        Get plans user is eligible for based on investment amount
        """
        eligible = []
        plans = cls.get_active_plans()
        
        for plan in plans:
            if plan.min_investment <= amount_usd <= plan.max_investment:
                eligible.append(plan)
        
        return eligible
    
    @classmethod
    def subscribe_to_plan(cls, user, plan_type, amount_usd):
        """
        Subscribe user to an investment plan
        """
        # Check KYC
        if not cls.user_has_kyc(user):
            raise ValueError("KYC verification required to subscribe to a plan")
        
        # Get plan
        plan = cls.get_plan_by_type(plan_type)
        if not plan:
            raise ValueError(f"Plan {plan_type} not found or inactive")
        
        # Check investment limits
        if amount_usd < plan.min_investment:
            raise ValueError(f"Minimum investment for {plan.display_name} is ${plan.min_investment}")
        if amount_usd > plan.max_investment:
            raise ValueError(f"Maximum investment for {plan.display_name} is ${plan.max_investment}")
        
        # Check if user already has an active subscription
        existing = cls.get_active_subscription(user)
        if existing:
            raise ValueError("You already have an active plan subscription")
        
        # Calculate lock period
        lock_days = plan.min_lock_months * 30  # Approximate days
        locked_until = timezone.now() + timedelta(days=lock_days)
        
        # Calculate maturation date
        maturity_months = plan.max_lock_months or plan.min_lock_months
        maturity_days = maturity_months * 30
        matured_at = timezone.now() + timedelta(days=maturity_days)
        
        # Create subscription
        subscription = UserPlanSubscription.objects.create(
            user=user,
            plan=plan,
            invested_amount=amount_usd,
            current_value=amount_usd,
            locked_until=locked_until,
            matured_at=matured_at,
            status='ACTIVE'
        )
        
        # Update portfolio
        try:
            portfolio = user.portfolio
            portfolio.total_invested_usd += amount_usd
            portfolio.save()
        except Portfolio.DoesNotExist:
            pass
        
        # Calculate initial ROI
        subscription.calculate_roi()
        
        return subscription
    
    @classmethod
    def calculate_all_roi(cls):
        """
        Calculate ROI for all active subscriptions (scheduled task)
        """
        subscriptions = UserPlanSubscription.objects.filter(status='ACTIVE')
        count = 0
        for sub in subscriptions:
            sub.calculate_roi()
            count += 1
        return count
    
    @classmethod
    def check_matured_plans(cls):
        """
        Check for matured plans (scheduled task)
        """
        now = timezone.now()
        matured = UserPlanSubscription.objects.filter(
            status='ACTIVE',
            matured_at__lte=now
        )
        
        for sub in matured:
            sub.status = 'MATURED'
            sub.save()
        
        return matured.count()
    
    @classmethod
    def get_plan_comparison_data(cls):
        """
        Get data for plan comparison table
        """
        plans = cls.get_active_plans()
        comparison_data = []
        
        for plan in plans:
            comparison_data.append({
                'type': plan.plan_type,
                'display_name': plan.display_name,
                'icon': plan.icon,
                'color': plan.get_plan_color(),
                'badge': plan.get_featured_badge(),
                'min_investment': plan.min_investment,
                'max_investment': plan.max_investment,
                'min_lock_months': plan.min_lock_months,
                'max_lock_months': plan.max_lock_months,
                'expected_roi': plan.expected_roi_percentage,
                'early_withdrawal_fee': plan.early_withdrawal_fee,
                'card_fee': plan.card_fee_per_month,
                'description': plan.description,
            })
        
        return comparison_data
    