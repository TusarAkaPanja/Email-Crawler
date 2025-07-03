from rest_framework import serializers
from django.contrib.auth.password_validation import validate_password
from .models import User, UserRoles, Organization, OrganizationMember
from django.utils import timezone
from utils.crypto_utils import PasswordCrypto
from django.core.exceptions import ValidationError


class UserSerializer(serializers.ModelSerializer):
    """Serializer for User model"""
    role = serializers.SerializerMethodField()
    organization_details = serializers.SerializerMethodField()
    def get_role(self, obj):
        return {
            'name': obj.role.name,
            'display_name': obj.role.display_name,
            'description': obj.role.description
        }
    
    def get_organization_details(self, obj):
        return obj.organization_memberships.filter(is_active=True).first()
    
    class Meta:
        model = User
        fields = ['uuid', 'email', 'first_name', 'last_name', 'role', 'organization_details',
                 'is_active', 'is_email_verified', 'created_at', 'updated_at', 'is_system_generated_password']
        read_only_fields = ['uuid', 'created_at', 'updated_at', 'is_email_verified', 'role', 'organization_details']

"""Create a new user with any organization or with organization , if practice_manager create user it must be in their organization. Also generate a random password and send it to the user's email"""



class UserCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating new users"""
    email = serializers.EmailField(required=True)
    first_name = serializers.CharField(required=True)
    last_name = serializers.CharField(required=True)
    role = serializers.CharField(required=True)
    organization_uuid = serializers.UUIDField(required=False)
    organization_name = serializers.CharField(required=False)
    department = serializers.CharField(required=False)
    job_title = serializers.CharField(required=False)
    employee_id = serializers.CharField(required=False)
    
    class Meta:
        model = User
        fields = ['email', 'first_name', 'last_name', 'role', 
                 'organization_uuid', 'organization_name', 'department', 'job_title', 'employee_id']
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.generated_password = None
    
    def validate_email(self, value):
        """Check if email is unique"""
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError("User with this email already exists.")
        return value
    
    def validate_role(self, value):
        """Validate role assignment permissions"""
        user = self.context['request'].user
        
        # Check if role exists
        if not UserRoles.objects.filter(name=value).exists():
            raise serializers.ValidationError("Invalid role specified.")
        
        # Practice managers can only create dentist and practice_manager roles
        if user.role.name == UserRoles.PRACTICE_MANAGER:
            allowed_roles = [UserRoles.DENTIST, UserRoles.PRACTICE_MANAGER]
            if value not in allowed_roles:
                raise serializers.ValidationError(
                    "Practice managers can only create dentist and practice manager accounts."
                )
        
        return value
    
    def validate(self, attrs):
        user = self.context['request'].user
        
        # Practice managers must have organization membership
        if user.role.name == UserRoles.PRACTICE_MANAGER:
            if not user.organization_memberships.filter(is_active=True).exists():
                raise serializers.ValidationError("You are not a member of any organization.")
            
            # Organization UUID is required for practice managers
            if not attrs.get('organization_uuid'):
                raise serializers.ValidationError("Organization is required for practice managers.")
        
        return attrs
    
    def create(self, validated_data):
        # Get or create the role object
        role_name = validated_data.pop('role')
        role = UserRoles.objects.get(name=role_name)
        
        # Create user with random password
        user, password = User.objects.create_user_with_random_password(
            email=validated_data['email'],
            first_name=validated_data['first_name'],
            last_name=validated_data['last_name'],
            role=role,
            created_by=self.context['request'].user
        )
        
        # Store password for later access
        self.generated_password = password
        
        # Create organization membership if organization is provided
        if validated_data.get('organization_uuid'):
            try:
                organization = Organization.objects.get(uuid=validated_data['organization_uuid'])
                OrganizationMember.objects.create(
                    user=user,
                    organization=organization,
                    department=validated_data.get('department', ''),
                    job_title=validated_data.get('job_title', ''),
                    employee_id=validated_data.get('employee_id', ''),
                    status='active',
                    is_primary=True,
                    invited_by=self.context['request'].user,
                    joined_at=timezone.now()
                )
            except Organization.DoesNotExist:
                # Clean up the user if organization doesn't exist
                user.delete()
                raise serializers.ValidationError("Organization not found.")
        
        return user
    
    def get_generated_password(self):
        """Get the generated password after user creation"""
        return self.generated_password


class UserUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating user information"""
    
    class Meta:
        model = User
        fields = ['first_name', 'last_name']


