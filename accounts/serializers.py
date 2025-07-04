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
        """Get organization details for the user"""
        # Superadmin users don't belong to specific organizations
        if obj.role.name == 'superadmin':
            return None
            
        organization_membership = obj.organization_memberships.filter(is_active=True).first()
        if organization_membership:
            return {
                'uuid': str(organization_membership.organization.uuid),
                'name': organization_membership.organization.name,
                'organization_type': organization_membership.organization.organization_type,
                'email': organization_membership.organization.email,
                'phone': organization_membership.organization.phone,
                'status': organization_membership.status,
                'is_primary': organization_membership.is_primary,
                'employee_id': organization_membership.employee_id,
                'department': organization_membership.department,
                'job_title': organization_membership.job_title,
                'joined_at': organization_membership.joined_at,
            }
        return None
    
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
# name = models.CharField(max_length=255)
#     slug = models.SlugField(max_length=255, unique=True, blank=True)
#     organization_type = models.CharField(max_length=50, choices=ORGANIZATION_TYPES)
    
#     # Contact Information
#     email = models.EmailField(blank=True, null=True)
#     phone = models.CharField(max_length=20, blank=True)
#     website = models.URLField(blank=True, null=True)
    
#     # Address Information
#     address_line_1 = models.CharField(max_length=255, blank=True)
#     address_line_2 = models.CharField(max_length=255, blank=True)
#     city = models.CharField(max_length=100, blank=True)
#     state = models.CharField(max_length=100, blank=True)
#     postal_code = models.CharField(max_length=20, blank=True)
#     country = models.CharField(max_length=100, blank=True)
    
#     # Business Information
#     license_number = models.CharField(max_length=100, blank=True, null=True)
#     tax_id = models.CharField(max_length=50, blank=True, null=True)
#     established_date = models.DateField(blank=True, null=True)
    
#     # Settings
#     timezone = models.CharField(max_length=50, default='UTC')
#     currency = models.CharField(max_length=3, default='USD')
#     language = models.CharField(max_length=10, default='en')


# class OrganizationMember(models.Model):
#     """
#     Membership model linking users to organizations
#     """
#     STATUS_CHOICES = [
#         ('pending', 'Pending'),
#         ('active', 'Active'),
#         ('inactive', 'Inactive'),
#         ('suspended', 'Suspended'),
#     ]
    
#     id = models.AutoField(primary_key=True)
#     uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    
#     # Relationships
#     user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='organization_memberships')
#     organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name='members')
    
#     # Membership details - removed member_role, will use user.role.name
#     status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
#     is_primary = models.BooleanField(default=False)  # Primary organization for the user
#     is_active = models.BooleanField(default=True)
    
#     # Permissions - will be managed manually via policies
#     # custom_permissions = models.ManyToManyField(UserPermission, blank=True, related_name='organization_members')
    
#     # Invitation details
#     invited_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='sent_invitations')
#     invited_at = models.DateTimeField(auto_now_add=True)
#     joined_at = models.DateTimeField(null=True, blank=True)
    
#     # Employment details
#     employee_id = models.CharField(max_length=50, blank=True, null=True)
#     department = models.CharField(max_length=100, blank=True)
#     job_title = models.CharField(max_length=100, blank=True)
#     start_date = models.DateField(null=True, blank=True)
#     end_date = models.DateField(null=True, blank=True)
    
#     # Timestamps
#     created_at = models.DateTimeField(auto_now_add=True)
#     updated_at = models.DateTimeField(auto_now=True)

