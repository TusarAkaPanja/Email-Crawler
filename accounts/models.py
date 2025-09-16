import uuid
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.db import models
from django.utils import timezone
from .managers import UserManager
from django.utils.text import slugify
from utils.crypto_utils import PasswordCrypto
# Note: Using string references for others.models to avoid circular imports


class Organization(models.Model):
    """
    Organization model for hospitals, clinics, and dental practices
    """
    ORGANIZATION_TYPES = [
        ('hospital', 'Hospital'),
        ('clinic', 'Dental Clinic'),
        ('private_practice', 'Private Practice'),
        ('dental_chain', 'Dental Chain'),
        ('community_health', 'Community Health Center'),
    ]
    
    id = models.AutoField(primary_key=True)
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    name = models.CharField(max_length=255)
    slug = models.SlugField(max_length=255, unique=True, blank=True)
    organization_type = models.CharField(max_length=50, choices=ORGANIZATION_TYPES)
    
    # Contact Information
    email = models.EmailField(blank=True, null=True)
    phone = models.CharField(max_length=20, blank=True)
    website = models.URLField(blank=True, null=True)
    
    # Address Information
    address_line_1 = models.CharField(max_length=255, blank=True)
    address_line_2 = models.CharField(max_length=255, blank=True)
    city = models.CharField(max_length=100, blank=True)
    state = models.ForeignKey('others.State', on_delete=models.SET_NULL, null=True, blank=True, related_name='organizations')
    postal_code = models.CharField(max_length=20, blank=True)
    country = models.ForeignKey('others.Country', on_delete=models.SET_NULL, null=True, blank=True, related_name='organizations')
    
    # Business Information
    license_number = models.CharField(max_length=100, blank=True, null=True)
    tax_id = models.CharField(max_length=50, blank=True, null=True)
    established_date = models.DateField(blank=True, null=True)
    
    # Settings
    timezone = models.ForeignKey('others.Timezone', on_delete=models.SET_NULL, null=True, blank=True, related_name='organizations')
    currency = models.ForeignKey('others.Currency', on_delete=models.SET_NULL, null=True, blank=True, related_name='organizations')
    language = models.CharField(max_length=10, default='en')
    
    # Status
    is_active = models.BooleanField(default=True)
    is_verified = models.BooleanField(default=False)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Audit fields
    created_by = models.ForeignKey('User', on_delete=models.SET_NULL, null=True, blank=True, related_name='created_organizations')
    updated_by = models.ForeignKey('User', on_delete=models.SET_NULL, null=True, blank=True, related_name='updated_organizations')
    
    class Meta:
        verbose_name = 'Organization'
        verbose_name_plural = 'Organizations'
        db_table = 'organizations'
    
    def __str__(self):
        return self.name
    
    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)


class UserPermission(models.Model):
    """
    Permission model for dental practice management system
    """
    id = models.AutoField(primary_key=True)
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=100, unique=True, blank=True)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Permission'
        verbose_name_plural = 'Permissions'
        db_table = 'user_permissions'

    def __str__(self):
        return self.name
    
    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name).replace(' ', '-')
        super().save(*args, **kwargs)


class UserRoles(models.Model):
    """
    Simplified user roles for dental practice management system
    """
    # Role choices for dental practice
    DENTIST = 'dentist'
    PRACTICE_MANAGER = 'practice_manager'
    SUPERADMIN = 'superadmin'
    
    ROLE_CHOICES = [
        (DENTIST, 'Dentist'),
        (PRACTICE_MANAGER, 'Practice Manager'),
        (SUPERADMIN, 'Super Admin'),
    ]
    
    id = models.AutoField(primary_key=True)
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    name = models.CharField(max_length=50, choices=ROLE_CHOICES, unique=True)
    display_name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    # Removed automatic permissions - will be handled manually via policies
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'User Role'
        verbose_name_plural = 'User Roles'
        db_table = 'user_roles'
    
    def __str__(self):
        return self.display_name


