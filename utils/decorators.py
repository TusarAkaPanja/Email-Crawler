from functools import wraps
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from accounts.models import UserRole


def role_required(allowed_roles):
    """
    Decorator to check if user has required role
    Usage: @role_required(['admin', 'manager'])
    """
    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def wrapper(request, *args, **kwargs):
            if isinstance(allowed_roles, str):
                roles = [allowed_roles]
            else:
                roles = allowed_roles
            
            if not request.user.is_authenticated:
                return JsonResponse({
                    'error': 'Authentication required',
                    'message': 'You must be logged in to access this resource'
                }, status=401)
            
            if request.user.role not in roles:
                return JsonResponse({
                    'error': 'Insufficient permissions',
                    'message': f'This action requires one of the following roles: {", ".join(roles)}'
                }, status=403)
            
            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator


def admin_required(view_func):
    """
    Decorator to require admin role
    """
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return JsonResponse({
                'error': 'Authentication required'
            }, status=401)
        
        if not request.user.is_admin:
            return JsonResponse({
                'error': 'Admin access required'
            }, status=403)
        
        return view_func(request, *args, **kwargs)
    return wrapper


def manager_or_admin_required(view_func):
    """
    Decorator to require manager or admin role
    """
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return JsonResponse({
                'error': 'Authentication required'
            }, status=401)
        
        if not (request.user.is_admin or request.user.is_manager):
            return JsonResponse({
                'error': 'Manager or Admin access required'
            }, status=403)
        
        return view_func(request, *args, **kwargs)
    return wrapper


def email_verified_required(view_func):
    """
    Decorator to require email verification
    """
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return JsonResponse({
                'error': 'Authentication required'
            }, status=401)
        
        if not request.user.is_email_verified:
            return JsonResponse({
                'error': 'Email verification required',
                'message': 'Please verify your email address to access this resource'
            }, status=403)
        
        return view_func(request, *args, **kwargs)
    return wrapper 