class UserProfileSerializer(serializers.ModelSerializer):
    """Serializer for user profile information with organization details"""
    role = serializers.SerializerMethodField()
    organization_details = serializers.SerializerMethodField()

    def get_role(self, obj):
        return {
            'name': obj.role.name,
            'display_name': obj.role.display_name,
            'description': obj.role.description
        }

    def get_organization_details(self, obj):
        """Get organization details for the user if not superadmin"""
        # Superadmin users don't belong to specific organizations
        if obj.role.name == 'superadmin':
            return None
            
        organization_membership = obj.organization_memberships.filter(is_active=True).first()
        if organization_membership:
            return {
                'uuid': str(organization_membership.organization.uuid),
                'name': organization_membership.organization.name,
                'type': organization_membership.organization.organization_type,
                'email': organization_membership.organization.email,
                'phone': organization_membership.organization.phone,
                'website': organization_membership.organization.website,
                'address_line_1': organization_membership.organization.address_line_1,
                'address_line_2': organization_membership.organization.address_line_2,
                'city': organization_membership.organization.city,
                'state': organization_membership.organization.state,
                'postal_code': organization_membership.organization.postal_code,
                'country': organization_membership.organization.country,
                'license_number': organization_membership.organization.license_number,
                'tax_id': organization_membership.organization.tax_id,
                'established_date': organization_membership.organization.established_date,
                'timezone': organization_membership.organization.timezone,
                'currency': organization_membership.organization.currency,
                'language': organization_membership.organization.language,
                'is_active': organization_membership.organization.is_active,
                'is_verified': organization_membership.organization.is_verified,
                'status': organization_membership.status,
                'is_primary': organization_membership.is_primary,
                'employee_id': organization_membership.employee_id,
                'department': organization_membership.department,
                'job_title': organization_membership.job_title,
                'start_date': organization_membership.start_date,
                'joined_at': organization_membership.joined_at,
            }
        return None

    class Meta:
        model = User
        fields = ['uuid', 'email', 'first_name', 'last_name', 'role', 
                 'organization_details', 'is_active', 'is_email_verified', 'created_at', 'updated_at', 'is_system_generated_password']
        read_only_fields = ['uuid', 'created_at', 'updated_at', 'is_email_verified']


class ChangePasswordSerializer(serializers.Serializer):
    """Serializer for changing password"""
    old_password = serializers.CharField(required=True, write_only=True)
    new_password = serializers.CharField(required=True, write_only=True)
    
    def validate(self, attrs):
        user = self.context['request'].user
        
        # Always validate old password first
        if not user.check_password(attrs['old_password']):
            raise serializers.ValidationError("Old password is incorrect.")
        
        # Handle new password validation
        new_password = attrs['new_password']
        
        # Try to decrypt the new password (for encrypted passwords from frontend)
        try:
            decrypted_password = PasswordCrypto.decrypt_password(new_password)
            # Validate password strength
            validate_password(decrypted_password)
        except Exception:
            # If decryption fails, treat as plain text password
            # Check if it's a plain text password (not encrypted)
            if ":" not in new_password and len(new_password) < 100:
                validate_password(new_password)
            else:
                raise serializers.ValidationError("Invalid password format or weak password.")
        
        return attrs


class OrganizationSerializer(serializers.ModelSerializer):
    """
    Serializer for Organization model
    """
    member_count = serializers.SerializerMethodField()
    created_by_name = serializers.CharField(source='created_by.full_name', read_only=True)
    
    class Meta:
        model = Organization
        fields = [
            'id', 'uuid', 'name', 'slug', 'organization_type', 
            'email', 'phone', 'website',
            'address_line_1', 'address_line_2', 'city', 'state', 
            'postal_code', 'country',
            'license_number', 'tax_id', 'established_date',
            'timezone', 'currency', 'language',
            'is_active', 'is_verified',
            'created_at', 'updated_at', 'created_by_name', 'member_count'
        ]
        read_only_fields = ['id', 'uuid', 'slug', 'created_at', 'updated_at', 'created_by_name', 'member_count']
    
    def get_member_count(self, obj):
        """Get the number of active members in the organization"""
        return obj.members.filter(is_active=True).count()
    
    def create(self, validated_data):
        """Create organization and add creator as owner"""
        user = self.context['request'].user
        organization = Organization.objects.create(
            created_by=user,
            **validated_data
        )
        
        # Add creator as owner of the organization
        OrganizationMember.objects.create(
            user=user,
            organization=organization,
            member_role='owner',
            status='active',
            is_primary=True,
            joined_at=timezone.now()
        )
        
        return organization


class OrganizationMemberSerializer(serializers.ModelSerializer):
    """
    Serializer for OrganizationMember model
    """
    user_name = serializers.CharField(source='user.full_name', read_only=True)
    user_email = serializers.CharField(source='user.email', read_only=True)
    user_role = serializers.CharField(source='user.role.name', read_only=True)
    organization_name = serializers.CharField(source='organization.name', read_only=True)
    invited_by_name = serializers.CharField(source='invited_by.full_name', read_only=True)
    
    class Meta:
        model = OrganizationMember
        fields = [
            'id', 'uuid', 'user', 'organization', 
            'status', 'is_primary', 'is_active',
            'employee_id', 'department', 'job_title',
            'start_date', 'end_date',
            'invited_at', 'joined_at',
            'user_name', 'user_email', 'user_role', 'organization_name', 'invited_by_name'
        ]
        read_only_fields = [
            'id', 'uuid', 'invited_at', 'joined_at',
            'user_name', 'user_email', 'user_role', 'organization_name', 'invited_by_name'
        ]


