from accounts.models import Organization, UserRoles


def get_organization_for_user(user, organization_uuid):
    """
    Get organization based on user's role and permissions.
    
    Args:
        user: The authenticated user making the request
        organization_uuid: The UUID of the organization to retrieve
        
    Returns:
        Organization instance if user has access, None otherwise
        
    Logic:
        - Practice managers can only access organizations where they are active members
        - Superadmins can access any organization by UUID
        - Other roles return None
    """
    if user.role.name == UserRoles.PRACTICE_MANAGER:
        # Practice managers can only access organizations where they are active members
        return Organization.objects.filter(
            members__user=user,
            members__is_active=True,
            uuid=organization_uuid
        ).first()
    elif user.role.name == UserRoles.SUPERADMIN:
        # Superadmins can access any organization by UUID
        try:
            return Organization.objects.get(uuid=organization_uuid)
        except Organization.DoesNotExist:
            return None
    else:
        # Other roles don't have organization access
        return None 