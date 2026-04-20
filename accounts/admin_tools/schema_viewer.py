"""
Database Schema Viewer - Admin tool to see all models and their record counts
Only accessible by superusers
"""
from django.contrib.admin.views.decorators import staff_member_required
from django.shortcuts import render
from django.apps import apps
from django.contrib.auth.models import User
from django.db import connection
from django.core.management import call_command
from io import StringIO


@staff_member_required
def schema_viewer(request):
    """
    Display all models in the project with their record counts
    Only superusers can access this view
    """
    # Check if user is superuser
    if not request.user.is_superuser:
        from django.http import HttpResponseForbidden
        return HttpResponseForbidden("Access denied. Superuser privileges required.")
    
    # Get all models from all installed apps
    all_models = []
    model_stats = []
    
    for app_config in apps.get_app_configs():
        app_name = app_config.name
        app_label = app_config.label
        
        # Skip Django's internal apps and third-party apps if desired
        if app_name.startswith('django.') or app_name.startswith('debug_toolbar'):
            continue
        
        models_list = app_config.get_models()
        
        for model in models_list:
            model_name = model.__name__
            table_name = model._meta.db_table
            
            try:
                record_count = model.objects.count()
                status = "✅" if record_count > 0 else "⚠️"
            except Exception as e:
                record_count = f"Error: {str(e)[:50]}"
                status = "❌"
            
            # Get field count
            field_count = len(model._meta.get_fields())
            
            # Get if model has a custom manager
            has_manager = hasattr(model, 'objects')
            
            model_stats.append({
                'app_name': app_label,
                'app_verbose': app_config.verbose_name,
                'model_name': model_name,
                'table_name': table_name,
                'record_count': record_count,
                'status': status,
                'field_count': field_count,
                'has_manager': has_manager,
            })
    
    # Sort by app name then model name
    model_stats.sort(key=lambda x: (x['app_name'], x['model_name']))
    
    # Get database connection info
    db_info = {
        'engine': connection.settings_dict.get('ENGINE', 'Unknown').split('.')[-1],
        'name': connection.settings_dict.get('NAME', 'Unknown'),
        'is_connected': connection.connection is not None,
    }
    
    # Get total record count across all user-related tables
    total_users = User.objects.count()
    
    # Group by app for display
    apps_grouped = {}
    for stat in model_stats:
        app_key = stat['app_name']
        if app_key not in apps_grouped:
            apps_grouped[app_key] = {
                'verbose_name': stat['app_verbose'],
                'models': []
            }
        apps_grouped[app_key]['models'].append(stat)
    
    context = {
        'apps_grouped': apps_grouped,
        'total_models': len(model_stats),
        'total_users': total_users,
        'db_info': db_info,
        'app_count': len(apps_grouped),
    }
    
    return render(request, 'admin/schema_viewer.html', context)


@staff_member_required
def check_migrations(request):
    """
    Check if all migrations are applied
    """
    if not request.user.is_superuser:
        from django.http import HttpResponseForbidden
        return HttpResponseForbidden("Access denied. Superuser privileges required.")
    
    out = StringIO()
    try:
        call_command('showmigrations', stdout=out)
        migrations_output = out.getvalue()
    except Exception as e:
        migrations_output = f"Error checking migrations: {str(e)}"
    
    context = {
        'migrations_output': migrations_output,
    }
    return render(request, 'admin/migrations_check.html', context)
