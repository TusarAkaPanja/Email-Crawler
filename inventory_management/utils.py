from django.db.models import Q, Count
from django.utils import timezone
from accounts.models import UserRoles
from .models import InventoryCategory, InventoryItem


class InventoryAccessUtils:
    """Utility class for inventory access control and permissions"""
    
    @staticmethod
    def can_access_inventory(user, organization):
        """
        Check if user can access inventory for an organization
        
        Args:
            user: User instance
            organization: Organization instance
            
        Returns:
            bool: True if user can access inventory
        """
        # Superadmin can access any organization's inventory
        if user.role.name == UserRoles.SUPERADMIN:
            return True
        
        # Practice managers and dentists can only access their own organization's inventory
        if user.get_organizations().first():
            return user.get_organizations().first().uuid == organization.uuid
        
        return False
    
    @staticmethod
    def can_modify_inventory(user, inventory_item=None, inventory_category=None):
        """
        Check if user can modify inventory items/categories
        
        Args:
            user: User instance
            inventory_item: InventoryItem instance (optional)
            inventory_category: InventoryCategory instance (optional)
            
        Returns:
            bool: True if user can modify inventory
        """
        # Superadmin can modify any inventory
        if user.role.name == UserRoles.SUPERADMIN:
            return True
        
        # Practice managers can modify inventory in their organization
        if user.role.name == 'practice_manager':
            if inventory_item:
                return inventory_item.organization.uuid == user.get_organizations().first().uuid
            elif inventory_category:
                return inventory_category.organization.uuid == user.get_organizations().first().uuid
        
        # Dentists can only modify inventory they created
        if user.role.name == 'dentist':
            if inventory_item:
                return inventory_item.created_by == user
            elif inventory_category:
                return inventory_category.created_by == user
        
        return False
    
    @staticmethod
    def get_accessible_categories(user, organization):
        """
        Get categories that user can access
        
        Args:
            user: User instance
            organization: Organization instance
            
        Returns:
            QuerySet: Categories accessible to user
        """
        if not InventoryAccessUtils.can_access_inventory(user, organization):
            return InventoryCategory.objects.none()
        
        if user.role.name == UserRoles.SUPERADMIN:
            return InventoryCategory.objects.filter(
                is_active=True,
                is_deleted=False
            )
        else:
            return InventoryCategory.objects.filter(
                organization=organization,
                is_active=True,
                is_deleted=False
            )
        
    
    @staticmethod
    def get_accessible_items(user, organization):
        """
        Get items that user can access
        
        Args:
            user: User instance
            organization: Organization instance
            
        Returns:
            QuerySet: Items accessible to user
        """
        if not InventoryAccessUtils.can_access_inventory(user, organization):
            return InventoryItem.objects.none()
        
        queryset = InventoryItem.objects.filter(
            organization=organization,
            is_active=True,
            is_deleted=False
        )
        
        # Superadmin and practice managers can see all items
        if user.role.name in [UserRoles.SUPERADMIN, 'practice_manager']:
            return queryset
        
        # Dentists can only see items they created
        return queryset.filter(created_by=user)


class InventoryValidationUtils:
    """Utility class for inventory validation and business rules"""
    
    @staticmethod
    def validate_category_name_uniqueness(name, organization, exclude_uuid=None):
        """
        Validate that category name is unique within organization
        
        Args:
            name: Category name to validate
            organization: Organization instance
            exclude_uuid: UUID to exclude from validation (for updates)
            
        Returns:
            tuple: (is_valid, error_message)
        """
        queryset = InventoryCategory.objects.filter(
            name__iexact=name,
            organization=organization,
            is_deleted=False
        )
        
        if exclude_uuid:
            queryset = queryset.exclude(uuid=exclude_uuid)
        
        if queryset.exists():
            return False, f"Category with name '{name}' already exists in this organization"
        
        return True, None
    
    @staticmethod
    def validate_item_name_uniqueness(name, category, organization, exclude_uuid=None):
        """
        Validate that item name is unique within category and organization
        
        Args:
            name: Item name to validate
            category: Category instance
            organization: Organization instance
            exclude_uuid: UUID to exclude from validation (for updates)
            
        Returns:
            tuple: (is_valid, error_message)
        """
        queryset = InventoryItem.objects.filter(
            name__iexact=name,
            category=category,
            organization=organization,
            is_deleted=False
        )
        
        if exclude_uuid:
            queryset = queryset.exclude(uuid=exclude_uuid)
        
        if queryset.exists():
            return False, f"Item with name '{name}' already exists in this category"
        
        return True, None


class InventorySearchUtils:
    """Utility class for inventory search and filtering"""
    
    @staticmethod
    def build_category_queryset(base_queryset, filters):
        """
        Build filtered queryset for categories
        
        Args:
            base_queryset: Base queryset to filter
            filters: Dictionary of filters
            
        Returns:
            QuerySet: Filtered queryset
        """
        queryset = base_queryset
        
        # Filter by name
        if filters.get('name'):
            queryset = queryset.filter(name__icontains=filters['name'])
        
        # Filter by description
        if filters.get('description'):
            queryset = queryset.filter(description__icontains=filters['description'])
        
        # Filter by active status
        if filters.get('is_active') is not None:
            queryset = queryset.filter(is_active=filters['is_active'])
        
        # Filter by created_by
        if filters.get('created_by'):
            queryset = queryset.filter(created_by__uuid=filters['created_by'])
        
        # Search across multiple fields
        if filters.get('search'):
            search_term = filters['search']
            queryset = queryset.filter(
                Q(name__icontains=search_term) |
                Q(description__icontains=search_term)
            )
        
        return queryset
    
    @staticmethod
    def build_item_queryset(base_queryset, filters):
        """
        Build filtered queryset for items
        
        Args:
            base_queryset: Base queryset to filter
            filters: Dictionary of filters
            
        Returns:
            QuerySet: Filtered queryset
        """
        queryset = base_queryset
        
        # Filter by name
        if filters.get('name'):
            queryset = queryset.filter(name__icontains=filters['name'])
        
        # Filter by description
        if filters.get('description'):
            queryset = queryset.filter(description__icontains=filters['description'])
        
        # Filter by category
        if filters.get('category_uuid'):
            queryset = queryset.filter(category__uuid=filters['category_uuid'])
        
        # Filter by active status
        if filters.get('is_active') is not None:
            queryset = queryset.filter(is_active=filters['is_active'])
        
        # Filter by created_by
        if filters.get('created_by'):
            queryset = queryset.filter(created_by__uuid=filters['created_by'])
        
        # Search across multiple fields (excluding related fields to avoid GROUP BY conflicts)
        if filters.get('search'):
            search_term = filters['search']
            queryset = queryset.filter(
                Q(name__icontains=search_term) |
                Q(description__icontains=search_term)
            )
        
        return queryset
    
    @staticmethod
    def apply_ordering(queryset, order_by, order_direction='asc'):
        """
        Apply ordering to queryset
        
        Args:
            queryset: QuerySet to order
            order_by: Field to order by
            order_direction: Order direction ('asc' or 'desc')
            
        Returns:
            QuerySet: Ordered queryset
        """
        if not order_by:
            return queryset
        
        # Validate order_by field
        valid_fields = ['name', 'created_at', 'updated_at']
        if order_by not in valid_fields:
            order_by = 'created_at'
        
        # Apply ordering
        if order_direction.lower() == 'desc':
            order_by = f'-{order_by}'
        
        return queryset.order_by(order_by)
