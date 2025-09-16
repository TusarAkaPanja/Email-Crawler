from rest_framework import generics, status, permissions
from rest_framework.decorators import api_view, permission_classes
from rest_framework.views import APIView
from rest_framework.response import Response
from django.contrib.auth import authenticate
from django.shortcuts import get_object_or_404
from django.utils import timezone
from datetime import timedelta
from django.db.models import Count, Case, When, Q
from utils.api_response import APIResponseBuilder
from utils.organization_utils import get_organization_for_user
from .models import User, UserRoles, Organization, OrganizationMember
from .serializers import (
    UserSerializer, UserCreateSerializer, UserUpdateSerializer,
    UserProfileSerializer, UserProfileUpdateSerializer, UserProfileDetailSerializer,
    ChangePasswordSerializer, OrganizationSerializer, OrganizationListSerializer,
    OrganizationMemberSerializer
)
from authentication.permissions import HasRoles, IsPracticeManagerOrAdmin, IsSuperAdmin
from utils.email_utils import send_verification_email, send_password_to_user, send_password_reset_success_email
from authentication.utils import OTPManager, SessionManager
from django.db import transaction

class UserListView(APIView):
    """List all users - Practice Manager and Super Admin only"""
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated, HasRoles]
    required_roles = ['practice_manager', 'superadmin']
    
    def get(self, request):
        try:
            """Filter users based on role permissions"""
            user = request.user
            superadmin_role = UserRoles.objects.get(name=UserRoles.SUPERADMIN)
            # Superadmins can see all users
            if user.role.name == UserRoles.SUPERADMIN:
                # Single aggregated query to get all counts
                last_month_date = timezone.now() - timedelta(days=30)
                
                # Get all statistics in a single query using aggregation
                stats = User.objects.exclude(role=superadmin_role).aggregate(
                    total_count=Count('id'),
                    total_count_increased_last_month=Count(
                        Case(
                            When(created_at__gte=last_month_date, then=1),
                            default=0
                        )
                    ),
                    total_active_users=Count(
                        Case(
                            When(is_active=True, then=1),
                            default=0
                        )
                    ),
                    total_active_users_increased_last_month=Count(
                        Case(
                            When(
                                Q(is_active=True) & Q(created_at__gte=last_month_date),
                                then=1
                            ),
                            default=0
                        )
                    )
                )
                
                # Get all users with their organization details other than superadmin
                users_queryset = User.objects.exclude(role=superadmin_role).select_related('role')
                serializer = UserSerializer(users_queryset, many=True)
                
                return APIResponseBuilder.success(
                    message="Users fetched successfully",
                    data={
                        'users': serializer.data,
                        'total_count': stats['total_count'],
                        'total_count_increased_last_month': stats['total_count_increased_last_month'],
                        'total_active_users': stats['total_active_users'],
                        'total_active_users_increased_last_month': stats['total_active_users_increased_last_month']
                    }
                )
            
            
            # Practice managers can see users in their organizations
            if user.role.name == UserRoles.PRACTICE_MANAGER:
                last_month_date = timezone.now() - timedelta(days=30)
                stats = User.objects.filter(
                    organization_memberships__organization__in=user.get_organizations(),
                    organization_memberships__is_active=True
                ).aggregate(
                    total_count=Count('id'),
                    total_count_increased_last_month=Count(
                        Case(
                            When(created_at__gte=last_month_date, then=1),
                            default=0
                        )
                    ),
                    total_active_users=Count(
                        Case(
                            When(is_active=True, then=1),
                            default=0
                        )
                    ),
                    total_active_users_increased_last_month=Count(
                        Case(
                            When(
                                Q(is_active=True) & Q(created_at__gte=last_month_date),
                                then=1
                            ),
                            default=0
                        )
                    )
                )
                user_organizations = user.get_organizations()
                users_queryset = User.objects.filter(
                    organization_memberships__organization__in=user_organizations,
                    organization_memberships__is_active=True
                ).distinct().select_related('role').prefetch_related('organization_memberships__organization')
                serializer = UserSerializer(users_queryset, many=True)
                return APIResponseBuilder.success(
                    message="Users fetched successfully",
                    data={
                        'users': serializer.data,
                        'total_count': stats['total_count'],
                        'total_count_increased_last_month': stats['total_count_increased_last_month'],
                        'total_active_users': stats['total_active_users'],
                        'total_active_users_increased_last_month': stats['total_active_users_increased_last_month']
                    }
                )
            
            return APIResponseBuilder.error(
                message="You don't have permission to access this resource.",
                status_code=status.HTTP_403_FORBIDDEN
            )
        except Exception as e:
            return APIResponseBuilder.error(
                message=str(e),
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

"""Create a new user with any organization or with organization , if practice_manager create user it must be in their organization. Also generate a random password and send it to the user's email"""
class UserCreateView(APIView):
    """
    Create a new user
    - Superadmins: can create users in any organization and select from Users table
    - Practice managers: can create users only in their organization and only dentist role
    """
    permission_classes = [permissions.IsAuthenticated, HasRoles]
    required_roles = ['superadmin', 'practice_manager']
    
    @transaction.atomic
    def post(self, request):
        try:
            user = request.user
            data = request.data.copy()  # Make a copy to avoid modifying original request data

            # Role-based validation
            if user.role.name == UserRoles.PRACTICE_MANAGER:
                # Practice manager can only create dentist users
                if data.get('role') != UserRoles.DENTIST:
                    return APIResponseBuilder.error(
                        message="Practice managers can only create dentist accounts",
                        status_code=status.HTTP_403_FORBIDDEN
                    )
                
                # Get practice manager's primary organization
                user_membership = user.organization_memberships.filter(
                    is_active=True,
                    is_primary=True
                ).first()
                
                if not user_membership:
                    return APIResponseBuilder.error(
                        message="You are not a primary member of any organization",
                        status_code=status.HTTP_403_FORBIDDEN
                    )
                
                # Force organization to be practice manager's organization
                data['organization_uuid'] = str(user_membership.organization.uuid)
            
            elif user.role.name == UserRoles.SUPERADMIN:
                # Superadmin can create any role
                # If creating practice manager, check if organization already has a primary practice manager
                if data.get('role') == UserRoles.PRACTICE_MANAGER and data.get('organization_uuid'):
                    try:
                        organization = Organization.objects.get(uuid=data['organization_uuid'])
                        existing_primary_manager = OrganizationMember.objects.filter(
                            organization=organization,
                            user__role__name=UserRoles.PRACTICE_MANAGER,
                            is_primary=True,
                            is_active=True
                        ).first()
                        
                        if existing_primary_manager:
                            return APIResponseBuilder.error(
                                message="This organization already has a primary practice manager",
                                status_code=status.HTTP_400_BAD_REQUEST
                            )
                    except Organization.DoesNotExist:
                        return APIResponseBuilder.error(
                            message="Organization not found",
                            status_code=status.HTTP_404_NOT_FOUND
                        )

            serializer = UserCreateSerializer(data=data, context={'request': request})
            if serializer.is_valid():
                user_instance = serializer.save()
                password = serializer.get_generated_password()
                
                # send password to user's email
                send_password_to_user(user_instance, password)
                # generate otp
                otp_code, otp_record = OTPManager.create_otp(user_instance, 'email_verification', user_instance.email)
                # send otp to user's email for verification
                send_verification_email(user_instance, otp_code)
                return APIResponseBuilder.success(
                    data=serializer.data,
                    message="User created successfully"
                )
            else:
                return APIResponseBuilder.error(
                    message="Invalid data provided.",
                    errors="Invalid data provided.",
                    status_code=status.HTTP_400_BAD_REQUEST
                )
        except Exception as e:
            # Transaction will automatically rollback due to @transaction.atomic decorator
            return APIResponseBuilder.error(
                message=str(e),
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class UserDetailView(APIView):
    """Retrieve, update or delete a user"""
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated, HasRoles]
    required_roles = ['practice_manager', 'superadmin']

    def get(self, request, uuid):
        try:
            """Filter users based on role permissions"""
            user = request.user
            
            # Superadmins can access all users
            if user.role.name == UserRoles.SUPERADMIN:
                user_instance = User.objects.get(uuid=uuid)
                if not user_instance:
                    return APIResponseBuilder.error(
                        message="User not found",
                        status_code=status.HTTP_404_NOT_FOUND
                    )
                serializer = self.serializer_class(user_instance)
                return APIResponseBuilder.success(
                    message="User fetched successfully",
                    data=serializer.data
                )
            
            # Practice managers can access users in their organizations
            if user.role.name == UserRoles.PRACTICE_MANAGER:
                user_organizations = user.get_organizations()
                user_instance = User.objects.filter(
                    organization_memberships__organization__in=user_organizations,
                    organization_memberships__is_active=True,
                    uuid=uuid
                ).first()
                if not user_instance:
                    return APIResponseBuilder.error(
                        message="User not found",
                        status_code=status.HTTP_404_NOT_FOUND
                    )
                serializer = self.serializer_class(user_instance)
                return APIResponseBuilder.success(
                    message="User fetched successfully",
                    data=serializer.data
                )
            return APIResponseBuilder.error(
                message="You don't have permission to access this resource.",
                status_code=status.HTTP_403_FORBIDDEN
            )
        except Exception as e:
            return APIResponseBuilder.error(
                message=str(e),
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class UserProfileView(APIView):
    """User profile management"""
    serializer_class = UserProfileDetailSerializer
    permission_classes = [permissions.IsAuthenticated, HasRoles]
    required_roles = ['practice_manager', 'superadmin', 'dentist']
    
    def get(self, request):
        """Get user profile with detailed information"""
        try:
            serializer = self.serializer_class(request.user, context={'request': request})
            return APIResponseBuilder.success(
                message="User profile fetched successfully",
                data=serializer.data
            )
        except User.DoesNotExist:
            return APIResponseBuilder.error(
                errors='User not found',
                message="User not found",
                status_code=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            return APIResponseBuilder.error(
                errors=str(e),
                message="An error occurred while fetching user profile",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @transaction.atomic
    def put(self, request):
        """Update user profile information"""
        try:
            serializer = UserProfileUpdateSerializer(
                request.user, 
                data=request.data, 
                partial=False,
                context={'request': request}
            )
            
            if serializer.is_valid():
                updated_user = serializer.save()
                # Return updated profile using detail serializer
                response_serializer = UserProfileDetailSerializer(updated_user, context={'request': request})
                return APIResponseBuilder.success(
                    message="Profile updated successfully",
                    data=response_serializer.data
                )
            
            return APIResponseBuilder.error(
                message="Validation failed",
                errors=serializer.errors,
                status_code=status.HTTP_400_BAD_REQUEST
            )
            
        except Exception as e:
            return APIResponseBuilder.error(
                errors=str(e),
                message="An error occurred while updating profile",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @transaction.atomic
    def patch(self, request):
        """Partially update user profile information"""
        try:
            serializer = UserProfileUpdateSerializer(
                request.user, 
                data=request.data, 
                partial=True,
                context={'request': request}
            )
            
            if serializer.is_valid():
                updated_user = serializer.save()
                # Return updated profile using detail serializer
                response_serializer = UserProfileDetailSerializer(updated_user, context={'request': request})
                return APIResponseBuilder.success(
                    message="Profile updated successfully",
                    data=response_serializer.data
                )
            
            return APIResponseBuilder.error(
                message="Validation failed",
                errors=serializer.errors,
                status_code=status.HTTP_400_BAD_REQUEST
            )
            
        except Exception as e:
            return APIResponseBuilder.error(
                errors=str(e),
                message="An error occurred while updating profile",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class ChangePasswordView(APIView):
    """Change user password"""
    serializer_class = ChangePasswordSerializer
    permission_classes = [permissions.IsAuthenticated, HasRoles]
    required_roles = ['practice_manager', 'superadmin', 'dentist']

    def post(self, request):
        try:
            serializer = self.serializer_class(data=request.data, context={'request': request})
            
            if serializer.is_valid():
                user = request.user
                new_password = serializer.validated_data['new_password']
                
                user.set_password(new_password)
                user.is_system_generated_password = False
                user.save()

                # logout all devices
                SessionManager.end_other_sessions(user)

                # send password to user's email
                send_password_reset_success_email(user)
                
                return APIResponseBuilder.success(
                    message="Password changed successfully"
                )
            else:
                return APIResponseBuilder.error(
                    message="Invalid data",
                    errors="Invalid data",
                    status_code=status.HTTP_400_BAD_REQUEST
                )
        except Exception as e:
            return APIResponseBuilder.error(
                message=str(e),
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    



import math

class OrganizationListView(APIView):
    """
    List user's organizations with comprehensive details and statistics
    - Practice Manager: Organizations they belong to
    - Super Admin: All organizations with full statistics
    
    Supports pagination and filtering:
    - page: Page number (default: 1)
    - page_size: Number of items per page (default: 10)
    - name: Filter by organization name
    - organization_type: Filter by organization type
    - is_active: Filter by active status (true/false)
    - is_verified: Filter by verification status (true/false)
    - created_from: Filter by created date (YYYY-MM-DD)
    - created_to: Filter by created date (YYYY-MM-DD)
    - sort_by: Field to sort by (default: created_at)
    - sort_order: Sort order (asc/desc, default: desc)
    - search: Search by organization name , location, website, email, phone, license_number, tax_id, established_date
    """
    permission_classes = [permissions.IsAuthenticated, HasRoles]
    required_roles = ['practice_manager', 'superadmin']
    
    def get(self, request):
        try:
            user = request.user
            last_month_date = timezone.now() - timedelta(days=30)
            
            # Parse pagination parameters
            page = int(request.query_params.get('page', 1))
            page_size = int(request.query_params.get('page_size', 10))
            
            # Parse filtering parameters
            name_filter = request.query_params.get('name')
            org_type_filter = request.query_params.get('organization_type')
            is_active_filter = request.query_params.get('is_active')
            is_verified_filter = request.query_params.get('is_verified')
            created_from = request.query_params.get('created_from')
            created_to = request.query_params.get('created_to')

            # search filter
            search_filter = request.query_params.get('search')
            
            # Parse sorting parameters
            sort_by = request.query_params.get('sort_by', 'created_at')
            sort_order = request.query_params.get('sort_order', 'desc')
            sort_prefix = '-' if sort_order.lower() == 'desc' else ''
            sort_field = f"{sort_prefix}{sort_by}"
            
            if user.role.name == UserRoles.SUPERADMIN:
                # Get comprehensive statistics for all organizations
                org_stats = Organization.objects.aggregate(
                    total_organizations=Count('id'),
                    total_organizations_created_last_month=Count(
                        Case(
                            When(created_at__gte=last_month_date, then=1),
                            default=0
                        )
                    ),
                    active_organizations=Count(
                        Case(
                            When(is_active=True, then=1),
                            default=0
                        )
                    ),
                    active_organizations_created_last_month=Count(
                        Case(
                            When(
                                Q(is_active=True) & Q(created_at__gte=last_month_date),
                                then=1
                            ),
                            default=0
                        )
                    ),
                    verified_organizations=Count(
                        Case(
                            When(is_verified=True, then=1),
                            default=0
                        )
                    )
                )
                
                # Base queryset with filtering
                queryset = Organization.objects.all()
                
                # Apply filters
                if name_filter:
                    queryset = queryset.filter(name__icontains=name_filter)
                if org_type_filter:
                    queryset = queryset.filter(organization_type=org_type_filter)
                if is_active_filter is not None:
                    is_active_bool = is_active_filter.lower() == 'true'
                    queryset = queryset.filter(is_active=is_active_bool)
                if is_verified_filter is not None:
                    is_verified_bool = is_verified_filter.lower() == 'true'
                    queryset = queryset.filter(is_verified=is_verified_bool)
                if created_from:
                    queryset = queryset.filter(created_at__gte=created_from)
                if created_to:
                    queryset = queryset.filter(created_at__lte=created_to)
                if search_filter:
                    queryset = queryset.filter(
                        Q(name__icontains=search_filter) |
                        Q(email__icontains=search_filter) |
                        Q(phone__icontains=search_filter) |
                        Q(website__icontains=search_filter) |
                        Q(license_number__icontains=search_filter) |
                        Q(tax_id__icontains=search_filter)
                    )
                # Apply sorting
                queryset = queryset.order_by(sort_field)
                
                # Get total count for pagination
                total_count = queryset.count()
                total_pages = math.ceil(total_count / page_size)
                
                # Apply pagination
                start = (page - 1) * page_size
                end = start + page_size
                
                # Get all organizations with detailed member information
                organizations = queryset.prefetch_related(
                    'members', 
                    'members__user', 
                    'members__user__role'
                ).annotate(
                    total_members=Count('members', filter=Q(members__is_active=True)),
                    active_members=Count('members', filter=Q(members__is_active=True, members__status='active')),
                    pending_members=Count('members', filter=Q(members__is_active=True, members__status='pending')),
                    dentist_count=Count('members', filter=Q(members__is_active=True, members__user__role__name='dentist')),
                    practice_manager_count=Count('members', filter=Q(members__is_active=True, members__user__role__name='practice_manager')),
                    members_joined_last_month=Count('members', filter=Q(members__joined_at__gte=last_month_date))
                )[start:end]
                
                # Serialize organizations with enhanced data
                org_data = []
                for org in organizations:
                    # Get department breakdown
                    department_stats = org.members.filter(is_active=True).exclude(
                        department__isnull=True
                    ).exclude(department__exact='').values('department').annotate(
                        count=Count('id')
                    )
                    
                    # Get recent activity
                    recent_joins = org.members.filter(
                        joined_at__gte=last_month_date,
                        is_active=True
                    ).count()
                    
                    org_data.append({
                        'uuid': str(org.uuid),
                        'name': org.name,
                        'organization_type': org.organization_type,
                        'email': org.email,
                        'phone': org.phone,
                        'website': org.website,
                        'address': {
                            'line_1': org.address_line_1,
                            'line_2': org.address_line_2,
                            'city': org.city,
                            'state': org.state.name if org.state else None,
                            'postal_code': org.postal_code,
                            'country': org.country.name if org.country else None
                        },
                        'business_info': {
                            'license_number': org.license_number,
                            'tax_id': org.tax_id,
                            'established_date': org.established_date
                        },
                        'settings': {
                            'timezone': org.timezone.name if org.timezone else None,
                            'currency': org.currency.name if org.currency else None,
                            'language': org.language
                        },
                        'status': {
                            'is_active': org.is_active,
                            'is_verified': org.is_verified
                        },
                        'member_statistics': {
                            'total_members': org.total_members,
                            'active_members': org.active_members,
                            'pending_members': org.pending_members,
                            'dentist_count': org.dentist_count,
                            'practice_manager_count': org.practice_manager_count,
                            'members_joined_last_month': recent_joins,
                            'department_breakdown': list(department_stats)
                        },
                        'timestamps': {
                            'created_at': org.created_at,
                            'updated_at': org.updated_at
                        },
                        'created_by': org.created_by.full_name if org.created_by else None
                    })
                
                return APIResponseBuilder.success(
                    message="Organizations fetched successfully",
                    data={
                        'organizations': org_data,
                        'pagination': {
                            'page': page,
                            'page_size': page_size,
                            'total_items': total_count,
                            'total_pages': total_pages,
                            'has_next': page < total_pages,
                            'has_previous': page > 1
                        },
                        'statistics': {
                            'total_organizations': org_stats['total_organizations'],
                            'total_organizations_created_last_month': org_stats['total_organizations_created_last_month'],
                            'active_organizations': org_stats['active_organizations'],
                            'active_organizations_created_last_month': org_stats['active_organizations_created_last_month'],
                            'verified_organizations': org_stats['verified_organizations'],
                            'organization_types': Organization.objects.values('organization_type').annotate(
                                count=Count('id')
                            )
                        }
                    }
                )
            
            elif user.role.name == UserRoles.PRACTICE_MANAGER:
                # Get organizations where user is a member
                user_organizations = user.get_organizations()
                
                # Base queryset with filtering
                queryset = Organization.objects.filter(
                    id__in=[org.id for org in user_organizations],
                    is_active=True
                )
                
                # Apply filters
                if name_filter:
                    queryset = queryset.filter(name__icontains=name_filter)
                if org_type_filter:
                    queryset = queryset.filter(organization_type=org_type_filter)
                if is_verified_filter is not None:
                    is_verified_bool = is_verified_filter.lower() == 'true'
                    queryset = queryset.filter(is_verified=is_verified_bool)
                if created_from:
                    queryset = queryset.filter(created_at__gte=created_from)
                if created_to:
                    queryset = queryset.filter(created_at__lte=created_to)
                if search_filter:
                    queryset = queryset.filter(
                        Q(name__icontains=search_filter) |
                        Q(email__icontains=search_filter) |
                        Q(phone__icontains=search_filter) |
                        Q(website__icontains=search_filter) |
                        Q(license_number__icontains=search_filter) |
                        Q(tax_id__icontains=search_filter)
                    )
                # Apply sorting
                queryset = queryset.order_by(sort_field)
                
                # Get total count for pagination
                total_count = queryset.count()
                total_pages = math.ceil(total_count / page_size)
                
                # Apply pagination
                start = (page - 1) * page_size
                end = start + page_size
                
                # Get detailed organization data
                organizations = queryset.prefetch_related(
                    'members', 
                    'members__user', 
                    'members__user__role'
                ).annotate(
                    total_members=Count('members', filter=Q(members__is_active=True)),
                    active_members=Count('members', filter=Q(members__is_active=True, members__status='active')),
                    pending_members=Count('members', filter=Q(members__is_active=True, members__status='pending')),
                    dentist_count=Count('members', filter=Q(members__is_active=True, members__user__role__name='dentist')),
                    practice_manager_count=Count('members', filter=Q(members__is_active=True, members__user__role__name='practice_manager')),
                    members_joined_last_month=Count('members', filter=Q(members__joined_at__gte=last_month_date))
                )[start:end]
                
                # Serialize organizations with enhanced data
                org_data = []
                for org in organizations:
                    # Get user's role in this organization
                    user_membership = OrganizationMember.objects.filter(
                        user=user,
                        organization=org,
                        is_active=True
                    ).first()
                    
                    # Get department breakdown
                    department_stats = org.members.filter(is_active=True).exclude(
                        department__isnull=True
                    ).exclude(department__exact='').values('department').annotate(
                        count=Count('id')
                    )
                    
                    # Get recent activity
                    recent_joins = org.members.filter(
                        joined_at__gte=last_month_date,
                        is_active=True
                    ).count()
                    
                    org_data.append({
                        'uuid': str(org.uuid),
                        'name': org.name,
                        'organization_type': org.organization_type,
                        'email': org.email,
                        'phone': org.phone,
                        'website': org.website,
                        'address': {
                            'line_1': org.address_line_1,
                            'line_2': org.address_line_2,
                            'city': org.city,
                            'state': org.state.name if org.state else None,
                            'postal_code': org.postal_code,
                            'country': org.country.name if org.country else None
                        },
                        'business_info': {
                            'license_number': org.license_number,
                            'tax_id': org.tax_id,
                            'established_date': org.established_date
                        },
                        'settings': {
                            'timezone': org.timezone.name if org.timezone else None,
                            'currency': org.currency.name if org.currency else None,
                            'language': org.language
                        },
                        'status': {
                            'is_active': org.is_active,
                            'is_verified': org.is_verified
                        },
                        'user_membership': {
                            'is_primary': user_membership.is_primary if user_membership else False,
                            'status': user_membership.status if user_membership else None,
                            'department': user_membership.department if user_membership else None,
                            'job_title': user_membership.job_title if user_membership else None,
                            'employee_id': user_membership.employee_id if user_membership else None,
                            'joined_at': user_membership.joined_at if user_membership else None
                        },
                        'member_statistics': {
                            'total_members': org.total_members,
                            'active_members': org.active_members,
                            'pending_members': org.pending_members,
                            'dentist_count': org.dentist_count,
                            'practice_manager_count': org.practice_manager_count,
                            'members_joined_last_month': recent_joins,
                            'department_breakdown': list(department_stats)
                        },
                        'timestamps': {
                            'created_at': org.created_at,
                            'updated_at': org.updated_at
                        },
                        'created_by': org.created_by.full_name if org.created_by else None
                    })
                
                return APIResponseBuilder.success(
                    message="Organizations fetched successfully",
                    data={
                        'organizations': org_data,
                        'pagination': {
                            'page': page,
                            'page_size': page_size,
                            'total_items': total_count,
                            'total_pages': total_pages,
                            'has_next': page < total_pages,
                            'has_previous': page > 1
                        }
                    }
                )
            
            return APIResponseBuilder.error(
                message="You don't have permission to access this resource.",
                status_code=status.HTTP_403_FORBIDDEN
            )
            
        except Exception as e:
            return APIResponseBuilder.error(
                message=str(e),
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class OrganizationCreateView(APIView):
    """
    Create an organization
    """
    serializer_class = OrganizationSerializer
    permission_classes = [permissions.IsAuthenticated, HasRoles]
    required_roles = ['practice_manager', 'superadmin']

    @transaction.atomic
    def post(self, request):
        try:
            serializer = self.serializer_class(data=request.data, context={'request': request})
            if serializer.is_valid():
                organization = serializer.save()
                return APIResponseBuilder.success(
                    data=serializer.data,
                    message="Organization created successfully"
                )
            return APIResponseBuilder.error(
                message="Invalid data", 
                errors=serializer.errors,
                status_code=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            return APIResponseBuilder.error(
                message=str(e),
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    


class OrganizationDetailView(APIView):
    """
    Retrieve, update or delete an organization
    """
    serializer_class = OrganizationSerializer
    permission_classes = [permissions.IsAuthenticated, HasRoles]
    required_roles = ['practice_manager', 'superadmin']
    
    def get(self, request, uuid):
        try:
            """Get organization details"""
            organization = get_organization_for_user(request.user, uuid)
            if not organization:
                return APIResponseBuilder.error(
                    message="Organization not found",
                    status_code=status.HTTP_404_NOT_FOUND
                )
            
            # Serialize organization data
            serializer = self.serializer_class(organization)
            return APIResponseBuilder.success(
                data=serializer.data,
                message="Organization details fetched successfully"
            )
        except Exception as e:
            return APIResponseBuilder.error(
                message=str(e),
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @transaction.atomic
    def put(self, request, uuid):
        try:
            """Update organization details"""
            organization = get_organization_for_user(request.user, uuid)
            if not organization:
                return APIResponseBuilder.error(
                    message="Organization not found",
                    status_code=status.HTTP_404_NOT_FOUND
                )
            
            # Permission check for practice manager
            if request.user.role.name == UserRoles.PRACTICE_MANAGER:
                user_membership = OrganizationMember.objects.filter(
                    user=request.user,
                    organization=organization,
                    is_active=True
                ).first()
                
                if not user_membership or not user_membership.can_update_organization():
                    return APIResponseBuilder.error(
                        message="You don't have permission to update this organization.",
                        status_code=status.HTTP_403_FORBIDDEN
                    )
            
            # Update organization
            serializer = self.serializer_class(
                organization, 
                data=request.data, 
                context={'request': request},
                partial=True
            )
            
            if serializer.is_valid():
                # Set updated_by field
                serializer.validated_data['updated_by'] = request.user
                updated_organization = serializer.save()
                
                return APIResponseBuilder.success(
                    data=serializer.data,
                    message="Organization updated successfully"
                )
            
            return APIResponseBuilder.error(
                message="Invalid data",
                errors="Invalid data",
                status_code=status.HTTP_400_BAD_REQUEST
            )
            
        except Exception as e:  
            return APIResponseBuilder.error(
                message=str(e),
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @transaction.atomic
    def delete(self, request, uuid):
        try:
            """Soft delete organization (deactivate)"""
            organization = get_organization_for_user(request.user, uuid)
            if not organization:
                return APIResponseBuilder.error(
                    message="Organization not found",
                    status_code=status.HTTP_404_NOT_FOUND
                )
            
            # Permission check for practice manager
            if request.user.role.name == UserRoles.PRACTICE_MANAGER:
                user_membership = OrganizationMember.objects.filter(
                    user=request.user,
                    organization=organization,
                    is_active=True
                ).first()
                
                if not user_membership or not user_membership.can_delete_organization():
                    return APIResponseBuilder.error(
                        message="You don't have permission to delete this organization.",
                        status_code=status.HTTP_403_FORBIDDEN
                    )
            
            # Soft delete - deactivate organization and its members
            organization.is_active = False
            organization.updated_by = request.user
            organization.save()
            
            # Deactivate all organization members
            OrganizationMember.objects.filter(
                organization=organization,
                is_active=True
            ).update(
                is_active=False,
                end_date=timezone.now().date()
            )
            
            return APIResponseBuilder.success(
                message="Organization deleted successfully"
            )
            
        except Exception as e:
            return APIResponseBuilder.error(
                message=str(e),
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class OrganizationMembersView(APIView):
    """
    List members of an organization
    - Practice managers: view members of their primary organization only
    - Superadmins: view members of any organization (requires organization_uuid query param)
    """
    serializer_class = OrganizationMemberSerializer
    permission_classes = [permissions.IsAuthenticated, HasRoles]
    required_roles = ['practice_manager', 'superadmin']
    
    def get(self, request):
        try:
            user = request.user
            organization_uuid = request.query_params.get('organization_uuid')
            
            # Superadmin logic
            if user.role.name == UserRoles.SUPERADMIN:
                if organization_uuid:
                    # Superadmin can view any organization's members
                    try:
                        organization = Organization.objects.get(uuid=organization_uuid)
                    except Organization.DoesNotExist:
                        return APIResponseBuilder.error(
                            message="Organization not found",
                            status_code=status.HTTP_404_NOT_FOUND
                        )
                else:
                    return APIResponseBuilder.error(
                        message="organization_uuid query parameter is required for superadmin",
                        status_code=status.HTTP_400_BAD_REQUEST
                    )
            
            # Practice manager logic
            elif user.role.name == UserRoles.PRACTICE_MANAGER:
                # Get practice manager's primary organization
                user_membership = user.organization_memberships.filter(
                    is_active=True,
                    is_primary=True
                ).first()
                
                if not user_membership:
                    return APIResponseBuilder.error(
                        message="You are not a primary member of any organization",
                        status_code=status.HTTP_403_FORBIDDEN
                    )
                
                organization = user_membership.organization
            
            else:
                return APIResponseBuilder.error(
                    message="You don't have permission to view organization members",
                    status_code=status.HTTP_403_FORBIDDEN
                )
            
            # Get organization members
            members = OrganizationMember.objects.filter(
                organization=organization,
                is_active=True
            ).select_related('user', 'organization', 'invited_by')
            
            serializer = self.serializer_class(members, many=True)
            return APIResponseBuilder.success(
                data=serializer.data,
                message="Organization members fetched successfully"
            )
            
        except Exception as e:
            return APIResponseBuilder.error(
                message=str(e),
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class RemoveOrganizationMemberView(APIView):
    """
    Remove a member from the organization
    - Superadmins: can deactivate any organization member by organization uuid and member uuid after validation
    - Practice managers: can remove member from specified organization or their primary organization
    """
    permission_classes = [permissions.IsAuthenticated, HasRoles]
    required_roles = ['practice_manager', 'superadmin']

    @transaction.atomic
    def delete(self, request, member_uuid):
        try:
            user = request.user
            organization_uuid = request.query_params.get('organization_uuid')
            organization = None
            
            # Handle organization selection based on user role
            if user.role.name == UserRoles.SUPERADMIN:
                # Superadmin must provide organization_uuid
                if not organization_uuid:
                    return APIResponseBuilder.error(
                        message="organization_uuid query parameter is required for superadmin",
                        status_code=status.HTTP_400_BAD_REQUEST
                    )
                
                try:
                    organization = Organization.objects.get(uuid=organization_uuid)
                except Organization.DoesNotExist:
                    return APIResponseBuilder.error(
                        message="Organization not found",
                        status_code=status.HTTP_404_NOT_FOUND
                    )
            
            elif user.role.name == UserRoles.PRACTICE_MANAGER:
                # Practice manager: use organization_uuid if provided, otherwise use primary organization
                if organization_uuid:
                    try:
                        organization = Organization.objects.get(uuid=organization_uuid)
                    except Organization.DoesNotExist:
                        return APIResponseBuilder.error(
                            message="Organization not found",
                            status_code=status.HTTP_404_NOT_FOUND
                        )
                    
                    # Check if practice manager has access to this organization
                    user_membership = user.organization_memberships.filter(
                        organization=organization,
                        is_active=True,
                        is_primary=True
                    ).first()
                    
                    if not user_membership:
                        return APIResponseBuilder.error(
                            message="You can only remove members from your primary organization",
                            status_code=status.HTTP_403_FORBIDDEN
                        )
                else:
                    # Use practice manager's primary organization
                    user_membership = user.organization_memberships.filter(
                        is_active=True,
                        is_primary=True
                    ).first()
                    
                    if not user_membership:
                        return APIResponseBuilder.error(
                            message="You are not a primary member of any organization",
                            status_code=status.HTTP_403_FORBIDDEN
                        )
                    
                    organization = user_membership.organization
            
            else:
                return APIResponseBuilder.error(
                    message="You don't have permission to remove members",
                    status_code=status.HTTP_403_FORBIDDEN
                )
            
            # Get member to remove
            try:
                member = OrganizationMember.objects.get(uuid=member_uuid, organization=organization)
            except OrganizationMember.DoesNotExist:
                return APIResponseBuilder.error(
                    message="Member not found in the specified organization",
                    status_code=status.HTTP_404_NOT_FOUND
                )
            
            # Prevent non-superadmins from removing superadmins
            if member.user.role.name == UserRoles.SUPERADMIN and user.role.name != UserRoles.SUPERADMIN:
                return APIResponseBuilder.error(
                    message="Only superadmins can remove other superadmins",
                    status_code=status.HTTP_403_FORBIDDEN
                )
            
            # Soft delete - deactivate the membership
            member.is_active = False
            member.end_date = timezone.now().date()
            member.save()
            
            return APIResponseBuilder.success(
                message="Member removed from organization successfully"
            )

        except Exception as e:
            return APIResponseBuilder.error(
                message=str(e),
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
