from rest_framework import serializers
from django.contrib.auth.password_validation import validate_password
from .models import User, UserRoles, Organization, OrganizationMember, UserDetails
from django.utils import timezone
from utils.crypto_utils import PasswordCrypto
from django.core.exceptions import ValidationError
from others.models import State, Country, Currency, Timezone


class OptionalUUIDField(serializers.UUIDField):
    """Custom UUID field that allows empty strings and converts them to None"""
    
    def to_internal_value(self, data):
        if data == '' or data is None:
            return None
        return super().to_internal_value(data)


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
                 'is_active', 'is_email_verified', 'created_at', 'updated_at', 'is_system_generated_password', 'is_2fa_enabled']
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
        
        # Practice managers can only create dentist roles
        if user.role.name == UserRoles.PRACTICE_MANAGER:
            if value != UserRoles.DENTIST:
                raise serializers.ValidationError(
                    "Practice managers can only create dentist accounts."
                )
        
        return value
    
    def validate(self, attrs):
        user = self.context['request'].user
        
        # Practice managers must have organization membership
        if user.role.name == UserRoles.PRACTICE_MANAGER:
            if not user.organization_memberships.filter(is_active=True, is_primary=True).exists():
                raise serializers.ValidationError("You are not a primary member of any organization.")
            
            # Organization UUID is required for practice managers
            if not attrs.get('organization_uuid'):
                raise serializers.ValidationError("Organization is required for practice managers.")
        
        # Superadmin validation - if creating practice manager, check primary manager doesn't exist
        if user.role.name == UserRoles.SUPERADMIN and attrs.get('role') == UserRoles.PRACTICE_MANAGER:
            if attrs.get('organization_uuid'):
                try:
                    organization = Organization.objects.get(uuid=attrs['organization_uuid'])
                    existing_primary_manager = OrganizationMember.objects.filter(
                        organization=organization,
                        user__role__name=UserRoles.PRACTICE_MANAGER,
                        is_primary=True,
                        is_active=True
                    ).first()
                    
                    if existing_primary_manager:
                        raise serializers.ValidationError("This organization already has a primary practice manager.")
                except Organization.DoesNotExist:
                    raise serializers.ValidationError("Organization not found.")
        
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
                
                # Set is_primary=True for practice managers, False for dentists
                is_primary = role_name == UserRoles.PRACTICE_MANAGER
                
                OrganizationMember.objects.create(
                    user=user,
                    organization=organization,
                    department=validated_data.get('department', ''),
                    job_title=validated_data.get('job_title', ''),
                    employee_id=validated_data.get('employee_id', ''),
                    status='active',
                    is_primary=is_primary,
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
                'state': {
                    'uuid': organization_membership.organization.state.uuid,
                    'name': organization_membership.organization.state.name,
                    'code': organization_membership.organization.state.iso_code_2
                },
                'postal_code': organization_membership.organization.postal_code,
                'country': {
                    'uuid': organization_membership.organization.country.uuid,
                    'name': organization_membership.organization.country.name,
                },
                'license_number': organization_membership.organization.license_number,
                'tax_id': organization_membership.organization.tax_id,
                'established_date': organization_membership.organization.established_date,
                'timezone': {
                    'uuid': organization_membership.organization.timezone.uuid,
                    'name': organization_membership.organization.timezone.name,
                    'utc_offset': organization_membership.organization.timezone.utc_offset
                },
                'currency': {
                    'uuid': organization_membership.organization.currency.uuid,
                    'name': organization_membership.organization.currency.name,
                },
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
                 'organization_details', 'is_active', 'is_email_verified', 'created_at', 'updated_at', 'is_system_generated_password', 'is_2fa_enabled']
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


