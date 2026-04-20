"""
Admin decorators - Restrict access to superusers only
"""
from django.contrib.admin.views.decorators import staff_member_required
from django.core.exceptions import PermissionDenied
from functools import wraps


def superuser_required(view_func):
    """
    Decorator that restricts access to superusers only
    """
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            from django.shortcuts import redirect
            return redirect('admin_login')
        
        if not request.user.is_superuser:
            raise PermissionDenied("Access denied. Superuser privileges required.")
        
        return view_func(request, *args, **kwargs)
    return wrapper


def admin_required(view_func):
    """
    Decorator for admin pages (staff members)
    """
    return staff_member_required(view_func)