class InviteUserSerializer(serializers.Serializer):
    """
    Serializer for inviting users to organization
    """
    email = serializers.EmailField(required=True)
    department = serializers.CharField(max_length=100, required=False)
    job_title = serializers.CharField(max_length=100, required=False)
    employee_id = serializers.CharField(max_length=50, required=False)
    
    def validate_email(self, value):
        """Check if user already exists in the organization"""
        organization_id = self.context.get('organization_id')
        if organization_id:
            if OrganizationMember.objects.filter(
                user__email=value, 
                organization_id=organization_id
            ).exists():
                raise serializers.ValidationError("User is already a member of this organization.")
        return value


class UpdateMemberRoleSerializer(serializers.Serializer):
    """
    Serializer for updating member details in organization
    """
    department = serializers.CharField(max_length=100, required=False)
    job_title = serializers.CharField(max_length=100, required=False)
    employee_id = serializers.CharField(max_length=50, required=False)


class CreateDentistSerializer(serializers.ModelSerializer):
    """
    Serializer for practice managers to create dentist accounts
    """
    email = serializers.EmailField(required=True)
    password = serializers.CharField(write_only=True, required=True)
    first_name = serializers.CharField(required=True, max_length=30)
    last_name = serializers.CharField(required=True, max_length=30)
    middle_name = serializers.CharField(required=False, max_length=30)
    
    # Organization membership details
    organization_id = serializers.IntegerField(required=True)
    department = serializers.CharField(max_length=100, required=False)
    job_title = serializers.CharField(max_length=100, required=False)
    employee_id = serializers.CharField(max_length=50, required=False)
    
    class Meta:
        model = User
        fields = [
            'email', 'password', 'first_name', 'middle_name', 'last_name',
            'organization_id', 'department', 'job_title', 'employee_id'
        ]
    
    def validate_email(self, value):
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError("User with this email already exists.")
        return value
    
    def validate_password(self, value):
        try:
            # Decrypt password from frontend
            decrypted_password = PasswordCrypto.decrypt_password(value)
            
            # Validate password strength
            validate_password(decrypted_password)
            
            return value  # Return encrypted password for storage processing
        except Exception as e:
            raise serializers.ValidationError("Invalid password format or weak password.")
    
    def validate_organization_id(self, value):
        """Validate that organization exists and user has permission to add members"""
        try:
            organization = Organization.objects.get(id=value)
        except Organization.DoesNotExist:
            raise serializers.ValidationError("Organization does not exist.")
        
        user = self.context['request'].user
        
        # Check if user is a member of this organization with appropriate permissions
        membership = OrganizationMember.objects.filter(
            user=user,
            organization=organization,
            is_active=True
        ).first()
        
        if not membership:
            raise serializers.ValidationError("You are not a member of this organization.")
        
        if not membership.can_invite_users():
            raise serializers.ValidationError("You don't have permission to add members to this organization.")
        
        return value
    
    def create(self, validated_data):
        # Extract organization data
        organization_id = validated_data.pop('organization_id')
        department = validated_data.pop('department', '')
        job_title = validated_data.pop('job_title', '')
        employee_id = validated_data.pop('employee_id', '')
        
        # Get dentist role
        dentist_role, created = UserRoles.objects.get_or_create(
            name=UserRoles.DENTIST,
            defaults={
                'display_name': 'Dentist',
                'description': 'Dental professional with access to patient records and clinical features.'
            }
        )
        
        # Create user with dentist role using encrypted password
        user = User.objects.create_user_with_encrypted_password(
            email=validated_data['email'],
            encrypted_password=validated_data['password'],
            first_name=validated_data['first_name'],
            middle_name=validated_data.get('middle_name', ''),
            last_name=validated_data['last_name'],
            role=dentist_role,
            created_by=self.context['request'].user
        )
        
        # Create organization membership
        organization = Organization.objects.get(id=organization_id)
        OrganizationMember.objects.create(
            user=user,
            organization=organization,
            department=department,
            job_title=job_title,
            employee_id=employee_id,
            status='active',
            is_primary=True,
            invited_by=self.context['request'].user,
            joined_at=timezone.now()
        )
        
        return user


class OrganizationListSerializer(serializers.ModelSerializer):
    """
    Simplified serializer for listing organizations
    """
    member_count = serializers.SerializerMethodField()
    user_role = serializers.SerializerMethodField()
    
    class Meta:
        model = Organization
        fields = [
            'id', 'uuid', 'name', 'organization_type', 
            'city', 'state', 'country',
            'is_active', 'is_verified',
            'member_count', 'user_role'
        ]
    
    def get_member_count(self, obj):
        return obj.members.filter(is_active=True).count()
    
    def get_user_role(self, obj):
        """Get current user's role in this organization"""
        user = self.context['request'].user
        membership = obj.members.filter(user=user, is_active=True).first()
        return membership.user.role.name if membership else None 