class UserDetailsSerializer(serializers.ModelSerializer):
    """Serializer for user details/extended profile information"""
    # country_uuid = serializers.CharField(required=False, allow_blank=True, allow_null=True, write_only=True)
    # state_uuid = serializers.CharField(required=False, allow_blank=True, allow_null=True, write_only=True)
    # timezone_uuid = serializers.CharField(required=False, allow_blank=True, allow_null=True, write_only=True)
    
    country_uuid = serializers.SlugRelatedField(
    slug_field='uuid',
    queryset=Country.objects.all(),
    required=False,
    allow_null=True,
    write_only=True,
        source='country'
    )
    state_uuid = serializers.SlugRelatedField(
        slug_field='uuid',
        queryset=State.objects.all(),
        required=False,
        allow_null=True,
        write_only=True,
        source='state'
    )
    timezone_uuid = serializers.SlugRelatedField(
        slug_field='uuid',
        queryset=Timezone.objects.all(),
        required=False,
        allow_null=True,
        write_only=True,
        source='timezone'
    )

    class Meta:
        model = UserDetails
        fields = [
            'phone_country_code', 'phone_number', 'is_phone_verified',
            'alternate_email', 'address_line_1', 'address_line_2', 'city',
            'postal_code', 'license_number', 'specialization',
            'years_of_experience', 'profile_picture', 'date_of_birth', 'gender',
            'language', 'notification_preferences',
            'country_uuid', 'state_uuid', 'timezone_uuid'
        ]
        read_only_fields = ['is_phone_verified']
    # Commented because the validation is handling by SlugrelatedField.
    
    # def validate_country_uuid(self, value):
    #     """Validate country UUID"""
    #     if value:
    #         try:
    #             return Country.objects.get(uuid=value)
    #         except Country.DoesNotExist:
    #             raise serializers.ValidationError("Country not found.")
    #     return None
    
    # def validate_state_uuid(self, value):
    #     """Validate state UUID"""
    #     if value:
    #         try:
    #             return State.objects.get(uuid=value)
    #         except State.DoesNotExist:
    #             raise serializers.ValidationError("State not found.")
    #     return None
    
    # def validate_timezone_uuid(self, value):
    #     """Validate timezone UUID"""
    #     if value:
    #         try:
    #             from others.models import Timezone
    #             return Timezone.objects.get(uuid=value)
    #         except Timezone.DoesNotExist:
    #             raise serializers.ValidationError("Timezone not found.")
    #     return None
    
    def create(self, validated_data):
        """Create user details with foreign key assignments"""
        country = validated_data.pop('country_uuid', None)
        state = validated_data.pop('state_uuid', None)
        timezone = validated_data.pop('timezone_uuid', None)
        
        user_details = UserDetails.objects.create(**validated_data)
        
        if country:
            user_details.country = country
        if state:
            user_details.state = state
        if timezone:
            user_details.timezone = timezone
        
        user_details.save()
        return user_details
    
    def update(self, instance, validated_data):
        """Update user details with foreign key assignments"""
        country = validated_data.pop('country_uuid', None)
        state = validated_data.pop('state_uuid', None)
        timezone = validated_data.pop('timezone_uuid', None)
        
        # Update regular fields
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        
        # Update foreign key fields
        if country is not None:
            instance.country = country
        if state is not None:
            instance.state = state
        if timezone is not None:
            instance.timezone = timezone
        
        instance.save()
        return instance


class UserProfileUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating user profile information"""
    details = UserDetailsSerializer(required=False)
    
    class Meta:
        model = User
        fields = [
            'first_name', 'middle_name', 'last_name', 'details'
        ]
    
    def validate_details(self, value):
        """Validate details data"""
        if value:
            # email is not updatable through details
            if value.get('email'):
                raise serializers.ValidationError("Email is not updatable through details.")
            
            # phone number validation
            if value.get('phone_number'):
                if not value.get('phone_country_code'):
                    raise serializers.ValidationError("Phone country code is required when phone number is provided.")
                # Reset phone verification when phone number is updated
                value['is_phone_verified'] = False
                
            return value
        return None

    def update(self, instance, validated_data):
        details_data = validated_data.pop('details', None)
    
        # Update user fields
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
    
        # Update or create user details using the serializer
        if details_data:
            user_details, created = UserDetails.objects.get_or_create(user=instance)
            details_serializer = UserDetailsSerializer(
                instance=user_details,
                data=details_data,
                partial=True  # allow partial updates
            )
            details_serializer.is_valid(raise_exception=True)
            details_serializer.save()
    
        return instance


class UserProfileDetailSerializer(serializers.ModelSerializer):
    """Enhanced serializer for user profile information with detailed user details"""
    role = serializers.SerializerMethodField()
    organization_details = serializers.SerializerMethodField()
    details = serializers.SerializerMethodField()
    
    def get_role(self, obj):
        return {
            'name': obj.role.name,
            'display_name': obj.role.display_name,
            'description': obj.role.description
        }
    
    def get_details(self, obj):
        """Get user details if available"""
        try:
            details = obj.details
            return {
                'phone_country_code': details.phone_country_code,
                'phone_number': details.phone_number,
                'is_phone_verified': details.is_phone_verified,
                'alternate_email': details.alternate_email,
                'address_line_1': details.address_line_1,
                'address_line_2': details.address_line_2,
                'city': details.city,
                'state': {
                    'uuid': str(details.state.uuid),
                    'name': details.state.name,
                } if details.state else None,
                'postal_code': details.postal_code,
                'country': {
                    'uuid': str(details.country.uuid),
                    'name': details.country.name,
                } if details.country else None,
                'license_number': details.license_number,
                'specialization': details.specialization,
                'years_of_experience': details.years_of_experience,
                'profile_picture': details.profile_picture.url if details.profile_picture else None,
                'date_of_birth': details.date_of_birth,
                'gender': details.gender,
                'timezone': {
                    'uuid': str(details.timezone.uuid),
                    'name': details.timezone.name,
                    'utc_offset': details.timezone.utc_offset
                } if details.timezone else None,
                'language': details.language,
                'notification_preferences': details.notification_preferences,
            }
        except UserDetails.DoesNotExist:
            return None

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
                'state': {
                    'uuid': organization_membership.organization.state.uuid,
                    'name': organization_membership.organization.state.name,
                } if organization_membership.organization.state else None,
                'postal_code': organization_membership.organization.postal_code,
                'country': {
                    'uuid': organization_membership.organization.country.uuid,
                    'name': organization_membership.organization.country.name,
                } if organization_membership.organization.country else None,
                'license_number': organization_membership.organization.license_number,
                'tax_id': organization_membership.organization.tax_id,
                'timezone': {
                    'uuid': organization_membership.organization.timezone.uuid,
                    'name': organization_membership.organization.timezone.name,
                    'utc_offset': organization_membership.organization.timezone.utc_offset
                } if organization_membership.organization.timezone else None,
                'currency': {
                    'uuid': organization_membership.organization.currency.uuid,
                    'name': organization_membership.organization.currency.name,
                } if organization_membership.organization.currency else None,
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
        fields = [
            'uuid', 'email', 'first_name', 'middle_name', 'last_name', 'role',  'details',
            'organization_details', 'is_active', 'is_email_verified', 
            'created_at', 'updated_at', 'is_system_generated_password', 'is_2fa_enabled'
        ]
        read_only_fields = ['uuid', 'created_at', 'updated_at', 'is_email_verified']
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
    uuid = serializers.UUIDField(required=False, allow_null=True)
    name = serializers.CharField(required=True)
    organization_type = serializers.CharField(required=True)
    email = serializers.EmailField(required=False, allow_blank=True)
    phone = serializers.CharField(required=False, allow_blank=True)
    website = serializers.URLField(required=False, allow_blank=True)
    address_line_1 = serializers.CharField(required=False, allow_blank=True)
    address_line_2 = serializers.CharField(required=False, allow_blank=True)
    city = serializers.CharField(required=False, allow_blank=True)
    state_uuid = OptionalUUIDField(required=False, allow_null=True)
    postal_code = serializers.CharField(required=False, allow_blank=True)
    country_uuid = OptionalUUIDField(required=False, allow_null=True)
    license_number = serializers.CharField(required=False, allow_blank=True)
    tax_id = serializers.CharField(required=False, allow_blank=True)
    established_date = serializers.DateField(required=False, allow_null=True)
    timezone_uuid = OptionalUUIDField(required=False, allow_null=True)
    currency_uuid = OptionalUUIDField(required=False, allow_null=True)
    language = serializers.CharField(required=False, allow_blank=True)
    
    # Field for superadmin to select primary user
    primary_user_uuid = OptionalUUIDField(required=False, write_only=True, allow_null=True)

    # only for send as response
    state_object = serializers.SerializerMethodField()
    country_object = serializers.SerializerMethodField()
    timezone_object = serializers.SerializerMethodField()
    currency_object = serializers.SerializerMethodField()
    
    class Meta:
        model = Organization
        fields = [
            'uuid',
            'name', 'organization_type', 
            'email', 'phone', 'website',
            'address_line_1', 'address_line_2', 'city', 'state_uuid', 
            'postal_code', 'country_uuid',
            'license_number', 'tax_id', 'established_date',
            'timezone_uuid', 'currency_uuid', 'language',
            'is_active', 'is_verified', 'created_at', 'updated_at',
            'primary_user_uuid',
            'state_object', 'country_object', 'timezone_object', 'currency_object'
        ]
        read_only_fields = ['uuid', 'created_at', 'updated_at', 'is_active', 'is_verified',
                            'state_object', 'country_object', 'timezone_object', 'currency_object']
        
    # if user is not superadmin and already have an organization, then they cannot create a new organization
    def validate(self, attrs):
        request = self.context.get('request')
        if request and request.user:
            user = request.user
    
            # Only check on creation
            if not self.instance:  # <-- instance is None for create, exists for update
                # Only superadmins can create multiple organizations
                if user.role.name != 'superadmin':
                    existing_organization = Organization.objects.filter(created_by=user, is_active=True).first()
                    existing_membership = OrganizationMember.objects.filter(
                        user=user,
                        is_active=True,
                        is_primary=True
                    ).first()
    
                    if existing_organization or existing_membership:
                        raise serializers.ValidationError("You already have an organization. You cannot create a new organization.")
    
            # Practice managers cannot select primary user
            if user.role.name == 'practice_manager' and 'primary_user_uuid' in attrs:
                raise serializers.ValidationError(
                    "Practice managers cannot select primary user. They automatically become the primary member."
                )
    
        return attrs

    def validate_organization_type(self, value):
        """Validate organization type against model choices"""
        valid_types = [choice[0] for choice in Organization.ORGANIZATION_TYPES]
        if value not in valid_types:
            raise serializers.ValidationError(
                f"Invalid organization type. Must be one of: {', '.join(valid_types)}"
            )
        return value
    
    def validate_state_uuid(self, value):
        """Validate state UUID"""
        if value:  # None values are already handled by OptionalUUIDField
            try:
                State.objects.get(uuid=value)
            except State.DoesNotExist:
                raise serializers.ValidationError("State not found.")
        return value
            
    def validate_country_uuid(self, value):
        """Validate country UUID"""
        if value:  # None values are already handled by OptionalUUIDField
            try:
                Country.objects.get(uuid=value)
            except Country.DoesNotExist:
                raise serializers.ValidationError("Country not found.")
        return value

    def validate_timezone_uuid(self, value):
        """Validate timezone UUID"""
        if value:  # None values are already handled by OptionalUUIDField
            try:
                Timezone.objects.get(uuid=value)
            except Timezone.DoesNotExist:
                raise serializers.ValidationError("Timezone not found.")
        return value
        
    def validate_currency_uuid(self, value):
        """Validate currency UUID"""
        if value:  # None values are already handled by OptionalUUIDField
            try:
                Currency.objects.get(uuid=value)
            except Currency.DoesNotExist:
                raise serializers.ValidationError("Currency not found.")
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



    def create(self, validated_data):
        """Create organization and handle membership based on user role"""
        request = self.context.get('request')
        user = request.user if request else None
        
        # Remove primary_user_uuid from validated_data as it's not an Organization field
        primary_user_uuid = validated_data.pop('primary_user_uuid', None)
        
        # Handle UUID fields - convert UUIDs to actual model objects
        state_uuid = validated_data.pop('state_uuid', None)
        country_uuid = validated_data.pop('country_uuid', None)
        timezone_uuid = validated_data.pop('timezone_uuid', None)
        currency_uuid = validated_data.pop('currency_uuid', None)
        
        # Convert UUIDs to model objects
        if state_uuid:
            try:
                validated_data['state'] = State.objects.get(uuid=state_uuid)
            except State.DoesNotExist:
                pass
        
        if country_uuid:
            try:
                validated_data['country'] = Country.objects.get(uuid=country_uuid)
            except Country.DoesNotExist:
                pass
        
        if timezone_uuid:
            try:
                validated_data['timezone'] = Timezone.objects.get(uuid=timezone_uuid)
            except Timezone.DoesNotExist:
                pass
        
        if currency_uuid:
            try:
                validated_data['currency'] = Currency.objects.get(uuid=currency_uuid)
            except Currency.DoesNotExist:
                pass
        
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

    def get_state_object(self, obj):
        if obj.state:
            return {
                'uuid': obj.state.uuid,
                'name': obj.state.name,
            }
        return None
    
    def get_country_object(self, obj):  
        if obj.country:
            return {
                'uuid': obj.country.uuid,
                'name': obj.country.name,
                'code': obj.country.iso_code_2,
            }
        return None
    
    def get_timezone_object(self, obj):
        if obj.timezone:
            return {
                'uuid': obj.timezone.uuid,
                'name': obj.timezone.name,
                'utc_offset': obj.timezone.utc_offset
            }
        return None
    
    def get_currency_object(self, obj):
        if obj.currency:
            return {
                'uuid': obj.currency.uuid,
                'name': obj.currency.name,
                'code': obj.currency.code,
                'symbol': obj.currency.symbol,
            }
        return None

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





class UpdateMemberRoleSerializer(serializers.Serializer):
    """
    Serializer for updating member details in organization
    """
    department = serializers.CharField(max_length=100, required=False)
    job_title = serializers.CharField(max_length=100, required=False)
    employee_id = serializers.CharField(max_length=50, required=False)



class OrganizationListSerializer(serializers.ModelSerializer):
    """
    Simplified serializer for listing organizations
    """
    member_count = serializers.SerializerMethodField()
    user_role = serializers.SerializerMethodField()
    country_object = serializers.SerializerMethodField()
    state_object = serializers.SerializerMethodField()
    
    class Meta:
        model = Organization
        fields = [
            'id', 'uuid', 'name', 'organization_type', 
            'city', 'state', 'country',
            'is_active', 'is_verified',
            'member_count', 'user_role',
            'country_object', 'state_object'
        ]
    
    def get_member_count(self, obj):
        return obj.members.filter(is_active=True).count()
    
    def get_user_role(self, obj):
        """Get current user's role in this organization"""
        user = self.context['request'].user
        membership = obj.members.filter(user=user, is_active=True).first()
        return membership.user.role.name if membership else None 
    
    def get_country_object(self, obj):
        return {
            'uuid': obj.country.uuid,
            'name': obj.country.name,
            'code': obj.country.iso_code_2
        }
    
    def get_state_object(self, obj):
        return {
            'uuid': obj.state.uuid,
            'name': obj.state.name,
        }
    
