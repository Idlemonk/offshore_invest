# Import from individual files (NOT from views.py)
from .dashboard import dashboard
from .kyc_approver import kyc_list, kyc_review, kyc_approve, kyc_reject
from .order_approver import order_list, order_verify, order_reject
from .user_manager import user_list, user_detail, add_holding, adjust_balance, freeze_user, impersonate_user
from .price_manager import price_list, update_price, refresh_prices
from .feedback import feedback_list, feedback_detail, feedback_bulk_action
from .withdrawal_approver import withdrawal_list, withdrawal_detail
from .company_manager import (
    company_settings, contact_messages, contact_message_detail,
    career_positions, career_position_add, career_position_edit, career_position_delete,
    company_reviews_admin, company_review_approve, company_review_delete, company_review_feature
)
from .schema_viewer import schema_viewer, check_migrations
__all__ = [
    'dashboard',
    'kyc_list', 'kyc_review', 'kyc_approve', 'kyc_reject',
    'order_list', 'order_verify',  'order_reject',
    'user_list', 'user_detail', 'add_holding', 'adjust_balance', 'freeze_user', 'impersonate_user',
    'price_list', 'update_price', 'refresh_prices',
    'feedback_list', 'feedback_detail', 'feedback_bulk_action',
    'withdrawal_list', 'withdrawal_detail',
    'company_settings', 'contact_messages', 'contact_message_detail',
    'career_positions', 'career_position_add', 'career_position_edit', 'career_position_delete',
    'company_reviews_admin', 'company_review_approve', 'company_review_delete', 'company_review_feature',
    'schema_viewer', 'check_migrations', 
]