class User(AbstractBaseUser, PermissionsMixin):
    """
    Custom User model for dental practice management
    """
    id = models.AutoField(primary_key=True)
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    email = models.EmailField(unique=True)
    username = models.CharField(max_length=150, unique=True, blank=True, null=True)  # For SSO compatibility
    
    # Basic information
    first_name = models.CharField(max_length=30, blank=True)
    middle_name = models.CharField(max_length=30, blank=True)
    last_name = models.CharField(max_length=30, blank=True)

    # Password fields
    password = models.CharField(max_length=255)
    salt = models.CharField(max_length=255, null=True, blank=True)
    is_system_generated_password = models.BooleanField(default=False)
    
    # Role - defaults to practice_manager
    role = models.ForeignKey(UserRoles, on_delete=models.PROTECT, related_name='users')
    
    # 2FA fields
    is_2fa_enabled = models.BooleanField(default=False)    
    
    # Status fields
    is_active = models.BooleanField(default=True)
    is_superuser = models.BooleanField(default=False)
    is_email_verified = models.BooleanField(default=False)
    
    # Security fields
    password_changed_at = models.DateTimeField(null=True, blank=True)
    failed_login_attempts = models.PositiveIntegerField(default=0)
    account_locked_until = models.DateTimeField(null=True, blank=True)
    
    # SSO fields for future implementation
    sso_provider = models.CharField(max_length=50, blank=True, null=True)
    sso_id = models.CharField(max_length=255, blank=True, null=True)
    sso_data = models.JSONField(default=dict, blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    last_login = models.DateTimeField(null=True, blank=True)
    
    # Audit fields
    created_by = models.ForeignKey('self', on_delete=models.SET_NULL, related_name='created_users', null=True, blank=True)
    updated_by = models.ForeignKey('self', on_delete=models.SET_NULL, related_name='updated_users', null=True, blank=True)
    
    # Manager
    objects = UserManager()
    
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['first_name', 'last_name']
    
    class Meta:
        verbose_name = 'User'
        verbose_name_plural = 'Users'
        db_table = 'users'
        permissions = [
            ("can_manage_users", "Can manage users"),
            ("can_view_all_users", "Can view all users"),
            ("can_delete_users", "Can delete users"),
            ("can_access_admin", "Can access admin panel"),
        ]
    
    def __str__(self):
        return self.email
    
    @property
    def full_name(self):
        return f"{self.first_name} {self.middle_name} {self.last_name}".strip()
    
    @property
    def is_dentist(self):
        return self.role.name == UserRoles.DENTIST
    
    @property
    def is_practice_manager(self):
        return self.role.name == UserRoles.PRACTICE_MANAGER
    
    @property
    def is_admin(self):
        return self.role.name == UserRoles.SUPERADMIN
    
    @property
    def is_staff(self):
        return self.is_admin
    
    @property
    def is_account_locked(self):
        return self.account_locked_until and timezone.now() < self.account_locked_until
    
    def has_role(self, role_name):
        """Check if user has a specific role"""
        return self.role.name == role_name
    
    def lock_account(self, duration_minutes=30):
        """Lock user account for specified duration"""
        self.account_locked_until = timezone.now() + timezone.timedelta(minutes=duration_minutes)
        self.save(update_fields=['account_locked_until'])
    
    def unlock_account(self):
        """Unlock user account"""
        self.account_locked_until = None
        self.failed_login_attempts = 0
        self.save(update_fields=['account_locked_until', 'failed_login_attempts'])
    
    def get_organizations(self):
        """Get all organizations the user belongs to"""
        return Organization.objects.filter(members__user=self, members__is_active=True)
    
    def get_primary_organization(self):
        """Get the primary organization for the user"""
        primary_membership = self.organization_memberships.filter(is_primary=True, is_active=True).first()
        return primary_membership.organization if primary_membership else None
    
    def set_password(self, raw_password):
        """
        Set password with custom salting and hashing
        """
        if raw_password:
            # Generate salt and hash password
            hashed_password, salt = PasswordCrypto.hash_password(raw_password)
            self.password = hashed_password
            self.salt = salt
            self.password_changed_at = timezone.now()
        else:
            self.password = None
            self.salt = None
    
    def check_password(self, raw_password):
        """
        Check password against stored hash and salt
        """
        # Basic validation
        if not raw_password:
            return False
            
        if not self.password:
            return False
            
        if not self.salt:
            return False
        
        # Verify password
        try:
            return PasswordCrypto.verify_password(raw_password, self.password, self.salt)
        except Exception:
            return False
    
    def set_encrypted_password(self, encrypted_password):
        """
        Set password from frontend-encrypted data
        """
        try:
            # Decrypt the password first
            raw_password = PasswordCrypto.decrypt_password(encrypted_password)
            # Then set it using normal password setting
            self.set_password(raw_password)
        except Exception as e:
            raise ValueError(f"Failed to decrypt and set password: {str(e)}")
    
    def save(self, *args, **kwargs):
        """
        Override save to handle password changes
        """
        # If this is a new user and password is set but not hashed yet
        if not self.pk and self.password and not self.salt:
            # This means password was set directly, we need to hash it
            raw_password = self.password
            self.set_password(raw_password)
        
        super().save(*args, **kwargs)


class OrganizationMember(models.Model):
    """
    Membership model linking users to organizations
    """
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('active', 'Active'),
        ('inactive', 'Inactive'),
        ('suspended', 'Suspended'),
    ]
    
    id = models.AutoField(primary_key=True)
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    
    # Relationships
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='organization_memberships')
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name='members')
    
    # Membership details - removed member_role, will use user.role.name
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    is_primary = models.BooleanField(default=False)  # Primary organization for the user
    is_active = models.BooleanField(default=True)
    
    # Permissions - will be managed manually via policies
    # custom_permissions = models.ManyToManyField(UserPermission, blank=True, related_name='organization_members')
    
    # Invitation details
    invited_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='sent_invitations')
    invited_at = models.DateTimeField(auto_now_add=True)
    joined_at = models.DateTimeField(null=True, blank=True)
    
    # Employment details
    employee_id = models.CharField(max_length=50, blank=True, null=True)
    department = models.CharField(max_length=100, blank=True)
    job_title = models.CharField(max_length=100, blank=True)
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Organization Member'
        verbose_name_plural = 'Organization Members'
        db_table = 'organization_members'
        unique_together = ['user', 'organization']
    
    def __str__(self):
        return f"{self.user.email} - {self.organization.name} ({self.user.role.name})"
    
    @property
    def member_role(self):
        """Get member role from user's role"""
        return self.user.role.name
    
    def activate_membership(self):
        """Activate the membership"""
        self.status = 'active'
        self.joined_at = timezone.now()
        self.save()
    
    def set_as_primary(self):
        """Set this organization as primary for the user"""
        # Remove primary status from other memberships
        OrganizationMember.objects.filter(user=self.user).update(is_primary=False)
        self.is_primary = True
        self.save()
    
    def can_invite_users(self):
        """Check if this member can invite other users"""
        return self.user.role.name in [UserRoles.PRACTICE_MANAGER, UserRoles.SUPERADMIN]
    
    def can_manage_members(self):
        """Check if this member can manage other members"""
        return self.user.role.name in [UserRoles.PRACTICE_MANAGER, UserRoles.SUPERADMIN]
    
    def can_update_organization(self):
        """Check if this member can update organization details"""
        return self.user.role.name in [UserRoles.PRACTICE_MANAGER, UserRoles.SUPERADMIN]
    
    def can_delete_organization(self):
        """Check if this member can delete the organization"""
        """if the role name is superadmin or if practice manager, then the user must be the primary member of the organization"""
        if self.user.role.name == UserRoles.SUPERADMIN:
            return True
        elif self.user.role.name == UserRoles.PRACTICE_MANAGER:
            return self.is_primary
        else:
            return False


class UserDetails(models.Model):
    """
    Extended user details for dental practice management
    """
    id = models.AutoField(primary_key=True)
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='details')
    
    # Contact information
    phone_country_code = models.CharField(max_length=5, blank=True)
    phone_number = models.CharField(max_length=15, blank=True)
    is_phone_verified = models.BooleanField(default=False)
    alternate_email = models.EmailField(blank=True, null=True)
    
    # Address information
    address_line_1 = models.CharField(max_length=255, blank=True)
    address_line_2 = models.CharField(max_length=255, blank=True)
    city = models.CharField(max_length=100, blank=True)
    state = models.ForeignKey('others.State', on_delete=models.SET_NULL, null=True, blank=True, related_name='user_details')
    postal_code = models.CharField(max_length=20, blank=True)
    country = models.ForeignKey('others.Country', on_delete=models.SET_NULL, null=True, blank=True, related_name='user_details')
    
    # Professional information (for dental staff)
    license_number = models.CharField(max_length=100, blank=True, null=True)
    specialization = models.CharField(max_length=100, blank=True, null=True)
    years_of_experience = models.PositiveIntegerField(null=True, blank=True)
    
    # Profile information
    profile_picture = models.ImageField(upload_to='profile_pictures/', blank=True, null=True)
    date_of_birth = models.DateField(null=True, blank=True)
    gender = models.CharField(max_length=20, choices=[
        ('male', 'Male'),
        ('female', 'Female'),
        ('other', 'Other'),
        ('prefer_not_to_say', 'Prefer not to say')
    ], blank=True)
    
    # Preferences
    timezone = models.ForeignKey('others.Timezone', on_delete=models.SET_NULL, null=True, blank=True, related_name='user_details')
    language = models.CharField(max_length=10, default='en')
    notification_preferences = models.JSONField(default=dict, blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'User Details'
        verbose_name_plural = 'User Details'
        db_table = 'user_details'
    
    def __str__(self):
        return f"{self.user.email} - Details"


class UserDevice(models.Model):
    """
    Track user devices for single-device login restrictions
    """
    id = models.AutoField(primary_key=True)
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='devices')
    
    # Device information
    device_id = models.CharField(max_length=255)  # Device fingerprint (unique per user)
    device_name = models.CharField(max_length=255, blank=True)
    device_type = models.CharField(max_length=50, choices=[
        ('mobile', 'Mobile'),
        ('tablet', 'Tablet'),
        ('desktop', 'Desktop'),
        ('other', 'Other')
    ])
    
    # Browser/App information
    user_agent = models.TextField()
    browser_name = models.CharField(max_length=100, blank=True)
    browser_version = models.CharField(max_length=50, blank=True)
    operating_system = models.CharField(max_length=100, blank=True)
    
    # Network information
    ip_address = models.GenericIPAddressField()
    
    # Status
    is_active = models.BooleanField(default=True)
    is_trusted = models.BooleanField(default=False)
    last_used_at = models.DateTimeField(auto_now=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'User Device'
        verbose_name_plural = 'User Devices'
        db_table = 'user_devices'
        unique_together = ['user', 'device_id']
    
    def __str__(self):
        return f"{self.user.email} - {self.device_name or self.device_type}"


class UserLocation(models.Model):
    """
    Track user login locations for security monitoring
    """
    id = models.AutoField(primary_key=True)
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='locations')
    device = models.ForeignKey(UserDevice, on_delete=models.CASCADE, related_name='locations')
    
    # Location information
    ip_address = models.GenericIPAddressField()
    country = models.CharField(max_length=100, blank=True)
    country_code = models.CharField(max_length=2, blank=True)
    region = models.CharField(max_length=100, blank=True)
    city = models.CharField(max_length=100, blank=True)
    latitude = models.DecimalField(max_digits=10, decimal_places=8, null=True, blank=True)
    longitude = models.DecimalField(max_digits=11, decimal_places=8, null=True, blank=True)
    
    # ISP information
    isp = models.CharField(max_length=255, blank=True)
    organization = models.CharField(max_length=255, blank=True)
    
    # Security flags
    is_vpn = models.BooleanField(default=False)
    is_proxy = models.BooleanField(default=False)
    is_tor = models.BooleanField(default=False)
    threat_level = models.CharField(max_length=20, choices=[
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High')
    ], default='low')
    
    # Status
    is_trusted = models.BooleanField(default=False)
    last_used_at = models.DateTimeField(auto_now=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'User Location'
        verbose_name_plural = 'User Locations'
        db_table = 'user_locations'
    
    def __str__(self):
        return f"{self.user.email} - {self.city}, {self.country}"


class UserSession(models.Model):
    """
    Track active user sessions with device and location information
    """
    id = models.AutoField(primary_key=True)
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sessions')
    device = models.ForeignKey(UserDevice, on_delete=models.CASCADE, related_name='sessions')
    location = models.ForeignKey(UserLocation, on_delete=models.CASCADE, related_name='sessions')
    
    # Session information
    session_key = models.CharField(max_length=255, unique=True)
    jwt_token_id = models.CharField(max_length=255, unique=True)  # Store JWT JTI claim
    
    # Session status
    is_active = models.BooleanField(default=True)
    login_at = models.DateTimeField(auto_now_add=True)
    last_activity_at = models.DateTimeField(auto_now=True)
    logout_at = models.DateTimeField(null=True, blank=True)
    
    # Session duration (30 days default)
    expires_at = models.DateTimeField()
    
    # Refresh token tracking
    refresh_token_used_count = models.PositiveIntegerField(default=0)
    last_refresh_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = 'User Session'
        verbose_name_plural = 'User Sessions'
        db_table = 'user_sessions'
    
    def __str__(self):
        return f"{self.user.email} - Session {self.session_key[:8]}"
    
    @property
    def is_expired(self):
        return timezone.now() > self.expires_at
    
    def extend_session(self, days=30):
        """Extend session expiry"""
        self.expires_at = timezone.now() + timezone.timedelta(days=days)
        self.save(update_fields=['expires_at'])
    
    def refresh_token_used(self):
        """Track refresh token usage"""
        self.refresh_token_used_count += 1
        self.last_refresh_at = timezone.now()
        self.last_activity_at = timezone.now()
        self.save(update_fields=['refresh_token_used_count', 'last_refresh_at', 'last_activity_at'])
    
    def end_session(self):
        """End the session"""
        self.is_active = False
        self.logout_at = timezone.now()
        self.save(update_fields=['is_active', 'logout_at'])


class LoginAttempt(models.Model):
    """
    Track login attempts for security monitoring
    """
    id = models.AutoField(primary_key=True)
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    # User information (nullable for failed attempts with invalid email)
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True, related_name='login_attempts')
    email_attempted = models.EmailField()
    
    # Attempt information
    ip_address = models.GenericIPAddressField()
    user_agent = models.TextField()
    
    # Result
    is_successful = models.BooleanField(default=False)
    failure_reason = models.CharField(max_length=100, blank=True, null=True, choices=[
        ('invalid_credentials', 'Invalid Credentials'),
        ('account_locked', 'Account Locked'),
        ('account_disabled', 'Account Disabled'),
        ('email_not_verified', 'Email Not Verified'),
        ('device_not_trusted', 'Device Not Trusted'),
        ('location_not_trusted', 'Location Not Trusted'),
        ('multiple_device_login', 'Multiple Device Login Attempt'),
    ])
    
    # Location information
    country = models.CharField(max_length=100, blank=True)
    city = models.CharField(max_length=100, blank=True)
    
    # Timestamp
    attempted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Login Attempt'
        verbose_name_plural = 'Login Attempts'
        db_table = 'login_attempts'
    
    def __str__(self):
        return f"{self.email_attempted} - {'Success' if self.is_successful else 'Failed'} - {self.attempted_at}"


class OTP(models.Model):
    """
    OTP model for two-factor authentication and email/phone verification
    """
    OTP_TYPES = [
        ('email_verification', 'Email Verification'),
        ('phone_verification', 'Phone Verification'),
        ('password_reset', 'Password Reset'),
        ('two_factor', 'Two Factor Authentication'),
        ('organization_invite', 'Organization Invitation'),
    ]
    
    id = models.AutoField(primary_key=True)
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='otps')
    otp_type = models.CharField(max_length=20, choices=OTP_TYPES, default='email_verification')
    otp_hash = models.CharField(max_length=255)  # Store hashed OTP
    expires_at = models.DateTimeField()
    is_used = models.BooleanField(default=False)
    used_at = models.DateTimeField(null=True, blank=True)
    
    # Contact method
    sent_to = models.CharField(max_length=255)  # Email or phone number
    
    # Additional context (e.g., organization_id for invites)
    context_data = models.JSONField(default=dict, blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'OTP'
        verbose_name_plural = 'OTPs'
        db_table = 'otps'
    
    def __str__(self):
        return f"{self.user.email} - {self.otp_type} - {self.created_at}"
    
    def is_expired(self):
        return timezone.now() > self.expires_at
    
    def is_valid(self):
        return not self.is_expired() and not self.is_used
    
    def mark_as_used(self):
        self.is_used = True
        self.used_at = timezone.now()
        self.save(update_fields=['is_used', 'used_at'])
    