# Session serializer
class SessionSerializer(serializers.Serializer):
    """Serializer for the /auth/session endpoint"""
    
    # User info
    uuid = serializers.UUIDField(source='user.uuid')
    email = serializers.EmailField(source='user.email')
    first_name = serializers.CharField(source='user.first_name')
    last_name = serializers.CharField(source='user.last_name')
    is_active = serializers.BooleanField(source='user.is_active')
    is_email_verified = serializers.BooleanField(source='user.is_email_verified')
    created_at = serializers.DateTimeField(source='user.created_at')
    updated_at = serializers.DateTimeField(source='user.updated_at')
    
    # Role info
    role = serializers.SerializerMethodField()
    
    # Organization memberships
    organization_memberships = serializers.SerializerMethodField()
    
    # Permissions (empty for now)
    permissions = serializers.SerializerMethodField()
    
    # Session info
    session_info = serializers.SerializerMethodField()
    
    def get_role(self, obj):
        """Get role information"""
        user = obj['user']
        if user.role:
            return {
                'name': user.role.name,
                'display_name': user.role.display_name,
                'description': user.role.description
            }
        return None
    
    def get_organization_memberships(self, obj):
        """Get organization memberships with all required fields"""
        user = obj['user']
        memberships = user.organization_memberships.filter(is_active=True).select_related(
            'organization', 'invited_by'
        )
        
        membership_data = []
        for membership in memberships:
            membership_data.append({
                'id': membership.id,
                'uuid': str(membership.uuid),
                'user': str(membership.user.uuid),
                'organization': str(membership.organization.uuid),
                'status': membership.status,
                'is_primary': membership.is_primary,
                'is_active': membership.is_active,
                'employee_id': membership.employee_id,
                'department': membership.department,
                'job_title': membership.job_title,
                'start_date': membership.start_date,
                'end_date': membership.end_date,
                'invited_at': membership.invited_at,
                'joined_at': membership.joined_at,
                'user_name': f"{membership.user.first_name} {membership.user.last_name}".strip(),
                'user_email': membership.user.email,
                'user_role': membership.user.role.name,
                'organization_name': membership.organization.name,
                'invited_by_name': f"{membership.invited_by.first_name} {membership.invited_by.last_name}".strip() if membership.invited_by else None
            })
        
        return membership_data
    
    def get_permissions(self, obj):
        """Get permissions (empty for now as requested)"""
        return []
    
    def get_session_info(self, obj):
        """Get session information"""
        session = obj.get('session')
        if session:
            return {
                'session_started_at': session.login_at,
                'session_expires_at': session.expires_at,
                'access_token': obj.get('access_token'),
                'refresh_token': obj.get('refresh_token')
            }
        return None