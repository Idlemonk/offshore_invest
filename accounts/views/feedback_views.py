"""
Feedback Views - Handle user issue reports
"""
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.contrib.auth.decorators import login_required
from accounts.models.feedback import UserFeedback
import json


@login_required
@require_http_methods(["POST"])
@csrf_exempt
def submit_feedback(request):
    """Submit user feedback via AJAX"""
    try:
        data = json.loads(request.body)
        message = data.get('message', '').strip()
        page_url = data.get('page_url', '')
        browser_info = data.get('browser_info', '')
        
        if not message:
            return JsonResponse({'error': 'Message is required'}, status=400)
        
        # Check file size if screenshot exists
        screenshot = request.FILES.get('screenshot')
        if screenshot and screenshot.size > 4 * 1024 * 1024:
            return JsonResponse({'error': 'Screenshot too large (max 4MB)'}, status=400)
        
        feedback = UserFeedback.objects.create(
            user=request.user,
            message=message,
            page_url=page_url,
            browser_info=browser_info,
            screenshot=screenshot,
            status='NEW'
        )
        
        return JsonResponse({'success': True, 'feedback_id': feedback.id})
    
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)
    