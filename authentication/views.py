from rest_framework import status, generics, permissions
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken, TokenError
from rest_framework_simplejwt.views import TokenRefreshView
from django.utils import timezone
from datetime import timedelta
from django.conf import settings
from utils.api_response import APIResponseBuilder
from django.contrib.auth import authenticate, get_user_model
import uuid
from authentication.permissions import HasRoles

from .serializers import (
    LoginSerializer, RegisterSerializer, ForgotPasswordSerializer,
    ResetPasswordSerializer, EmailVerificationSerializer, RefreshTokenSerializer,
    LogoutSerializer, UserInfoSerializer
)
from accounts.models import User, OTP, UserRoles, UserSession
from utils.email_utils import send_verification_email, send_password_reset_email, send_welcome_email, send_password_reset_success_email, send_twofa_verification_email
from .utils import (
    DeviceTracker, LocationTracker, SessionManager, 
    AuthenticationTracker, OTPManager, get_client_ip
)
import logging

logger = logging.getLogger(__name__)
from accounts.serializers import SessionSerializer, UserSerializer, OrganizationListSerializer
from authentication.serializers import ResendVerificationSerializer, VerifyOTPSerializer, ResendOTPSerializer

User = get_user_model()


class CustomTokenObtainPairView(APIView):
    """
    Custom login view with device tracking and location monitoring
    
    If 2FA is enabled for the user, sends an OTP via email for verification
    before completing the login process and issuing tokens.
    """
    serializer_class = LoginSerializer
    permission_classes = [permissions.AllowAny]
    
    def post(self, request, *args, **kwargs):
        try:
            serializer = self.serializer_class(data=request.data)
            
            try:
                if not serializer.is_valid():
                    return APIResponseBuilder.error(
                        message="Invalid credentials provided",
                        errors="Invalid data",
                        status_code=status.HTTP_400_BAD_REQUEST
                    )
                
                email = serializer.validated_data.get('email')
                password = serializer.validated_data.get('decrypted_password')  # Use decrypted password
                ip_address = get_client_ip(request)
                
                # Check if this login requires 2FA verification (serializer identified user with 2FA enabled)
                if serializer.validated_data.get('requires_2fa'):
                    user = serializer.validated_data.get('user')
                    
                    # Before sending OTP, first verify the password is correct
                    if not user.check_password(password):
                        AuthenticationTracker.log_login_attempt(
                            user, email, request, False, 'invalid_credentials'
                        )
                        return APIResponseBuilder.error(
                            message="Invalid email or password",
                            status_code=status.HTTP_401_UNAUTHORIZED
                        )
                    
                    # Generate and send OTP for 2FA
                    otp_code, otp_record = OTPManager.create_otp(
                        user=user,
                        otp_type='two_factor',
                        sent_to=user.email,
                        expiry_minutes=10
                    )
                    
                    # Send OTP email
                    # Note: You would need to implement this email function
                    send_twofa_verification_email(user, otp_code)
                    
                    # Return response indicating 2FA is required
                    return APIResponseBuilder.success(
                        message="Two-factor authentication required. An OTP has been sent to your email.",
                        data={
                            'requires_verification': True,
                            'verification_type': 'two_factor',
                            'email': email,
                            'expires_in_minutes': 10
                        },
                        status_code=status.HTTP_202_ACCEPTED  # 202 Accepted - the request is being processed
                    )
                
                # Check rate limiting
                rate_limit_check = AuthenticationTracker.check_rate_limiting(email, ip_address)
                if not rate_limit_check['allowed']:
                    AuthenticationTracker.increment_rate_limiting(email, ip_address)
                    return APIResponseBuilder.error(
                        message=rate_limit_check['message'],
                        status_code=status.HTTP_429_TOO_MANY_REQUESTS
                    )
                
                # Try to get user
                try:
                    user = User.objects.get(email=email)
                except User.DoesNotExist:
                    user = None
                
                # Authenticate user (use username since EMAIL is the USERNAME_FIELD)
                authenticated_user = authenticate(request, username=email, password=password)
                
                if not authenticated_user:
                    # Log failed attempt
                    AuthenticationTracker.log_login_attempt(
                        user, email, request, False, 'invalid_credentials'
                    )
                    AuthenticationTracker.increment_rate_limiting(email, ip_address)
                    
                    return APIResponseBuilder.error(
                        message="Invalid email or password",
                        status_code=status.HTTP_401_UNAUTHORIZED
                    )
                
                # Check if account is locked
                if authenticated_user.is_account_locked:
                    AuthenticationTracker.log_login_attempt(
                        authenticated_user, email, request, False, 'account_locked'
                    )
                    return APIResponseBuilder.error(
                        message="Account is temporarily locked due to multiple failed login attempts",
                        status_code=status.HTTP_423_LOCKED
                    )
                
                # Check if email is verified
                if not authenticated_user.is_email_verified:
                    AuthenticationTracker.log_login_attempt(
                        authenticated_user, email, request, False, 'email_not_verified'
                    )
                    # send verification email
                    # generate otp
                    otp_code, otp_record = OTPManager.create_otp(authenticated_user, 'email_verification', authenticated_user.email)
                    # send otp to user's email for verification
                    send_verification_email(authenticated_user, otp_code)
                    return APIResponseBuilder.error(
                        message="Please verify your email address before logging in",
                        errors={'is_email_verified': authenticated_user.is_email_verified},
                        status_code=status.HTTP_403_FORBIDDEN
                    )
                
                # Track device and location
                device, device_created = DeviceTracker.get_or_create_device(authenticated_user, request)
                location, location_created = LocationTracker.get_or_create_location(
                    authenticated_user, device, request
                )
                
                # Check device restrictions (2 device limit)
                # Count active sessions from OTHER devices (not same device)
                other_devices_count = UserSession.objects.filter(
                    user=authenticated_user,
                    is_active=True,
                    expires_at__gt=timezone.now()
                ).exclude(device=device).values('device').distinct().count()
                
                # If user already has 2 DIFFERENT devices active, reject the login
                if other_devices_count >= 2:
                    AuthenticationTracker.log_login_attempt(
                        authenticated_user, email, request, False, 'concurrent_device_limit'
                    )
                    
                    return APIResponseBuilder.error(
                        message="Maximum concurrent login limit exceeded. You can only be logged in from 2 devices at the same time.",
                        status_code=status.HTTP_409_CONFLICT
                    )
                
                # # Check location restrictions
                # location_check = LocationTracker.check_location_restrictions(authenticated_user, location)
                # if not location_check['allowed']:
                #     if location_check.get('requires_verification'):
                #         # Send OTP for location verification
                #         otp_code, otp_record = OTPManager.create_otp(
                #             authenticated_user, 'two_factor', authenticated_user.email
                #         )
                        
                #         # Send OTP email
                #         send_email(
                #             subject="Security Alert - New Login Location",
                #             template="emails/security_alert.html",
                #             context={
                #                 'user': authenticated_user,
                #                 'otp_code': otp_code,
                #                 'location': f"{location.city}, {location.country}",
                #                 'device': device.device_name,
                #                 'ip_address': ip_address
                #             },
                #             to_email=authenticated_user.email
                #         )
                        
                #         return APIResponseBuilder.error(
                #             message=location_check['message'],
                #             status_code=status.HTTP_202_ACCEPTED
                #         )
                #     else:
                #         AuthenticationTracker.log_login_attempt(
                #             authenticated_user, email, request, False, location_check['reason']
                #         )
                #         return APIResponseBuilder.error(
                #             message=location_check['message'],
                #             status_code=status.HTTP_403_FORBIDDEN
                #         )
                
                # Generate JWT tokens
                refresh = RefreshToken.for_user(authenticated_user)
                access_token = refresh.access_token
                
                # Get refresh token's JTI for session tracking
                refresh_jti = refresh.payload.get('jti')
                
                # Create session record using refresh token's JTI
                session = SessionManager.create_session(
                    authenticated_user, device, location, refresh_jti
                )
                
                # Generate unique JTI for access token
                access_jti = str(uuid.uuid4())

                organization_uuid = authenticated_user.organization_memberships.filter(is_active=True).first().organization.uuid if authenticated_user.organization_memberships.filter(is_active=True).first() else None
                
                # Add custom claims to access token
                access_token['device_id'] = device.device_id
                access_token['session_key'] = session.session_key  # Use session's generated key
                access_token['jti'] = access_jti  # Add unique JTI for access token
                access_token['user_uuid'] = str(authenticated_user.uuid)
                access_token['role'] = authenticated_user.role.name
                access_token['organization_uuid'] = str(organization_uuid) if organization_uuid else None
                
                # End other sessions if single-device login is enabled
                if getattr(settings, 'DEVICE_TRACKING', {}).get('ENABLE_SINGLE_DEVICE_LOGIN', True):
                    SessionManager.end_other_sessions(authenticated_user, session.id)
                
                # Update device and location trust status for first-time logins
                if device_created or not device.is_trusted:
                    device.is_trusted = True
                    device.save()
                
                if location_created or not location.is_trusted:
                    location.is_trusted = True
                    location.save()
                
                # Update user's last login
                authenticated_user.last_login = timezone.now()
                authenticated_user.save()
                
                # Log successful attempt
                AuthenticationTracker.log_login_attempt(
                    authenticated_user, email, request, True
                )
                
                # Prepare response data
                user_data = UserSerializer(authenticated_user).data
                user_data['role'] = {
                    'name': authenticated_user.role.name,
                    'display_name': authenticated_user.role.display_name,
                    'is_2fa_enabled': authenticated_user.is_2fa_enabled
                }
                
                response_data = {
                    'access': str(access_token),
                    'refresh': str(refresh),
                    'user': user_data,
                    'session': {
                        'id': session.id,
                        'expires_at': session.expires_at,
                        'device': {
                            'id': device.id,
                            'name': device.device_name,
                            'type': device.device_type,
                            'is_new': device_created
                        },
                        'location': {
                            'city': location.city,
                            'country': location.country,
                            'is_new': location_created
                        }
                    }
                }
                
                return APIResponseBuilder.success(
                    message="Login successful",
                    data=response_data,
                    status_code=status.HTTP_200_OK
                )
                
            except Exception as e:
                return APIResponseBuilder.error(
                    message="An error occurred during login",
                    errors={'error': str(e)},
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
                )
            
        except Exception as e:
            return APIResponseBuilder.error(
                message="An error occurred during login",
                errors={'error': str(e)},
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class CustomTokenRefreshView(TokenRefreshView):
    """
    Custom token refresh view with session tracking
    
    Token Refresh Behavior:
    - Access tokens: 1 hour lifetime, generated fresh on each refresh
    - Refresh tokens: 30 days lifetime, same token reused (no rotation)
    - Blacklisting: Only occurs during logout or security issues, NOT during refresh
    - Session tracking: Updates session activity and refresh count
    """
    serializer_class = RefreshTokenSerializer
    permission_classes = [permissions.AllowAny]
    
    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        
        try:
            if not serializer.is_valid():
                return APIResponseBuilder.error(
                    message="Invalid refresh token",
                    errors="Invalid data",
                    status_code=status.HTTP_400_BAD_REQUEST
                )
            
            refresh_token = serializer.validated_data['refresh']
            
            try:
                # Decode the refresh token to get user info and JTI
                refresh = RefreshToken(refresh_token)
                user_id = refresh.payload.get('user_id')
                refresh_jti = refresh.payload.get('jti')
                
                if not user_id or not refresh_jti:
                    return APIResponseBuilder.error(
                        message="Invalid refresh token format",
                        status_code=status.HTTP_401_UNAUTHORIZED
                    )
                
                try:
                    user = User.objects.get(id=user_id)
                except User.DoesNotExist:
                    return APIResponseBuilder.error(
                        message="User not found",
                        status_code=status.HTTP_401_UNAUTHORIZED
                    )
                
                # Find the session associated with this refresh token's JTI
                session = UserSession.objects.filter(
                    user=user,
                    jwt_token_id=refresh_jti,
                    is_active=True
                ).first()
                
                if not session:
                    return APIResponseBuilder.error(
                        message="Session not found or expired",
                        status_code=status.HTTP_401_UNAUTHORIZED
                    )
                
                # Check if session is expired
                if session.is_expired:
                    session.end_session()
                    return APIResponseBuilder.error(
                        message="Session has expired. Please login again.",
                        status_code=status.HTTP_401_UNAUTHORIZED
                    )
                
                # Check if user account is still active and not locked
                if not user.is_active or user.is_account_locked:
                    session.end_session()
                    return APIResponseBuilder.error(
                        message="Account is no longer active",
                        status_code=status.HTTP_401_UNAUTHORIZED
                    )
                
                # Generate new access token
                new_access_token = refresh.access_token
                
                # Generate new JTI for the access token
                access_jti = str(uuid.uuid4())
                
                # Add custom claims to access token
                new_access_token['device_id'] = session.device.device_id
                new_access_token['session_key'] = session.session_key
                new_access_token['jti'] = access_jti
                new_access_token["user_uuid"] = str(user.uuid)
                new_access_token["role"] = (
                    user.role.name if hasattr(user, "role") else None
                )

                # Optional: include organization UUID if needed
                organization_membership = user.organization_memberships.filter(
                    is_active=True
                ).first()
                new_access_token["organization_uuid"] = (
                    str(organization_membership.organization.uuid)
                    if organization_membership
                    else None
                )                
                # Update session tracking
                session.refresh_token_used()
                
                # Extend session if needed
                SessionManager.extend_session_if_needed(session)
                
                # Update user's last activity
                user.last_login = timezone.now()
                user.save(update_fields=['last_login'])
                
                return APIResponseBuilder.success(
                    message="Token refreshed successfully",
                    data={
                        'access': str(new_access_token),
                        'refresh': refresh_token,  # Keep using the original refresh token
                        'session': {
                            'expires_at': session.expires_at,
                            'refresh_count': session.refresh_token_used_count
                        }
                    },
                    status_code=status.HTTP_200_OK
                )
                
            except TokenError as e:
                # Handle specific token errors
                error_message = "Invalid or expired refresh token"
                if "blacklisted" in str(e).lower():
                    error_message = "Refresh token has been blacklisted"
                elif "expired" in str(e).lower():
                    error_message = "Refresh token has expired"
                    
                return APIResponseBuilder.error(
                    message=error_message,
                    status_code=status.HTTP_401_UNAUTHORIZED
                )
                
        except Exception as e:
            return APIResponseBuilder.error(
                message="An error occurred during token refresh",
                errors={'error': str(e)},
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class ForceLogoutAllDevicesView(APIView):
    """
    Force logout from all devices to allow single-device login
    """
    permission_classes = [permissions.IsAuthenticated]
    
    def post(self, request):
        try:
            user = request.user
            
            # End all active sessions - this will make all associated tokens invalid
            # because the middleware now validates session status
            SessionManager.end_other_sessions(user)
            
            return APIResponseBuilder.success(
                message="Successfully logged out from all devices",
                status_code=status.HTTP_200_OK
            )
        
        except Exception as e:
            return APIResponseBuilder.error(
                message="An error occurred",
                errors=str(e),
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class LogoutView(APIView):
    """
    Logout and end current session
    """
    permission_classes = [permissions.IsAuthenticated]
    
    def post(self, request):
        try:
            refresh_token = request.data.get('refresh_token')
            print(f"Refresh Token: {refresh_token}")
            
            if refresh_token:
                try:
                    # Decode refresh token to get JTI
                    token = RefreshToken(refresh_token)
                    print(f"Token: {token}")
                    refresh_jti = token.payload.get('jti')
                    print(f"Refresh JTI: {refresh_jti}")
                    
                    if refresh_jti:
                        # Find and end the session using refresh token's JTI
                        session = UserSession.objects.filter(
                            user=request.user,
                            jwt_token_id=refresh_jti,
                            is_active=True
                        ).first()
                        
                        if session:
                            session.end_session()
                            print(f"Session ended for JTI: {refresh_jti}")
                        else:
                            print(f"No active session found for JTI: {refresh_jti}")
                    
                    # Blacklist the refresh token
                    token.blacklist()
                    print(f"Token blacklisted successfully")
                    
                except TokenError as e:
                    print(f"Token Error: {str(e)} - either invalid or already blacklisted")
                    # Token is invalid or already blacklisted, but we can still try to end sessions
                    # End any active session for the user as fallback
                    fallback_session = UserSession.objects.filter(
                        user=request.user,
                        is_active=True
                    ).first()
                    if fallback_session:
                        fallback_session.end_session()
                        print(f"Fallback: Ended session {fallback_session.id}")
                except Exception as e:
                    print(f"Unexpected error during token processing: {str(e)}")
                    # Still try to end user sessions as fallback
                    fallback_session = UserSession.objects.filter(
                        user=request.user,
                        is_active=True
                    ).first()
                    if fallback_session:
                        fallback_session.end_session()
            else:
                # End all sessions for the user
                session = UserSession.objects.filter(
                    user=request.user,
                    is_active=True
                ).first()
                print(f"Session: {session}")
                if session:
                    session.end_session()
                # SessionManager.end_other_sessions(request.user)
            
            return APIResponseBuilder.success(
                message="Logout successful",
                status_code=status.HTTP_200_OK
            )
            
        except Exception as e:
            return APIResponseBuilder.error(
                message="An error occurred during logout",
                errors=str(e),
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class UserSessionsView(APIView):
    """
    Get user's active sessions
    """
    permission_classes = [permissions.IsAuthenticated, HasRoles]
    required_roles = [UserRoles.SUPERADMIN]
    
    def get(self, request):
        try:
            sessions = UserSession.objects.filter(
                is_active=True,
                expires_at__gt=timezone.now()
            ).select_related('device', 'location', 'user__role').prefetch_related(
                'user__organization_memberships__organization'
            )
            
            sessions_data = []
            current_device_id = DeviceTracker.generate_device_fingerprint(request)
            
            for session in sessions:
                # Get organization details for the user
                organization_details = None
                if session.user.role.name != 'superadmin':
                    organization_membership = session.user.organization_memberships.filter(is_active=True).first()
                    if organization_membership:
                        organization_details = {
                            'uuid': str(organization_membership.organization.uuid),
                            'name': organization_membership.organization.name,
                            'organization_type': organization_membership.organization.organization_type,
                            'email': organization_membership.organization.email,
                            'phone': organization_membership.organization.phone,
                            'city': organization_membership.organization.city,
                            'state': organization_membership.organization.state,
                            'country': organization_membership.organization.country,
                            'membership': {
                                'status': organization_membership.status,
                                'is_primary': organization_membership.is_primary,
                                'employee_id': organization_membership.employee_id,
                                'department': organization_membership.department,
                                'job_title': organization_membership.job_title,
                                'joined_at': organization_membership.joined_at,
                            }
                        }
                
                sessions_data.append({
                    'id': session.id,
                    'uuid': session.uuid,
                    'user': {
                        'uuid': session.user.uuid,
                        'email': session.user.email,
                        'first_name': session.user.first_name,
                        'last_name': session.user.last_name,
                    },
                    'role': {
                        'name': session.user.role.name,
                        'display_name': session.user.role.display_name
                    },
                    'organization': organization_details,
                    'device': {
                        'name': session.device.device_name,
                        'type': session.device.device_type,
                        'browser': session.device.browser_name,
                        'os': session.device.operating_system,
                        'is_current': session.device.device_id == current_device_id
                    },
                    'location': {
                        'city': session.location.city,
                        'country': session.location.country,
                        'ip_address': session.location.ip_address,
                    },
                    'login_at': session.login_at,
                    'last_activity_at': session.last_activity_at,
                    'expires_at': session.expires_at,
                })
            
            return APIResponseBuilder.success(
                data={
                    'sessions': sessions_data,
                    'max_concurrent_devices': 2,
                    'current_active_sessions': len(sessions_data)
                },
                message="Sessions retrieved successfully"
            )
        
        except Exception as e:
            return APIResponseBuilder.error(
                message="An error occurred while fetching sessions",
                errors=str(e),
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class EndSessionView(APIView):
    """
    End a specific session
    """
    permission_classes = [permissions.IsAuthenticated, HasRoles]
    required_roles = [UserRoles.SUPERADMIN]
    
    def delete(self, request, uuid):
        try:
            session_uuid = uuid
            
            if not session_uuid:
                return APIResponseBuilder.error(
                    message="Session ID is required",
                    status_code=status.HTTP_400_BAD_REQUEST
                )
            
            session = UserSession.objects.filter(
                uuid=session_uuid,
                is_active=True
            ).first()
            
            if not session:
                return APIResponseBuilder.error(
                    message="Session not found",
                    status_code=status.HTTP_404_NOT_FOUND
                )
            
            session.end_session()
            
            return APIResponseBuilder.success(
                message="Session ended successfully"
            )
        
        except Exception as e:
            return APIResponseBuilder.error(
                message="An error occurred while ending session",
                errors=str(e),
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class LoginView(APIView):
    """User login endpoint"""
    serializer_class = LoginSerializer
    
    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        user = serializer.validated_data['user']
        
        # Generate JWT tokens
        refresh = RefreshToken.for_user(user)
        
        return APIResponseBuilder.success(
            message='Login successful',
            data={
                'user': {
                'uid': user.uid,
                'email': user.email,
                'first_name': user.first_name,
                'last_name': user.last_name,
                'role': user.role,
                'is_email_verified': user.is_email_verified
            },
            'tokens': {
                'access': str(refresh.access_token),
                'refresh': str(refresh)
            }
        })


class RegisterView(APIView):
    """User registration endpoint"""
    permission_classes = [permissions.AllowAny]
    
    def post(self, request, *args, **kwargs):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        user = serializer.save()
        
        try:
            # Generate and send email verification OTP
            otp_code, otp_record = OTPManager.create_otp(
                user=user,
                otp_type='email_verification',
                sent_to=user.email,
                expiry_minutes=10
            )
            # print(f"OTP Code: {otp_code} only for testing")
            # Send verification email with OTP
            email_sent = send_verification_email(user, otp_code, expiry_minutes=10)
            
            if not email_sent:
                # remove otp record
                otp_record.delete()
                # roll back the user creation
                user.delete()
                # If email sending fails, still return success but log the error
                raise Exception(f"Failed to send verification email to {user.email}")
            
            return APIResponseBuilder.success(
                message='Registration successful! Please check your email for a verification code.',
                data={
                    'user': {
                        'uid': user.uuid,
                        'email': user.email,
                        'first_name': user.first_name,
                        'last_name': user.last_name,
                        'role': user.role.name if user.role else None,
                        'is_email_verified': user.is_email_verified
                    },
                    'verification_info': {
                        'email_sent': email_sent,
                        'expires_in_minutes': 10
                    }
                },
                status_code=status.HTTP_201_CREATED
            )
            
        except Exception as e:
            logger.error(f"Error during registration for {user.email}: {str(e)}")
            return APIResponseBuilder.error(
                errors=str(e),
                message="Registration completed but there was an issue sending the verification email. Please use the resend verification option.",
                status_code=status.HTTP_201_CREATED  # User was created successfully
            )
        
    
class RefreshTokenView(APIView):
    """Refresh token endpoint"""
    serializer_class = RefreshTokenSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        return APIResponseBuilder.success(
            message='Token refreshed successfully',
            data={
                'tokens': {
                'access': str(serializer.validated_data['access']),
                'refresh': str(serializer.validated_data['refresh'])
            }
        }, status_code=status.HTTP_200_OK)

class ForgotPasswordView(APIView):
    """Forgot password endpoint"""
    permission_classes = [permissions.AllowAny]
    
    def post(self, request):
        try:
            serializer = ForgotPasswordSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            
            user = serializer.validated_data['user']
            
            # Create password reset token
            expiry_minutes = 2
            otp_code, otp_record = OTPManager.create_otp(
                user=user,
                otp_type='password_reset',
                sent_to=user.email,
                expiry_minutes=expiry_minutes
            )

            # Send password reset email
            email_sent = send_password_reset_email(user, otp_code, expiry_minutes=expiry_minutes)
            if not email_sent:
                return APIResponseBuilder.error(message="Failed to send password reset email. Please try again later.", errors=serializer.errors, status_code=status.HTTP_500_INTERNAL_SERVER_ERROR)
            
            return APIResponseBuilder.success(message="Password reset OTP sent successfully", data={
                'otp_type': 'password_reset',
                'expires_in_minutes': expiry_minutes,
                'sent_to': user.email,
                'email_sent': email_sent
            })
        except Exception as e:
            logger.error(f"Error during password reset for : {str(e)}")
            return APIResponseBuilder.error(message="Something went wrong. Please try again later. If the problem persists, please contact support.", errors=str(e), status_code=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
        


class ResetPasswordView(APIView):
    """Reset password endpoint"""
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        try:
            serializer = ResetPasswordSerializer(data=request.data, context={'request': request})
            serializer.is_valid(raise_exception=True)

            user = serializer.validated_data['user']
            otp_record = serializer.validated_data['otp_record']

            new_password = serializer.validated_data['decrypted_new_password']
            
            # Update password
            user.set_password(new_password)
            user.save()

            # logout all other sessions
            sessions = UserSession.objects.filter(user=user, is_active=True)
            for session in sessions:
                session.end_session()
            
            # Mark token as used
            otp_record.is_used = True
            otp_record.save()

            # send password reset success email
            email_sent = send_password_reset_success_email(user)
            if not email_sent:
                logger.warning(f"Failed to send password reset success email to {user.email}")
        
            return APIResponseBuilder.success(message="Password reset successfully. Please login with your new password.")
        except Exception as e:
            print(f"Error during password reset: {str(e)}")
            return APIResponseBuilder.error(message="Password reset failed", errors=str(e))
    

class EmailVerificationView(APIView):
    """Email verification endpoint"""
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        try:
            serializer = EmailVerificationSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)

            user = serializer.validated_data['user']
            
            # Mark email as verified
            user.is_email_verified = True
            user.save()
            
            # Send welcome email
            try:
                welcome_sent = send_welcome_email(user)
                if not welcome_sent:
                    logger.warning(f"Failed to send welcome email to {user.email}")
            except Exception as e:
                logger.error(f"Error sending welcome email to {user.email}: {str(e)}")
            
            return APIResponseBuilder.success(
                message="Email verified successfully! Welcome to CliniDent.",
                data={
                    'user': {
                        'uid': user.uuid,
                        'email': user.email,
                        'first_name': user.first_name,
                        'middle_name': user.middle_name,
                        'last_name': user.last_name,
                        'role': user.role.name if user.role else None,
                        'is_email_verified': user.is_email_verified
                    },
                    'welcome_email_sent': locals().get('welcome_sent', False)
                }
            )
            
        except Exception as e:
            logger.error(f"Email verification error: {str(e)}")
            return APIResponseBuilder.error(
                message="Email verification failed",
                errors=str(e),
                status_code=status.HTTP_400_BAD_REQUEST
            )


class ResendVerificationView(APIView):
    """Resend email verification"""
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        try:
            serializer = ResendVerificationSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)

            user = serializer.validated_data['user']
            
            # Generate new OTP
            otp_code, otp_record = OTPManager.create_otp(
                user=user,
                otp_type='email_verification',
                sent_to=user.email,
                expiry_minutes=10
            )
            
            # Send verification email with new OTP
            email_sent = send_verification_email(user, otp_code)
            
            if not email_sent:
                return APIResponseBuilder.error(
                    message="Failed to send verification email. Please try again later.",
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
                )
            
            return APIResponseBuilder.success(
                message="Verification code sent successfully! Please check your email.",
                data={
                    'email_sent': email_sent,
                    'expires_in_minutes': 10,
                    'sent_to': user.email
                }
            )
        
        except Exception as e:
            logger.error(f"Error resending verification email: {str(e)}")
            return APIResponseBuilder.error(
                message="An error occurred while sending verification email",
                errors=str(e),
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        



class UserInfoView(APIView):
    """Get current user information"""
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = UserInfoSerializer

    def get(self, request):
        user = request.user
        serializer = self.get_serializer(user)
        
        return APIResponseBuilder.success(
            message="User information retrieved successfully",
            data=serializer.data
        )
    

## Verify any OTP

class VerifyOTPView(APIView):
    """Verify any OTP"""
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        try:
            serializer = VerifyOTPSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)

            user = serializer.validated_data['user']
            otp_record = serializer.validated_data['otp_record']
            otp_type = serializer.validated_data['otp_type']

            # Prepare base response data
            response_data = {
                'user': {
                    'uuid': user.uuid,
                    'email': user.email,
                    'first_name': user.first_name,
                    'last_name': user.last_name,
                    'is_email_verified': user.is_email_verified
                },
                'otp_verified': True,
                'otp_type': otp_type,
                'verified_at': timezone.now()
            }

            # Handle different OTP types with specific actions
            if otp_type == 'password_reset':
                response_data['next_step'] = 'password_reset'
                response_data['message'] = 'OTP verified successfully. You can now reset your password.'
                
                return APIResponseBuilder.success(
                    message="OTP verified successfully. You can now reset your password.",
                    data=response_data
                )

            elif otp_type == 'email_verification':
                # Mark email as verified
                if not user.is_email_verified:
                    user.is_email_verified = True
                    user.save()
                    
                    # Send welcome email
                    try:
                        welcome_sent = send_welcome_email(user)
                        response_data['welcome_email_sent'] = welcome_sent
                    except Exception as e:
                        logger.warning(f"Failed to send welcome email to {user.email}: {str(e)}")
                        response_data['welcome_email_sent'] = False
                else:
                    response_data['already_verified'] = True

                response_data['user']['is_email_verified'] = user.is_email_verified
                
                return APIResponseBuilder.success(
                    message="Email verified successfully! Welcome to CliniDent.",
                    data=response_data
                )

            elif otp_type == 'two_factor':
                # For two-factor authentication during login, we need to complete the login process
                # and generate tokens just like in the regular login flow
                
                # Track device and location
                device, device_created = DeviceTracker.get_or_create_device(user, request)
                location, location_created = LocationTracker.get_or_create_location(
                    user, device, request
                )
                
                # Generate JWT tokens
                refresh = RefreshToken.for_user(user)
                access_token = refresh.access_token
                
                # Get refresh token's JTI for session tracking
                refresh_jti = refresh.payload.get('jti')
                
                # Create session record using refresh token's JTI
                session = SessionManager.create_session(
                    user, device, location, refresh_jti
                )
                
                # Generate unique JTI for access token
                access_jti = str(uuid.uuid4())

                organization_uuid = user.organization_memberships.filter(is_active=True).first().organization.uuid if user.organization_memberships.filter(is_active=True).first() else None
                
                # Add custom claims to access token
                access_token['device_id'] = device.device_id
                access_token['session_key'] = session.session_key
                access_token['jti'] = access_jti
                access_token['user_uuid'] = str(user.uuid)
                access_token['role'] = user.role.name
                access_token['organization_uuid'] = str(organization_uuid) if organization_uuid else None
                
                # Update user's last login
                user.last_login = timezone.now()
                user.save()
                
                # Log successful login attempt
                AuthenticationTracker.log_login_attempt(
                    user, user.email, request, True
                )
                
                # Prepare response data with tokens
                user_data = UserSerializer(user).data
                user_data['role'] = {
                    'name': user.role.name,
                    'display_name': user.role.display_name
                }
                
                login_response_data = {
                    'access': str(access_token),
                    'refresh': str(refresh),
                    'user': user_data,
                    'session': {
                        'id': session.id,
                        'expires_at': session.expires_at,
                        'device': {
                            'id': device.id,
                            'name': device.device_name,
                            'type': device.device_type,
                            'is_new': device_created
                        },
                        'location': {
                            'city': location.city,
                            'country': location.country,
                            'is_new': location_created
                        }
                    }
                }
                
                return APIResponseBuilder.success(
                    message="Two-factor authentication successful. You are now logged in.",
                    data=login_response_data,
                    status_code=status.HTTP_200_OK
                )

            elif otp_type == 'phone_verification':
                response_data['next_step'] = 'phone_verified'
                response_data['message'] = 'Phone number verified successfully.'
                
                return APIResponseBuilder.success(
                    message="Phone number verified successfully.",
                    data=response_data
                )

            elif otp_type == 'organization_invite':
                response_data['next_step'] = 'organization_join'
                response_data['message'] = 'Organization invitation verified successfully.'
                
                # Include organization context if available
                if otp_record.context_data and 'organization_id' in otp_record.context_data:
                    response_data['organization_id'] = otp_record.context_data['organization_id']
                
                return APIResponseBuilder.success(
                    message="Organization invitation verified successfully.",
                    data=response_data
                )

            else:
                # Generic success for any other OTP types
                return APIResponseBuilder.success(
                    message="OTP verified successfully.",
                    data=response_data
                )

        except Exception as e:
            logger.error(f"Error verifying OTP: {str(e)}")
            return APIResponseBuilder.error(
                message="Something went wrong. Please try again later. If the problem persists, please contact support.",
                errors=str(e),
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class ResendOTPView(APIView):
    """Resend any type of OTP"""
    permission_classes = [permissions.AllowAny]
    
    def post(self, request):
        try:
            serializer = ResendOTPSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            
            user = serializer.validated_data['user']
            otp_type = serializer.validated_data['otp_type']
            
            # Invalidate previous OTPs of the same type for this user
            active_otps = OTP.objects.filter(
                user=user,
                otp_type=otp_type,
                is_used=False,
                expires_at__gt=timezone.now()
            )
            
            for old_otp in active_otps:
                old_otp.is_used = True
                old_otp.used_at = timezone.now()
                old_otp.save(update_fields=['is_used', 'used_at'])
            
            # Generate new OTP with appropriate expiry
            expiry_minutes = 10
            if otp_type == 'password_reset':
                expiry_minutes = 10
            elif otp_type == 'two_factor':
                expiry_minutes = 10
            elif otp_type == 'email_verification':
                expiry_minutes = 30
            elif otp_type == 'phone_verification':
                expiry_minutes = 10
            
            # Create new OTP
            otp_code, otp_record = OTPManager.create_otp(
                user=user,
                otp_type=otp_type,
                sent_to=user.email,
                expiry_minutes=expiry_minutes
            )
            
            # Send OTP based on type
            email_sent = False
            if otp_type == 'email_verification':
                email_sent = send_verification_email(user, otp_code, expiry_minutes=expiry_minutes)
            elif otp_type == 'password_reset':
                email_sent = send_password_reset_email(user, otp_code, expiry_minutes=expiry_minutes)
            elif otp_type == 'two_factor':
                email_sent = send_twofa_verification_email(user, otp_code)
            else:
                # For other OTP types like phone verification
                # This would need implementation for SMS service or other verification methods
                email_sent = False
                # If not implemented, return error
                return APIResponseBuilder.error(
                    message=f"Sending {otp_type} OTP is not implemented yet.",
                    status_code=status.HTTP_501_NOT_IMPLEMENTED
                )
            
            if not email_sent:
                # Remove OTP record if email failed
                otp_record.delete()
                return APIResponseBuilder.error(
                    message=f"Failed to send {otp_type} OTP. Please try again later.",
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
                )
            
            return APIResponseBuilder.success(
                message=f"{otp_type.replace('_', ' ').title()} code sent successfully! Please check your email.",
                data={
                    'otp_type': otp_type,
                    'email_sent': email_sent,
                    'expires_in_minutes': expiry_minutes,
                    'sent_to': user.email
                }
            )
            
        except Exception as e:
            logger.error(f"Error resending OTP: {str(e)}")
            return APIResponseBuilder.error(
                message="An error occurred while sending OTP",
                errors=str(e),
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class Enable2FAView(APIView):
    """Enable 2FA"""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        try:
            user = request.user
            
            # Check if 2FA is already enabled
            if user.is_2fa_enabled:
                return APIResponseBuilder.error(
                    message="Two-factor authentication is already enabled",
                    status_code=status.HTTP_400_BAD_REQUEST
                )
            
            # Enable 2FA
            user.is_2fa_enabled = True
            user.save(update_fields=['is_2fa_enabled'])
            
            # Logout the user from all sessions and devices
            SessionManager.end_other_sessions(user)
            
            return APIResponseBuilder.success(
                message="Two-factor authentication has been enabled successfully. You have been logged out from all other devices.",
                status_code=status.HTTP_200_OK
            )
        
        except Exception as e:
            return APIResponseBuilder.error(
                message="An error occurred while enabling two-factor authentication",
                errors=str(e),
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class Disable2FAView(APIView):
    """Disable 2FA"""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        try:
            user = request.user
            
            # Check if 2FA is already disabled
            if not user.is_2fa_enabled:
                return APIResponseBuilder.error(
                    message="Two-factor authentication is already disabled",
                    status_code=status.HTTP_400_BAD_REQUEST
                )
            
            # Disable 2FA
            user.is_2fa_enabled = False
            user.save(update_fields=['is_2fa_enabled'])
            
            return APIResponseBuilder.success(
                message="Two-factor authentication has been disabled successfully",
                status_code=status.HTTP_200_OK
            )
        
        except Exception as e:
            return APIResponseBuilder.error(
                message="An error occurred while disabling two-factor authentication",
                errors=str(e),
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

# Session View
class SessionView(APIView):
    """
    Get current user's session information including profile and session details
    """
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        """Get current user's session information"""
        try:
            user = request.user
            
            # Get current session from the token (middleware already validated it)
            current_session = None
            access_token = None
            
            # Extract session info from the authorization header
            auth_header = request.META.get('HTTP_AUTHORIZATION')
            if auth_header and auth_header.startswith('Bearer '):
                access_token = auth_header.split(' ')[1]
                refresh_token = str(RefreshToken.for_user(user))

                # Get session from token
                try:
                    import jwt
                    from django.conf import settings
                    
                    decoded_token = jwt.decode(
                        access_token, 
                        settings.SECRET_KEY, 
                        algorithms=['HS256']
                    )
                    
                    session_key = decoded_token.get('session_key')
                    if session_key:
                        current_session = UserSession.objects.filter(
                            user=user,
                            session_key=session_key,
                            is_active=True
                        ).first()
                        
                except Exception:
                    # If token decoding fails, continue without session info
                    pass
            
            session_data = {
                'user': user,
                'session': current_session,
                'access_token': access_token,
                'refresh_token': refresh_token
            }
            
            serializer = SessionSerializer(session_data)
            
            return APIResponseBuilder.success(
                message="Session information retrieved successfully",
                data=serializer.data
            )
            
        except Exception as e:
            return APIResponseBuilder.error(
                errors=str(e),
                message="An error occurred while retrieving session information",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
