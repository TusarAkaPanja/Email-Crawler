from rest_framework import permissions
from accounts.models import UserRoles


class HasRoles(permissions.BasePermission):
    """
    Permission class that checks if user has one of the required roles.
    
    Usage:
    - As a class attribute: required_roles = ['practice_manager', 'superadmin']
    - Or override get_required_roles() method in your view
    
    Example:
    class MyView(APIView):
        permission_classes = [HasRoles]
        required_roles = ['practice_manager', 'superadmin']
    """
    
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        
        # Get required roles from view
        required_roles = getattr(view, 'required_roles', None)
        
        # If no roles specified, allow access
        if not required_roles:
            return True
        
        # Ensure required_roles is a list
        if isinstance(required_roles, str):
            required_roles = [required_roles]
        
        # Check if user's role is in required roles
        user_role = request.user.role.name
        return user_role in required_roles


class IsPracticeManagerOrAdmin(permissions.BasePermission):
    """
    Permission for practice managers and superadmins only.
    """
    
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        
        return request.user.role.name in [UserRoles.PRACTICE_MANAGER, UserRoles.SUPERADMIN]


class IsSuperAdmin(permissions.BasePermission):
    """
    Permission for superadmins only.
    """
    
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        
        return request.user.role.name == UserRoles.SUPERADMIN


class IsOrganizationMember(permissions.BasePermission):
    """
    Permission to check if user is a member of the organization.
    Expects organization_id in URL kwargs.
    """
    
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        
        organization_id = view.kwargs.get('organization_id')
        if not organization_id:
            return False
        
        # Check if user is a member of this organization
        return request.user.organization_memberships.filter(
            organization_id=organization_id,
            is_active=True
        ).exists()


class IsOrganizationOwnerOrAdmin(permissions.BasePermission):
    """
    Permission to check if user is owner or admin of the organization.
    Expects organization_id in URL kwargs.
    """
    
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        
        organization_id = view.kwargs.get('organization_id')
        if not organization_id:
            return False
        
        # Check if user is owner or admin of this organization
        membership = request.user.organization_memberships.filter(
            organization_id=organization_id,
            is_active=True
        ).first()
        
        if not membership:
            return False
        
        return membership.member_role in ['owner', 'admin'] 