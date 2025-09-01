from rest_framework import generics, status, permissions
from rest_framework.views import APIView
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.db.models import Q, Avg, Count
from django.db import transaction
from utils.api_response import APIResponseBuilder
from authentication.permissions import HasRoles
from accounts.models import UserRoles, Organization
from .models import InventoryCategory, InventoryItem
from .serializers import (
    InventoryCategorySerializer, InventoryCategoryCreateSerializer, InventoryCategoryUpdateSerializer,
    InventoryCategoryListSerializer, InventoryItemSerializer, InventoryItemCreateSerializer,
    InventoryItemUpdateSerializer, InventoryItemListSerializer
)
from .utils import InventoryAccessUtils, InventoryValidationUtils, InventorySearchUtils


class InventoryCategoryListView(APIView):
    """
    List inventory categories with filtering, search, and pagination
    - Superadmin can see all categories across organizations
    - Practice managers and dentists see categories in their organization
    - Dentists only see categories they created
    """
    permission_classes = [permissions.IsAuthenticated, HasRoles]
    required_roles = ['superadmin', 'practice_manager', 'dentist']

    def get(self, request):
        try:
            user = request.user

            # Get base queryset based on user role
            if user.role.name == UserRoles.SUPERADMIN:
                # Superadmin can see all categories across organizations
                queryset = InventoryCategory.objects.filter(
                    is_active=True,
                    is_deleted=False
                )
            else:
                # Practice managers and dentists see categories in their organization
                organization = user.get_organizations().first()
                if not organization:
                    return APIResponseBuilder.error(
                        message="User is not associated with any organization",
                        status_code=status.HTTP_400_BAD_REQUEST
                    )

                # Check access permissions
                if not InventoryAccessUtils.can_access_inventory(user, organization):
                    return APIResponseBuilder.error(
                        message="Access denied to this organization's inventory",
                        status_code=status.HTTP_403_FORBIDDEN
                    )

                # Get organization-specific categories
                queryset = InventoryCategory.objects.filter(
                    organization=organization,
                    is_active=True,
                    is_deleted=False
                )

            # Apply filters
            filters = {
                'name': request.query_params.get('name'),
                'description': request.query_params.get('description'),
                'is_active': request.query_params.get('is_active'),
                'created_by': request.query_params.get('created_by'),
                'search': request.query_params.get('search'),
            }

            # Remove None values
            filters = {k: v for k, v in filters.items() if v is not None}

            # Apply search and filtering
            queryset = InventorySearchUtils.build_category_queryset(queryset, filters)

            # Apply ordering
            sort_by = request.query_params.get('sort_by', 'name')
            sort_order = request.query_params.get('sort_order', 'asc')
            queryset = InventorySearchUtils.apply_ordering(queryset, sort_by, sort_order)

            # Get total count before pagination
            total_count = queryset.count()

            # Pagination
            page_size = min(int(request.query_params.get('page_size', 20)), 100)
            page = int(request.query_params.get('page', 1))
            start = (page - 1) * page_size
            end = start + page_size

            # Apply pagination
            paginated_queryset = queryset[start:end]

            # Serialize data
            serializer = InventoryCategoryListSerializer(paginated_queryset, many=True, context={'request': request})

            return APIResponseBuilder.success(
                message="Inventory categories fetched successfully",
                data={
                    'categories': serializer.data,
                    'pagination': {
                        'page': page,
                        'page_size': page_size,
                        'total_count': total_count,
                        'total_pages': (total_count + page_size - 1) // page_size,
                        'has_next': end < total_count,
                        'has_previous': page > 1
                    }
                }
            )

        except Exception as e:
            return APIResponseBuilder.error(
                message="An error occurred while fetching inventory categories",
                errors=str(e),
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class InventoryCategoryCreateView(APIView):
    """Create a new inventory category"""
    permission_classes = [permissions.IsAuthenticated, HasRoles]
    required_roles = ['superadmin', 'practice_manager']

    @transaction.atomic
    def post(self, request):
        try:
            user = request.user
            
            # Get organization context
            if user.role.name == UserRoles.SUPERADMIN:
                organization_uuid = request.query_params.get('organization_uuid')
                if not organization_uuid:
                    return APIResponseBuilder.error(
                        message="Organization UUID is required for superadmin",
                        status_code=status.HTTP_400_BAD_REQUEST
                    )
                try:
                    organization = Organization.objects.get(uuid=organization_uuid)
                except Organization.DoesNotExist:
                    return APIResponseBuilder.error(
                        message="Organization not found",
                        status_code=status.HTTP_404_NOT_FOUND
                    )
            else:
                organization = user.get_organizations().first()
                if not organization:
                    return APIResponseBuilder.error(
                        message="User is not associated with any organization",
                        status_code=status.HTTP_400_BAD_REQUEST
                    )
            
            # Check access permissions
            if not InventoryAccessUtils.can_access_inventory(user, organization):
                return APIResponseBuilder.error(
                    message="Access denied to this organization's inventory",
                    status_code=status.HTTP_403_FORBIDDEN
                )
            
            # Validate serializer
            serializer = InventoryCategoryCreateSerializer(
                data=request.data,
                context={'request': request, 'organization': organization}  
            )
            
            if not serializer.is_valid():
                return APIResponseBuilder.error(
                    message="Validation failed",
                    errors=serializer.errors,
                    status_code=status.HTTP_400_BAD_REQUEST
                )
            
            # Create category
            category = InventoryCategory.objects.create(
                name=serializer.validated_data['name'],
                description=serializer.validated_data.get('description', ''),
                organization=organization,
                created_by=user,
                updated_by=user
            )
            
            # Return created category
            response_serializer = InventoryCategorySerializer(category, context={'request': request})
            
            return APIResponseBuilder.success(
                message="Inventory category created successfully",
                data={'category': response_serializer.data},
                status_code=status.HTTP_201_CREATED
            )
        except Exception as e:
            transaction.rollback()
            return APIResponseBuilder.error(
                message="An error occurred while creating inventory category",
                errors=str(e),
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class InventoryCategoryDetailView(APIView):
    """
    Retrieve, update, or delete an inventory category
    - Users can view accessible categories
    - Users can only update/delete categories they created (except superadmin)
    """
    permission_classes = [permissions.IsAuthenticated, HasRoles]
    required_roles = ['superadmin', 'practice_manager']

    def get(self, request, uuid):
        try:
            user = request.user

            # Get category
            try:
                category = InventoryCategory.objects.get(
                    uuid=uuid,
                    is_deleted=False
                )
            except InventoryCategory.DoesNotExist:
                return APIResponseBuilder.error(
                    message="Inventory category not found",
                    status_code=status.HTTP_404_NOT_FOUND
                )

            # Check access based on user role
            if user.role.name == UserRoles.SUPERADMIN:
                # Superadmin can access any category
                pass
            else:
                # Practice manager and dentist can access categories in their organization
                organization = user.get_organizations().first()
                if not organization:
                    return APIResponseBuilder.error(
                        message="User is not associated with any organization",
                        status_code=status.HTTP_400_BAD_REQUEST
                    )
                if category.organization.uuid != organization.uuid:
                    return APIResponseBuilder.error(
                        message="Access denied to this inventory category",
                        status_code=status.HTTP_403_FORBIDDEN
                    )

            # Serialize and return
            serializer = InventoryCategorySerializer(category, context={'request': request})

            return APIResponseBuilder.success(
                message="Inventory category fetched successfully",
                data={'category': serializer.data}
            )

        except Exception as e:
            return APIResponseBuilder.error(
                message="An error occurred while fetching inventory category",
                errors=str(e),
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @transaction.atomic
    def put(self, request, uuid):
        try:
            user = request.user

            # Get category
            try:
                category = InventoryCategory.objects.get(
                    uuid=uuid,
                    is_deleted=False
                )
            except InventoryCategory.DoesNotExist:
                return APIResponseBuilder.error(
                    message="Inventory category not found",
                    status_code=status.HTTP_404_NOT_FOUND
                )

            # Check access based on user role
            if user.role.name == UserRoles.SUPERADMIN:
                # Superadmin can modify any category
                pass
            else:
                # Practice manager can modify categories in their organization
                organization = user.get_organizations().first()
                if not organization:
                    return APIResponseBuilder.error(
                        message="User is not associated with any organization",
                        status_code=status.HTTP_400_BAD_REQUEST
                    )
                if category.organization.uuid != organization.uuid:
                    return APIResponseBuilder.error(
                        message="Access denied to modify this inventory category",
                        status_code=status.HTTP_403_FORBIDDEN
                    )
            
            # Validate serializer
            serializer = InventoryCategoryUpdateSerializer(
                category,
                data=request.data,
                context={'request': request, 'organization': category.organization}
            )
            
            if not serializer.is_valid():
                return APIResponseBuilder.error(
                    message="Validation failed",
                    errors=serializer.errors,
                    status_code=status.HTTP_400_BAD_REQUEST
                )
            
            # Update category
            serializer.save(updated_by=user)
            
            # Return updated category
            response_serializer = InventoryCategorySerializer(category, context={'request': request})
            
            return APIResponseBuilder.success(
                message="Inventory category updated successfully",
                data={'category': response_serializer.data}
            )
            
        except Exception as e:
            transaction.rollback()
            return APIResponseBuilder.error(
                message="An error occurred while updating inventory category",
                errors=str(e),
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @transaction.atomic
    def delete(self, request, uuid):
        try:
            user = request.user

            # Get category
            try:
                category = InventoryCategory.objects.get(
                    uuid=uuid,
                    is_deleted=False
                )
            except InventoryCategory.DoesNotExist:
                return APIResponseBuilder.error(
                    message="Inventory category not found",
                    status_code=status.HTTP_404_NOT_FOUND
                )

            # Check access based on user role
            if user.role.name == UserRoles.SUPERADMIN:
                # Superadmin can delete any category
                pass
            else:
                # Practice manager can delete categories in their organization
                organization = user.get_organizations().first()
                if not organization:
                    return APIResponseBuilder.error(
                        message="User is not associated with any organization",
                        status_code=status.HTTP_400_BAD_REQUEST
                    )
                if category.organization.uuid != organization.uuid:
                    return APIResponseBuilder.error(
                        message="Access denied to delete this inventory category",
                        status_code=status.HTTP_403_FORBIDDEN
                    )
            
            # Check if category has items
            if category.items.filter(is_deleted=False).exists():
                return APIResponseBuilder.error(
                    message="Cannot delete category with existing items",
                    status_code=status.HTTP_400_BAD_REQUEST
                )
            
            # Soft delete category
            category.is_deleted = True
            category.is_active = False
            category.updated_by = user
            category.save()
            
            return APIResponseBuilder.success(
                message="Inventory category deleted successfully"
            )
            
        except Exception as e:
            transaction.rollback()
            return APIResponseBuilder.error(
                message="An error occurred while deleting inventory category",
                errors=str(e),
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class InventoryItemListView(APIView):
    """
    List inventory items with filtering, search, and pagination
    - Superadmin can see all items across organizations
    - Practice managers and dentists see items in their organization
    - Dentists only see items they created
    """
    permission_classes = [permissions.IsAuthenticated, HasRoles]
    required_roles = ['superadmin', 'practice_manager', 'dentist']

    def get(self, request):
        try:
            user = request.user

            # Get base queryset based on user role
            if user.role.name == UserRoles.SUPERADMIN:
                # Superadmin can see all items across organizations
                queryset = InventoryItem.objects.filter(
                    is_active=True,
                    is_deleted=False
                )
            else:
                # Practice managers and dentists see items in their organization
                organization = user.get_organizations().first()
                if not organization:
                    return APIResponseBuilder.error(
                        message="User is not associated with any organization",
                        status_code=status.HTTP_400_BAD_REQUEST
                    )

                # Check access permissions
                if not InventoryAccessUtils.can_access_inventory(user, organization):
                    return APIResponseBuilder.error(
                        message="Access denied to this organization's inventory",
                        status_code=status.HTTP_403_FORBIDDEN
                    )

                # Get organization-specific items
                queryset = InventoryItem.objects.filter(
                    organization=organization,
                    is_active=True,
                    is_deleted=False
                )

            # Apply filters
            filters = {
                'name': request.query_params.get('name'),
                'description': request.query_params.get('description'),
                'category_uuid': request.query_params.get('category_uuid'),
                'category_name': request.query_params.get('category_name'), # To filter from category name
                'is_active': request.query_params.get('is_active'),
                'created_by': request.query_params.get('created_by'),
                'search': request.query_params.get('search'),
            }

            # Remove None values
            filters = {k: v for k, v in filters.items() if v is not None}
            
            if filters.get('category_name'): # Filters from category name directly
                queryset = queryset.filter(category__name__icontains=filters['category_name'])

            # Apply search and filtering
            queryset = InventorySearchUtils.build_item_queryset(queryset, filters)

            # Apply ordering
            sort_by = request.query_params.get('sort_by', 'name')
            sort_order = request.query_params.get('sort_order', 'asc')
            queryset = InventorySearchUtils.apply_ordering(queryset, sort_by, sort_order)
            
            # Get total count before pagination
            total_count = queryset.count()
            
            # Pagination
            page_size = min(int(request.query_params.get('page_size', 20)), 100)
            page = int(request.query_params.get('page', 1))
            start = (page - 1) * page_size
            end = start + page_size
            
            # Apply pagination
            paginated_queryset = queryset[start:end]
            
            # Serialize data
            serializer = InventoryItemListSerializer(paginated_queryset, many=True, context={'request': request})
            
            return APIResponseBuilder.success(
                message="Inventory items fetched successfully",
                data={
                    'items': serializer.data,
                    'pagination': {
                        'page': page,
                        'page_size': page_size,
                        'total_count': total_count,
                        'total_pages': (total_count + page_size - 1) // page_size,
                        'has_next': end < total_count,
                        'has_previous': page > 1
                    }
                }
            )
            
        except Exception as e:
            return APIResponseBuilder.error(
                message="An error occurred while fetching inventory items",
                errors=str(e),
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class InventoryItemCreateView(APIView):
    """Create a new inventory item"""
    permission_classes = [permissions.IsAuthenticated, HasRoles]
    required_roles = ['superadmin', 'practice_manager']

    @transaction.atomic
    def post(self, request):
        user = request.user
        # Get organization context
        if user.role.name == UserRoles.SUPERADMIN:
            organization_uuid = request.query_params.get('organization_uuid')
            if not organization_uuid:
                return APIResponseBuilder.error(
                    message="Organization UUID is required for superadmin",
                    status_code=status.HTTP_400_BAD_REQUEST
                )
            try:
                organization = Organization.objects.get(uuid=organization_uuid)
            except Organization.DoesNotExist:
                return APIResponseBuilder.error(
                    message="Organization not found",
                    status_code=status.HTTP_404_NOT_FOUND
                )
        else:
            # Practice manager can only create items in their own organization
            organization = user.get_organizations().first()
            if not organization:
                return APIResponseBuilder.error(
                    message="User is not associated with any organization",
                    status_code=status.HTTP_400_BAD_REQUEST
                )

        # Check access permissions
        if not InventoryAccessUtils.can_access_inventory(user, organization):
            return APIResponseBuilder.error(
                message="Access denied to this organization's inventory",
                status_code=status.HTTP_403_FORBIDDEN
            )

        # Validate serializer
        serializer = InventoryItemCreateSerializer(
            data=request.data,
            context={'request': request, 'organization': organization}
        )

        if not serializer.is_valid():
            return APIResponseBuilder.error(
                message="Validation failed",
                errors=serializer.errors,
                status_code=status.HTTP_400_BAD_REQUEST
            )

        # Get category from context (set by serializer validation)
        category = serializer.context.get('category')

        # Create item
        item = InventoryItem.objects.create(
            name=serializer.validated_data['name'],
            description=serializer.validated_data.get('description', ''),
            category=category,
            organization=organization,
            created_by=user,
            updated_by=user
        )

        # Return created item
        response_serializer = InventoryItemSerializer(item, context={'request': request})

        return APIResponseBuilder.success(
            message="Inventory item created successfully",
            data={'item': response_serializer.data},
            status_code=status.HTTP_201_CREATED
        )


class InventoryItemDetailView(APIView):
    """
    Retrieve, update, or delete an inventory item
    - Users can view accessible items
    - Users can only update/delete items they created (except superadmin)
    """
    permission_classes = [permissions.IsAuthenticated, HasRoles]
    required_roles = ['superadmin', 'practice_manager', 'dentist']

    def get(self, request, uuid):
        try:
            user = request.user

            # Get item
            try:
                item = InventoryItem.objects.get(
                    uuid=uuid,
                    is_deleted=False
                )
            except InventoryItem.DoesNotExist:
                return APIResponseBuilder.error(
                    message="Inventory item not found",
                    status_code=status.HTTP_404_NOT_FOUND
                )

            # Check access based on user role
            if user.role.name == UserRoles.SUPERADMIN:
                # Superadmin can access any item
                pass
            else:
                # Practice manager can access items in their organization
                organization = user.get_organizations().first()
                if not organization:
                    return APIResponseBuilder.error(
                        message="User is not associated with any organization",
                        status_code=status.HTTP_400_BAD_REQUEST
                    )
                if item.organization.uuid != organization.uuid:
                    return APIResponseBuilder.error(
                        message="Access denied to this inventory item",
                        status_code=status.HTTP_403_FORBIDDEN
                    )
 

            # Serialize and return
            serializer = InventoryItemSerializer(item, context={'request': request})

            return APIResponseBuilder.success(
                message="Inventory item fetched successfully",
                data={'item': serializer.data}
            )

        except Exception as e:
            return APIResponseBuilder.error(
                message="An error occurred while fetching inventory item",
                errors=str(e),
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @transaction.atomic
    def put(self, request, uuid):
        try:
            user = request.user

            # Get item
            try:
                item = InventoryItem.objects.get(
                    uuid=uuid,
                    is_deleted=False
                )
            except InventoryItem.DoesNotExist:
                return APIResponseBuilder.error(
                    message="Inventory item not found",
                    status_code=status.HTTP_404_NOT_FOUND
                )

            # Check access based on user role
            if user.role.name == UserRoles.SUPERADMIN:
                # Superadmin can modify any item
                pass
            else:
                # Practice manager can modify items in their organization
                organization = user.get_organizations().first()
                if not organization:
                    return APIResponseBuilder.error(
                        message="User is not associated with any organization",
                        status_code=status.HTTP_400_BAD_REQUEST
                    )
                if item.organization.uuid != organization.uuid:
                    return APIResponseBuilder.error(
                        message="Access denied to modify this inventory item",
                        status_code=status.HTTP_403_FORBIDDEN
                    )
            
            # Validate serializer
            serializer = InventoryItemUpdateSerializer(
                item,
                data=request.data,
                context={'request': request, 'organization': item.organization}
            )
            
            if not serializer.is_valid():
                return APIResponseBuilder.error(
                    message="Validation failed",
                    errors=serializer.errors,
                    status_code=status.HTTP_400_BAD_REQUEST
                )
            
            # Update item
            serializer.save(updated_by=user)
            
            # Return updated item
            response_serializer = InventoryItemSerializer(item, context={'request': request})
            
            return APIResponseBuilder.success(
                message="Inventory item updated successfully",
                data={'item': response_serializer.data}
            )
            
        except Exception as e:
            transaction.rollback()
            return APIResponseBuilder.error(
                message="An error occurred while updating inventory item",
                errors=str(e),
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @transaction.atomic
    def delete(self, request, uuid):
        try:
            user = request.user

            # Get item
            try:
                item = InventoryItem.objects.get(
                    uuid=uuid,
                    is_deleted=False
                )
            except InventoryItem.DoesNotExist:
                return APIResponseBuilder.error(
                    message="Inventory item not found",
                    status_code=status.HTTP_404_NOT_FOUND
                )

            # Check access based on user role
            if user.role.name == UserRoles.SUPERADMIN:
                # Superadmin can delete any item
                pass
            else:
                # Practice manager can delete items in their organization
                organization = user.get_organizations().first()
                if not organization:
                    return APIResponseBuilder.error(
                        message="User is not associated with any organization",
                        status_code=status.HTTP_400_BAD_REQUEST
                    )
                if item.organization.uuid != organization.uuid:
                    return APIResponseBuilder.error(
                        message="Access denied to delete this inventory item",
                        status_code=status.HTTP_403_FORBIDDEN
                    )
            
            # Soft delete item
            item.is_deleted = True
            item.is_active = False
            item.updated_by = user
            item.save()
            
            return APIResponseBuilder.success(
                message="Inventory item deleted successfully"
            )
            
        except Exception as e:
            transaction.rollback()
            return APIResponseBuilder.error(
                message="An error occurred while deleting inventory item",
                errors=str(e),
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


