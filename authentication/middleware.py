import jwt
from django.conf import settings
from django.http import JsonResponse
from django.utils.deprecation import MiddlewareMixin
from django.contrib.auth import get_user_model
from django.urls import resolve
from django.utils import timezone
from rest_framework_simplejwt.tokens import UntypedToken
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError

User = get_user_model()

# Import UserSession here to avoid circular imports
try:
    from accounts.models import UserSession
except ImportError:
    UserSession = None


class RoleBasedAuthMiddleware(MiddlewareMixin):
    """
    Middleware to handle JWT authentication and role-based access control.
    Exempt URLs are defined in settings.ROLE_EXEMPT_URLS
    """
    
    def process_request(self, request):
        # Skip authentication for exempt URLs
        if self.is_exempt_url(request.path):
            return None
        
        # Admin interface is disabled in this API-only application
        
        # Skip authentication for non-API URLs
        if not request.path.startswith('/api/'):
            return None
        
        # Get the authorization header
        auth_header = request.META.get('HTTP_AUTHORIZATION')
        
        if not auth_header or not auth_header.startswith('Bearer '):
            return JsonResponse({
                'error': 'Authentication required',
                'message': 'JWT token is required for this endpoint'
            }, status=401)
        
        # Extract the token
        token = auth_header.split(' ')[1]
        
        try:
            # Validate the token
            UntypedToken(token)
            
            # Decode the token to get user info
            decoded_token = jwt.decode(
                token, 
                settings.SECRET_KEY, 
                algorithms=['HS256']
            )
            
            user_id = decoded_token.get('user_id')
            session_key = decoded_token.get('session_key')
            
            if not user_id:
                raise InvalidToken('Token does not contain user_id')
            
            # Get the user
            try:
                user = User.objects.get(id=user_id)
                if not user.is_active:
                    return JsonResponse({
                        'error': 'Account deactivated',
                        'message': 'Your account has been deactivated'
                    }, status=401)
                
                # Validate session if session_key is present in token
                if session_key and UserSession:
                    try:
                        session = UserSession.objects.get(
                            user=user,
                            session_key=session_key,
                            is_active=True
                        )
                        
                        # Check if session is expired
                        if session.is_expired:
                            session.end_session()
                            return JsonResponse({
                                'error': 'Session expired',
                                'message': 'Your session has expired. Please login again.'
                            }, status=401)
                        
                        # Update last activity
                        session.last_activity_at = timezone.now()
                        session.save(update_fields=['last_activity_at'])
                        
                    except UserSession.DoesNotExist:
                        return JsonResponse({
                            'error': 'Session invalid',
                            'message': 'Your session is no longer valid. Please login again.'
                        }, status=401)
                
                # Add user to request
                request.user = user
                
            except User.DoesNotExist:
                return JsonResponse({
                    'error': 'User not found',
                    'message': 'Invalid token: user does not exist'
                }, status=401)
                
        except TokenError:
            return JsonResponse({
                'error': 'Invalid token',
                'message': 'JWT token is invalid or expired'
            }, status=401)
        except jwt.ExpiredSignatureError:
            return JsonResponse({
                'error': 'Token expired',
                'message': 'JWT token has expired'
            }, status=401)
        except jwt.InvalidTokenError:
            return JsonResponse({
                'error': 'Invalid token',
                'message': 'JWT token is malformed'
            }, status=401)
        except Exception as e:
            return JsonResponse({
                'error': 'Authentication error',
                'message': str(e)
            }, status=401)
        
        return None
    
    def is_exempt_url(self, path):
        """Check if the URL is exempt from authentication"""
        exempt_urls = getattr(settings, 'ROLE_EXEMPT_URLS', [])
        
        # Clean up the path
        if path.startswith('/'):
            path = path[1:]
        if path.endswith('/'):
            path = path[:-1]
        
        for exempt_url in exempt_urls:
            # Clean up the exempt URL
            if exempt_url.startswith('/'):
                exempt_url = exempt_url[1:]
            if exempt_url.endswith('/'):
                exempt_url = exempt_url[:-1]
            
            if path.startswith(exempt_url):
                return True
        
        return False


class RolePermissionMiddleware(MiddlewareMixin):
    """
    Additional middleware for specific role-based permissions.
    This can be used for more granular control if needed.
    """
    
    def process_view(self, request, view_func, view_args, view_kwargs):
        # Skip for exempt URLs
        if hasattr(request, 'user') and request.user.is_authenticated:
            # You can add additional role checks here if needed
            pass
        
        return None 