class OrganizationSerializer(serializers.ModelSerializer):
    """
    Serializer for Organization model
    """
    name = serializers.CharField(required=True)
    organization_type = serializers.CharField(required=True)
    email = serializers.EmailField(required=False)
    phone = serializers.CharField(required=False)
    website = serializers.URLField(required=False)
    address_line_1 = serializers.CharField(required=False)
    address_line_2 = serializers.CharField(required=False)
    city = serializers.CharField(required=False)
    state = serializers.CharField(required=False)
    postal_code = serializers.CharField(required=False)
    country = serializers.CharField(required=False)
    license_number = serializers.CharField(required=False)
    tax_id = serializers.CharField(required=False)
    established_date = serializers.DateField(required=False)
    timezone = serializers.CharField(required=False)
    currency = serializers.CharField(required=False)
    language = serializers.CharField(required=False)
    
    # Field for superadmin to select primary user
    primary_user_uuid = serializers.UUIDField(required=False, write_only=True)
    
    class Meta:
        model = Organization
        fields = [
            'name', 'organization_type', 
            'email', 'phone', 'website',
            'address_line_1', 'address_line_2', 'city', 'state', 
            'postal_code', 'country',
            'license_number', 'tax_id', 'established_date',
            'timezone', 'currency', 'language',
            'is_active', 'is_verified', 'created_at', 'updated_at',
            'primary_user_uuid'
        ]
        read_only_fields = ['created_at', 'updated_at', 'is_active', 'is_verified']

    def validate_organization_type(self, value):
        """Validate organization type against model choices"""
        valid_types = [choice[0] for choice in Organization.ORGANIZATION_TYPES]
        if value not in valid_types:
            raise serializers.ValidationError(
                f"Invalid organization type. Must be one of: {', '.join(valid_types)}"
            )
        return value

    def validate_name(self, value):
        """Check for duplicate organization names"""
        if Organization.objects.filter(name__iexact=value).exists():
            raise serializers.ValidationError("Organization with this name already exists.")
        return value

    def validate_primary_user_uuid(self, value):
        """Validate primary user selection for superadmin"""
        if value:
            try:
                user = User.objects.get(uuid=value)
                # Only allow practice manager roles to be primary users
                if user.role.name not in [UserRoles.PRACTICE_MANAGER]:
                    raise serializers.ValidationError("Only practice manager users can be primary members.")
                
                # Check if user is already a primary member of another organization
                existing_primary_membership = OrganizationMember.objects.filter(
                    user=user, 
                    is_primary=True, 
                    is_active=True
                ).first()
                
                if existing_primary_membership:
                    # If we're updating an existing organization, allow if it's the same organization
                    if hasattr(self, 'instance') and self.instance:
                        if existing_primary_membership.organization != self.instance:
                            raise serializers.ValidationError(
                                f"User is already a primary member of organization '{existing_primary_membership.organization.name}'"
                            )
                    else:
                        # During creation, user should not be primary member of any organization
                        raise serializers.ValidationError(
                            f"User is already a primary member of organization '{existing_primary_membership.organization.name}'"
                        )
                
                return value
            except User.DoesNotExist:
                raise serializers.ValidationError("User not found.")
        return value

    def validate(self, attrs):
        """Validate based on user role"""
        request = self.context.get('request')
        if request and request.user:
            user = request.user
            
            # Superadmin can optionally select a primary user
            if user.role.name == 'superadmin':
                # primary_user_uuid is optional for superadmin
                pass
            
            # Practice managers cannot select primary user (they become primary automatically)
            elif user.role.name == 'practice_manager':
                if 'primary_user_uuid' in attrs:
                    raise serializers.ValidationError("Practice managers cannot select primary user. They automatically become the primary member.")
        
        return attrs

    def create(self, validated_data):
        """Create organization and handle membership based on user role"""
        request = self.context.get('request')
        user = request.user if request else None
        
        # Remove primary_user_uuid from validated_data as it's not an Organization field
        primary_user_uuid = validated_data.pop('primary_user_uuid', None)
        
        # Set audit fields
        if user:
            validated_data['created_by'] = user
            validated_data['updated_by'] = user
            
            # Set additional fields for superadmin
            if user.role.name == 'superadmin':
                validated_data['is_verified'] = True
                validated_data['is_active'] = True

        # Create organization
        organization = Organization.objects.create(**validated_data)
        
        # Handle membership creation based on user role
        if user:
            if user.role.name == 'superadmin':
                # Superadmin does NOT join organization
                # If primary_user_uuid is provided, make that user the primary member
                if primary_user_uuid:
                    primary_user = User.objects.get(uuid=primary_user_uuid)
                    OrganizationMember.objects.create(
                        user=primary_user,
                        organization=organization,
                        status='active',
                        is_primary=True,
                        invited_by=user,
                        joined_at=timezone.now()
                    )
            
            elif user.role.name == 'practice_manager':
                # Practice manager automatically becomes primary member
                OrganizationMember.objects.create(
                    user=user,
                    organization=organization,
                    status='active',
                    is_primary=True,
                    invited_by=user,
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