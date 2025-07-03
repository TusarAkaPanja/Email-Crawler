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
    UserProfileSerializer, ChangePasswordSerializer,
    OrganizationSerializer, OrganizationListSerializer,
    OrganizationMemberSerializer, InviteUserSerializer,
    UpdateMemberRoleSerializer, CreateDentistSerializer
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
    """Create a new user - Admin and Manager only"""
    permission_classes = [permissions.IsAuthenticated, HasRoles]
    required_roles = ['superadmin']
    
    @transaction.atomic
    def post(self, request):
        try:
            user = request.user
            data = request.data.copy()  # Make a copy to avoid modifying original request data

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
                    errors=serializer.errors,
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
    serializer_class = UserProfileSerializer
    permission_classes = [permissions.IsAuthenticated, HasRoles]
    required_roles = ['practice_manager', 'superadmin', 'dentist']
    
    def get(self, request):
        try:
            serializer = self.serializer_class(request.user)
            return APIResponseBuilder.success(
                message="User profile fetched successfully",
                data=serializer.data
            )
        except User.DoesNotExist:
            return APIResponseBuilder.error(
                errors={'error': 'User not found'},
                message="User not found",
                status_code=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            return APIResponseBuilder.error(
                errors={'error': str(e)},
                message="An error occurred while fetching user profile",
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
                    errors=serializer.errors,
                    status_code=status.HTTP_400_BAD_REQUEST
                )
        except Exception as e:
            return APIResponseBuilder.error(
                message=str(e),
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    



class OrganizationListView(APIView):
    """
    List user's organizations - Practice Manager and Super Admin (All Organizations) only
    """
    permission_classes = [permissions.IsAuthenticated, HasRoles]
    required_roles = ['practice_manager', 'superadmin']
    
    def get(self, request):
        try:
            user = request.user
            if user.role.name == UserRoles.PRACTICE_MANAGER:
                return APIResponseBuilder.success(
                    data=Organization.objects.filter(
                        members__user=user,
                        members__is_active=True
                    )
                )
            elif user.role.name == UserRoles.SUPERADMIN:
                return APIResponseBuilder.success(
                    data=Organization.objects.all()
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

    def post(self, request):
        try:
            serializer = self.serializer_class(data=request.data)
            if serializer.is_valid():
                serializer.validated_data['created_by'] = request.user
                serializer.validated_data['updated_by'] = request.user
                serializer.save()
                return APIResponseBuilder.success(data=serializer.data)
            return APIResponseBuilder.error(message="Invalid data", errors=serializer.errors)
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
            """Only allow access to organizations where user is a member"""
            organization = get_organization_for_user(request.user, uuid)
            if not organization:
                return APIResponseBuilder.error(
                    message="Organization not found",
                    status_code=status.HTTP_404_NOT_FOUND
                )
            return APIResponseBuilder.success(
                data=organization
            )
        except Exception as e:
            return APIResponseBuilder.error(
                message=str(e),
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def put(self, request, uuid):
        try:
            organization = get_organization_for_user(request.user, uuid)
            if not organization:
                return APIResponseBuilder.error(
                    message="Organization not found",
                    status_code=status.HTTP_404_NOT_FOUND
                )
            # if user is practice manager, check if they are a member of the organization
            if self.request.user.role.name == UserRoles.PRACTICE_MANAGER:
                user_membership = OrganizationMember.objects.filter(
                    user=request.user,
                    organization=organization,
                    is_active=True
                ).first()
                
                if not user_membership or not user_membership.can_update_organization():
                    raise permissions.PermissionDenied("You don't have permission to update this organization.")
            
            serializer = self.serializer_class(organization, data=request.data)
            if serializer.is_valid():
                serializer.save()
                return APIResponseBuilder.success(
                    data=serializer.data,
                    message="Organization updated successfully" 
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

    def delete(self, request, uuid):
        try:
            """Only allow superadmins to delete organization"""
            organization = get_organization_for_user(request.user, uuid)
            if not organization:
                return APIResponseBuilder.error(
                    message="Organization not found",
                    status_code=status.HTTP_404_NOT_FOUND
                )
            # if user is practice manager, check if they are a member of the organization
            if self.request.user.role.name == UserRoles.PRACTICE_MANAGER:
                user_membership = OrganizationMember.objects.filter(
                    user=request.user,
                    organization=organization,
                    is_active=True
                ).first()
                
                if not user_membership or not user_membership.can_delete_organization():
                    raise permissions.PermissionDenied("Only superadmins can delete organizations.")
            
            # Soft delete - deactivate instead of hard delete
            organization.is_active = False
            organization.save()
            return APIResponseBuilder.success(
                data={'message': 'Organization deleted successfully'},
                status_code=status.HTTP_204_NO_CONTENT
            )
        except Exception as e:
            return APIResponseBuilder.error(
                message=str(e),
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class OrganizationMembersView(APIView):
    """
    List members of an organization
    """
    serializer_class = OrganizationMemberSerializer
    permission_classes = [permissions.IsAuthenticated, HasRoles]
    required_roles = ['practice_manager', 'superadmin']
    
    def get(self, request, uuid):
        try:
            organization = get_organization_for_user(request.user, uuid)
            if not organization:
                return APIResponseBuilder.error(
                    message="Organization not found",
                    status_code=status.HTTP_404_NOT_FOUND
                )
            return APIResponseBuilder.success(
                data=OrganizationMember.objects.filter(
                    organization=organization,
                    is_active=True
                ).select_related('user', 'organization', 'invited_by')
            )
        except Exception as e:
            return APIResponseBuilder.error(
                message=str(e),
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class InviteUserToOrganizationView(APIView):
    """
    Invite a user to join an organization
    """
    serializer_class = InviteUserSerializer
    permission_classes = [permissions.IsAuthenticated, HasRoles]
    required_roles = ['practice_manager', 'superadmin']

    def post(self, request, uuid):
        try:
            organization = get_organization_for_user(request.user, uuid)
            if not organization:
                return APIResponseBuilder.error(
                    message="Organization not found",
                    status_code=status.HTTP_404_NOT_FOUND
                )
            # if user is practice manager, check if they can invite users
            if self.request.user.role.name == UserRoles.PRACTICE_MANAGER:
                user_membership = OrganizationMember.objects.filter(
                    user=request.user,
                    organization=organization,
                    is_active=True
                ).first()
                if not user_membership or not user_membership.can_invite_users():
                    raise permissions.PermissionDenied("You don't have permission to invite users to this organization.")
            
            serializer = self.serializer_class(data=request.data, context={'organization_id': uuid})
            if serializer.is_valid():
                email = serializer.validated_data['email']
                user = User.objects.filter(email=email).first()
                if not user:
                    return APIResponseBuilder.error(
                        message="User with this email does not exist. They need to register first.",
                        status_code=status.HTTP_404_NOT_FOUND
                    )
                
                # Create organization membership
                membership = OrganizationMember.objects.create(
                    user=user,
                    organization=organization,
                    department=serializer.validated_data.get('department', ''),
                    job_title=serializer.validated_data.get('job_title', ''),
                    employee_id=serializer.validated_data.get('employee_id', ''),
                    status='pending',
                    invited_by=request.user
                )
                return APIResponseBuilder.success(
                    data={
                        'message': 'User invited successfully',
                        'membership': OrganizationMemberSerializer(membership).data
                    },
                    status_code=status.HTTP_201_CREATED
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


class AcceptOrganizationInvitationView(APIView):
    """
    Accept an organization invitation
    """
    permission_classes = [permissions.IsAuthenticated, HasRoles]
    required_roles = ['practice_manager', 'dentist']

    def post(self, request, uuid):
        try:
            organization = get_organization_for_user(request.user, uuid)
            if not organization:
                return APIResponseBuilder.error(
                    message="Organization not found",
                    status_code=status.HTTP_404_NOT_FOUND
                )
            membership = OrganizationMember.objects.filter(
                user=request.user,
                organization=organization,
                status='pending'
            ).first()
            if not membership:
                return APIResponseBuilder.error(
                    message="You don't have a pending invitation to this organization.",    
                    status_code=status.HTTP_404_NOT_FOUND
                )
            
            membership.activate_membership()
            
            return APIResponseBuilder.success(
                data={
                    'message': 'Organization invitation accepted successfully',
                    'membership': OrganizationMemberSerializer(membership).data
                }
            )
        except Exception as e:
            return APIResponseBuilder.error(
                message=str(e),
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        

class CreateDentistAccountView(APIView):
    """
    Allow practice managers and superadmins to create dentist accounts
    """
    serializer_class = CreateDentistSerializer
    permission_classes = [permissions.IsAuthenticated, HasRoles]
    required_roles = ['practice_manager', 'superadmin']
    
    def post(self, request):
        try:
            serializer = CreateDentistSerializer(data=request.data, context={'request': request})
            if serializer.is_valid():
                user = serializer.save()
                return APIResponseBuilder.success(
                    data=serializer.data,
                    message="Dentist account created successfully"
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


class UpdateMemberRoleView(APIView):
    """
    Update a member's details in the organization
    """
    serializer_class = UpdateMemberRoleSerializer
    permission_classes = [permissions.IsAuthenticated, HasRoles]
    required_roles = ['practice_manager', 'superadmin']
    
    def put(self, request, uuid, member_uuid):
        try:
            organization = get_organization_for_user(request.user, uuid)
            if not organization:
                return APIResponseBuilder.error(
                    message="Organization not found",
                    status_code=status.HTTP_404_NOT_FOUND
                )
            
            # Check if user has permission to update member details
            user_membership = OrganizationMember.objects.filter(
                user=request.user,
                organization=organization,
                is_active=True
            ).first()
            
            if not user_membership or not user_membership.can_manage_members():
                return APIResponseBuilder.error(
                    message="You don't have permission to update member details.",
                    status_code=status.HTTP_403_FORBIDDEN
                )
            
            member = OrganizationMember.objects.get(uuid=member_uuid, organization=organization)    
            # check if user is the member of the organization
            if member.user != request.user:
                return APIResponseBuilder.error(
                    message="You don't have permission to update this member's details.",
                    status_code=status.HTTP_403_FORBIDDEN
                )
            
            serializer = self.serializer_class(member, data=request.data)
            
            if serializer.is_valid():
                serializer.save()
                return APIResponseBuilder.success(data=serializer.data)
            
            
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


class RemoveOrganizationMemberView(APIView):
    """
    Remove a member from the organization
    """
    permission_classes = [permissions.IsAuthenticated, HasRoles]
    required_roles = ['practice_manager', 'superadmin']

    def delete(self, request, uuid, member_uuid):
        try:
            organization = get_organization_for_user(request.user, uuid)
            if not organization:
                return APIResponseBuilder.error(
                    message="Organization not found",
                    status_code=status.HTTP_404_NOT_FOUND
                )
            member = OrganizationMember.objects.get(uuid=member_uuid, organization=organization)
    
            # Check if user has permission to remove members
            user_membership = OrganizationMember.objects.filter(
                user=request.user,
                organization=organization,
                is_active=True
            ).first()
    
            if not user_membership:
                return APIResponseBuilder.error(
                    message="You are not a member of this organization.",
                    status_code=status.HTTP_403_FORBIDDEN
                )
            
            # Users can remove themselves
            if member.user == request.user:
                member.is_active = False
                member.end_date = timezone.now().date()
                member.save()
                
                return APIResponseBuilder.success(
                    data={'message': 'You have left the organization successfully'}
                )
            
            # Check permission for removing others
            if not user_membership.can_manage_members():
                return APIResponseBuilder.error(
                    message="You don't have permission to remove members.",
                    status_code=status.HTTP_403_FORBIDDEN
                )
            
            # Prevent non-superadmins from removing superadmins
            if member.user.role.name == UserRoles.SUPERADMIN and user_membership.user.role.name != UserRoles.SUPERADMIN:
                return APIResponseBuilder.error(
                    message="Only superadmins can remove other superadmins.",
                    status_code=status.HTTP_403_FORBIDDEN
                )
            
            # Soft delete - deactivate the membership
            member.is_active = False
            member.end_date = timezone.now().date()
            member.save()
            
            return APIResponseBuilder.success(
                data={'message': 'Member removed from organization successfully'}
            )

        except OrganizationMember.DoesNotExist:
            return APIResponseBuilder.error(
                message="Member not found",
                status_code=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            return APIResponseBuilder.error(
                message=str(e),
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class SetPrimaryOrganizationView(APIView):
    """
    Set an organization as the user's primary organization
    """
    permission_classes = [permissions.IsAuthenticated, HasRoles]
    required_roles = ['practice_manager', 'superadmin']

    def post(self, request, uuid):
        try:
            organization = get_organization_for_user(request.user, uuid)
            if not organization:
                return APIResponseBuilder.error(
                    message="Organization not found",
                    status_code=status.HTTP_404_NOT_FOUND
                )
            membership = OrganizationMember.objects.filter(
                user=request.user,
                organization=organization,
                is_active=True
            ).first()
            if not membership:
                return APIResponseBuilder.error(
                    message="You are not a member of this organization.",
                    status_code=status.HTTP_403_FORBIDDEN
                )
            membership.set_as_primary()
            return APIResponseBuilder.success(
                data={
                    'message': 'Primary organization updated successfully',
                    'organization': OrganizationListSerializer(
                        membership.organization,
                        context={'request': request}
                    ).data
                }
            )
        except Exception as e:
            return APIResponseBuilder.error(
                message=str(e),
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )