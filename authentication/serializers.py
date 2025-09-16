from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer, TokenRefreshSerializer
from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.utils import timezone
from datetime import timedelta
from accounts.models import User, UserRoles, OTP
from utils.crypto_utils import PasswordCrypto
from .utils import OTPManager

User = get_user_model()


class LoginSerializer(TokenObtainPairSerializer):
    """
    Custom login serializer with enhanced validation
    if 2fa is enabled, then user will receive otp code in email 
    """
    email = serializers.EmailField(required=True)
    password = serializers.CharField(required=True, write_only=True)
    
    # Remove username field from parent class
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Remove username field since we use email
        if 'username' in self.fields:
            del self.fields['username']
    
    def validate(self, attrs):
        email = attrs.get('email')
        password_input = attrs.get('password')
        
        if not email or not password_input:
            raise serializers.ValidationError(
                'Email and password are required.'
            )
        
        # Validate email format
        try:
            serializers.EmailField().to_internal_value(email)
        except serializers.ValidationError:
            raise serializers.ValidationError(
                'Please provide a valid email address.'
            )
        
        # Try to decrypt password from frontend, fallback to plain text
        try:
            # First, try to decrypt (for encrypted passwords from frontend)
            password = PasswordCrypto.decrypt_password(password_input)
            attrs['decrypted_password'] = password
        except Exception:
            # If decryption fails, treat as plain text password (for testing/development)
            # Check if it looks like a plain text password (not base64 encoded)
            if ':' not in password_input and len(password_input) < 100:
                # Likely plain text password
                attrs['decrypted_password'] = password_input
            else:
                raise serializers.ValidationError(
                    'Invalid password format. Please ensure password is properly encrypted or use plain text for development.'
                )
        
        # Try to authenticate the user to check credentials
        try:
            user = User.objects.get(email=email)
            
            # Check if 2FA is enabled for this user - if so, we'll handle auth differently
            if user.is_2fa_enabled:
                # Store the user in attrs for the view to use
                attrs['user'] = user
                attrs['requires_2fa'] = True
            
        except User.DoesNotExist:
            # Don't reveal if the user exists or not
            pass
        
        return attrs
    
    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        
        # Add custom claims
        token['email'] = user.email
        token['role'] = user.role.name
        token['full_name'] = user.first_name + ' ' + user.last_name
        
        return token


class RefreshTokenSerializer(TokenRefreshSerializer):
    """
    Custom refresh token serializer
    """
    refresh = serializers.CharField(required=True)
    
    def validate(self, attrs):
        data = super().validate(attrs)
        data['refresh'] = attrs.get('refresh')
        return data



class RegisterSerializer(serializers.ModelSerializer):
    """
    Registration serializer - defaults to practice_manager role
    """
    email = serializers.EmailField(required=True)
    password = serializers.CharField(write_only=True, required=True)
    first_name = serializers.CharField(required=True, max_length=30)
    last_name = serializers.CharField(required=True, max_length=30)
    # optional middle name
    middle_name = serializers.CharField(required=False, max_length=30, allow_blank=True)
    
    class Meta:
        model = User
        fields = (
            'email', 'password', 'first_name', 
            'middle_name', 'last_name'
        )
    
    def validate_email(self, value):
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError("User with this email already exists.")
        return value
    
    def validate_password(self, value):
        """
        Decrypt and validate password
        """
        try:
            # First, try to decrypt (for encrypted passwords from frontend)
            decrypted_password = PasswordCrypto.decrypt_password(value)
            
            # Validate password strength
            validate_password(decrypted_password)
            
            return value  # Return encrypted password for storage processing
        except Exception:
            # If decryption fails, treat as plain text password (for testing/development)
            # Check if it looks like a plain text password (not base64 encoded)
            if ':' not in value and len(value) < 100:
                # Likely plain text password - validate strength
                try:
                    validate_password(value)
                    return value  # Return plain password for processing
                except ValidationError:
                    raise serializers.ValidationError(
                        'Password does not meet strength requirements.'
                    )
            else:
                raise serializers.ValidationError(
                    'Invalid password format or weak password.'
                )
    
    def create(self, validated_data):
        # Get or create practice_manager role
        practice_manager_role, created = UserRoles.objects.get_or_create(
            name=UserRoles.PRACTICE_MANAGER,
            defaults={
                'display_name': 'Practice Manager',
                'description': 'Default role for new registrations. Can create organizations and manage practice operations.'
            }
        )
        
        password = validated_data['password']
        
        # Check if password is encrypted or plain text
        if ':' in password and len(password) > 50:
            # Likely encrypted password - use the encrypted password method
            user = User.objects.create_user_with_encrypted_password(
                email=validated_data['email'],
                encrypted_password=password,
                first_name=validated_data['first_name'],
                middle_name=validated_data.get('middle_name', ''),
                last_name=validated_data['last_name'],
                role=practice_manager_role
            )
        else:
            # Plain text password - use standard create_user method
            user = User.objects.create_user(
                email=validated_data['email'],
                password=password,
                first_name=validated_data['first_name'],
                middle_name=validated_data.get('middle_name', ''),
                last_name=validated_data['last_name'],
                role=practice_manager_role
            )
        
        return user


class PasswordResetRequestSerializer(serializers.Serializer):
    """
    Password reset request serializer
    """
    email = serializers.EmailField(required=True)
    
    def validate_email(self, value):
        """
        Validate that user exists with this email
        """
        try:
            User.objects.get(email=value)
        except User.DoesNotExist:
            # Don't reveal if email exists or not for security
            pass
        return value


class PasswordResetConfirmSerializer(serializers.Serializer):
    """
    Password reset confirmation serializer
    """
    email = serializers.EmailField(required=True)
    otp_code = serializers.CharField(required=True, min_length=6, max_length=6)
    new_password = serializers.CharField(required=True, write_only=True)
    
    def validate(self, attrs):
        """
        Validate password confirmation and strength
        """
        new_password = attrs.get('new_password')
        
        # Validate password strength
        try:
            validate_password(new_password)
        except ValidationError as e:
            raise serializers.ValidationError({
                'new_password': list(e.messages)
            })
        
        return attrs


class ChangePasswordSerializer(serializers.Serializer):
    """
    Serializer for changing password
    """
    old_password = serializers.CharField(required=True)
    new_password = serializers.CharField(required=True)

    def validate(self, attrs):
        # Decrypt passwords
        try:
            old_password = PasswordCrypto.decrypt_password(attrs['old_password'])
            new_password = PasswordCrypto.decrypt_password(attrs['new_password'])
            
            attrs['decrypted_old_password'] = old_password
            attrs['decrypted_new_password'] = new_password
            
        except Exception as e:
            raise serializers.ValidationError("Invalid password format.")
        
        # Validate password strength
        try:
            validate_password(new_password)
        except ValidationError as e:
            raise serializers.ValidationError(str(e))
        
        return attrs

    def validate_old_password(self, value):
        try:
            # Decrypt old password
            decrypted_password = PasswordCrypto.decrypt_password(value)
            user = self.context['request'].user
            if not user.check_password(decrypted_password):
                raise serializers.ValidationError("Old password is incorrect.")
        except Exception as e:
            raise serializers.ValidationError("Invalid password format.")
        return value


class EmailVerificationSerializer(serializers.Serializer):
    """
    Serializer for email verification
    """
    email = serializers.EmailField(required=True)
    otp = serializers.CharField(required=True, max_length=6, min_length=6)
    
    def validate(self, attrs):
        email = attrs.get('email')
        otp_code = attrs.get('otp')
        
        # Check if user exists
        try:
            user = User.objects.get(email=email, is_active=True)
        except User.DoesNotExist:
            raise serializers.ValidationError({"email": "User with this email does not exist."})
        
        # Check if email is already verified
        if user.is_email_verified:
            raise serializers.ValidationError({"email": "Email is already verified."})
        
        # Verify OTP    
        is_valid, message = OTPManager.verify_otp(user, otp_code, 'email_verification')
        
        if not is_valid:
            raise serializers.ValidationError({"otp": message})
        
        # Store user and validated data for the view
        attrs['user'] = user
        return attrs


class ResendVerificationSerializer(serializers.Serializer):
    """
    Serializer for resending verification email
    """
    email = serializers.EmailField(required=True)

    def validate_email(self, value):
        user = User.objects.filter(email=value, is_active=True).first()
        if not user:
            raise serializers.ValidationError("User with this email does not exist.")
        if user.is_email_verified:
            raise serializers.ValidationError("Email is already verified.")
        return value
    
    def validate(self, attrs):
        email = attrs.get('email')
        user = User.objects.get(email=email, is_active=True)
        attrs['user'] = user
        return attrs


class LogoutSerializer(serializers.Serializer):
    """
    Logout serializer
    """
    refresh_token = serializers.CharField(required=False)
    logout_all_devices = serializers.BooleanField(default=False)


# SSO Serializers (for future implementation)
class SSOLoginSerializer(serializers.Serializer):
    """
    SSO login serializer for future implementation
    """
    provider = serializers.ChoiceField(choices=[
        ('google', 'Google'),
        ('microsoft', 'Microsoft'),
        ('saml', 'SAML')
    ])
    access_token = serializers.CharField(required=False)  # For OAuth providers
    saml_response = serializers.CharField(required=False)  # For SAML
    
    def validate(self, attrs):
        provider = attrs.get('provider')
        access_token = attrs.get('access_token')
        saml_response = attrs.get('saml_response')
        
        if provider in ['google', 'microsoft'] and not access_token:
            raise serializers.ValidationError(
                f"Access token is required for {provider} login."
            )
        
        if provider == 'saml' and not saml_response:
            raise serializers.ValidationError(
                "SAML response is required for SAML login."
            )
        
        return attrs


class DeviceManagementSerializer(serializers.Serializer):
    """
    Device management serializer
    """
    device_id = serializers.CharField(required=True)
    action = serializers.ChoiceField(choices=[
        ('trust', 'Trust Device'),
        ('remove', 'Remove Device'),
        ('rename', 'Rename Device')
    ])
    device_name = serializers.CharField(required=False)  # For rename action
    
    def validate(self, attrs):
        action = attrs.get('action')
        device_name = attrs.get('device_name')
        
        if action == 'rename' and not device_name:
            raise serializers.ValidationError(
                "Device name is required for rename action."
            )
        
        return attrs


class LocationVerificationSerializer(serializers.Serializer):
    """
    Location verification serializer
    """
    email = serializers.EmailField(required=True)
    otp_code = serializers.CharField(required=True, min_length=6, max_length=6)
    temporary_token = serializers.CharField(required=True)
    trust_location = serializers.BooleanField(default=True)


class SessionManagementSerializer(serializers.Serializer):
    """
    Session management serializer
    """
    session_id = serializers.IntegerField(required=True)
    action = serializers.ChoiceField(choices=[
        ('end', 'End Session'),
        ('extend', 'Extend Session')
    ])


class SecuritySettingsSerializer(serializers.Serializer):
    """
    Security settings serializer
    """
    enable_two_factor = serializers.BooleanField(default=False)
    trusted_devices_only = serializers.BooleanField(default=False)
    session_timeout_days = serializers.IntegerField(min_value=1, max_value=90, default=30)
    suspicious_activity_alerts = serializers.BooleanField(default=True)


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    """
    Custom token serializer for login with enhanced security features
    """
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Add additional fields for device tracking
        self.fields['device_info'] = serializers.JSONField(required=False)
        self.fields['location_info'] = serializers.JSONField(required=False)

    def validate(self, attrs):
        # Standard JWT validation
        data = super().validate(attrs)
        
        # Add user information to the response
        user = self.user
        data.update({
            'user': {
                'id': user.id,
                'uuid': str(user.uuid),
                'email': user.email,
                'first_name': user.first_name,
                'last_name': user.last_name,
                'role': user.role.name,
                'role_display': user.role.display_name,
                'is_email_verified': user.is_email_verified,
                'primary_organization': None
            }
        })
        
        # Add primary organization info if exists
        primary_org = user.get_primary_organization()
        if primary_org:
            data['user']['primary_organization'] = {
                'id': primary_org.id,
                'name': primary_org.name,
                'organization_type': primary_org.organization_type
            }
        
        return data


class ForgotPasswordSerializer(serializers.Serializer):
    """
    Serializer for forgot password request
    """
    email = serializers.EmailField(required=True)

    def validate(self, attrs):
        email = attrs.get('email')
        user = User.objects.filter(email=email, is_active=True).first()
        if not user:
            raise serializers.ValidationError("User with this email does not exist.")
        # add user to validated data
        attrs['user'] = user
        return attrs

class VerifyOTPSerializer(serializers.Serializer):
    """
    Serializer for verifying any OTP type
    """
    email = serializers.EmailField(required=True)
    otp = serializers.CharField(required=True, max_length=6, min_length=6)
    otp_type = serializers.ChoiceField(choices=[
        ('email_verification', 'Email Verification'),
        ('phone_verification', 'Phone Verification'),
        ('password_reset', 'Password Reset'),
        ('two_factor', 'Two Factor Authentication'),
        ('organization_invite', 'Organization Invitation'),
    ], required=True)
    
    def validate(self, attrs):
        email = attrs.get('email')
        otp_code = attrs.get('otp')
        otp_type = attrs.get('otp_type')
        
        # Check if user exists
        try:
            user = User.objects.get(email=email, is_active=True)
        except User.DoesNotExist:
            raise serializers.ValidationError({"email": "User with this email does not exist."})
        
        # Verify OTP using OTPManager
        is_valid, message = OTPManager.verify_otp(user, otp_code, otp_type)
        
        if not is_valid:
            raise serializers.ValidationError({"otp": message})
        
        # Store user and validated data for the view
        attrs['user'] = user
        attrs['otp_record'] = OTP.objects.get(
            user=user,
            otp_type=otp_type,
            otp_hash=OTPManager.hash_otp(otp_code),
            is_used=True  # It was marked as used by verify_otp
        )
        
        return attrs


class ResendOTPSerializer(serializers.Serializer):
    """
    Serializer for resending any OTP type
    """
    email = serializers.EmailField(required=True)
    otp_type = serializers.ChoiceField(choices=[
        ('email_verification', 'Email Verification'),
        ('phone_verification', 'Phone Verification'),
        ('password_reset', 'Password Reset'),
        ('two_factor', 'Two Factor Authentication'),
        ('organization_invite', 'Organization Invitation'),
    ], required=True)
    
    def validate(self, attrs):
        email = attrs.get('email')
        otp_type = attrs.get('otp_type')
        
        try:
            user = User.objects.get(email=email, is_active=True)
        except User.DoesNotExist:
            raise serializers.ValidationError({"email": "User with this email does not exist."})
        
        # For email verification, check if email is already verified
        if otp_type == 'email_verification' and user.is_email_verified:
            raise serializers.ValidationError({"email": "Email is already verified."})
        
        # Store user in validated data for the view
        attrs['user'] = user
        return attrs


class ResetPasswordSerializer(serializers.Serializer):
    """
    Serializer for resetting password with OTP
    """
    email = serializers.EmailField(required=True)
    otp_code = serializers.CharField(required=True, max_length=6, min_length=6)
    new_password = serializers.CharField(required=True)

    def validate(self, attrs):
        email = attrs.get('email')
        otp_code = attrs.get('otp_code')
        
        # Check if user exists
        try:
            user = User.objects.get(email=email, is_active=True)
        except User.DoesNotExist:
            raise serializers.ValidationError({"email": "User with this email does not exist."})
        
        # Validate otp code
        otp_record = OTP.objects.filter(
            user=user,
            otp_hash=OTPManager.hash_otp(otp_code), 
            otp_type='password_reset'
        ).first()
        if not otp_record:
            raise serializers.ValidationError({"otp_code": "Invalid OTP code."})
        
        # Validate otp code is not used
        if otp_record.is_used:
            raise serializers.ValidationError({"otp_code": "OTP code has already been used."})
        
        # Validate otp code is not expired
        if otp_record.expires_at < timezone.now():
            raise serializers.ValidationError({"otp_code": "OTP code has expired."})
        
        # add user and otp record to validated data
        attrs['user'] = user
        attrs['otp_record'] = otp_record
        
        # Handle password decryption
        if ':' in attrs['new_password'] and len(attrs['new_password']) > 50:
            # Likely encrypted password - use the encrypted password method
            attrs['decrypted_new_password'] = PasswordCrypto.decrypt_password(attrs['new_password'])
        else:
            # Plain text password - only for testing/development
            attrs['decrypted_new_password'] = attrs['new_password']

        # Validate password strength
        try:
            validate_password(attrs['decrypted_new_password'])
        except ValidationError as e:
            raise serializers.ValidationError({"new_password": str(e)})
        
        return attrs


class UserInfoSerializer(serializers.ModelSerializer):
    """
    Serializer for user information
    """
    role_display = serializers.CharField(source='role.display_name', read_only=True)
    full_name = serializers.CharField(read_only=True)
    organizations = serializers.SerializerMethodField()
    primary_organization = serializers.SerializerMethodField()
    
    class Meta:
        model = User
        fields = [
            'id', 'uuid', 'email', 'first_name', 'middle_name', 'last_name',
            'full_name', 'role', 'role_display', 'is_email_verified',
            'last_login', 'created_at', 'organizations', 'primary_organization', 'is_2fa_enabled'
        ]
        read_only_fields = ['id', 'uuid', 'email', 'last_login', 'created_at']
    
    def get_organizations(self, obj):
        """Get user's organizations with membership details"""
        memberships = obj.organization_memberships.filter(is_active=True).select_related('organization')
        return [
            {
                'id': membership.organization.id,
                'name': membership.organization.name,
                'organization_type': membership.organization.organization_type,
                'member_role': membership.member_role,
                'status': membership.status,
                'is_primary': membership.is_primary
            }
            for membership in memberships
        ]
    
    def get_primary_organization(self, obj):
        """Get user's primary organization"""
        primary_org = obj.get_primary_organization()
        if primary_org:
            return {
                'id': primary_org.id,
                'name': primary_org.name,
                'organization_type': primary_org.organization_type
            }
        return None


class LocationOTPSerializer(serializers.Serializer):
    """
    Serializer for location OTP verification
    """
    otp = serializers.CharField(required=True, max_length=6)
    device_id = serializers.CharField(required=True)


class ForceLogoutSerializer(serializers.Serializer):
    """
    Serializer for forcing logout from other devices
    """
    password = serializers.CharField(required=True)

    def validate_password(self, value):
        try:
            # Decrypt password
            decrypted_password = PasswordCrypto.decrypt_password(value)
            user = self.context['request'].user
            if not user.check_password(decrypted_password):
                raise serializers.ValidationError("Password is incorrect.")
        except Exception as e:
            raise serializers.ValidationError("Invalid password format.")
        return value 