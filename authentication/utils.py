import hashlib
import uuid
import requests
import secrets
from datetime import timedelta
from typing import Dict, Optional, Tuple

from django.conf import settings
from django.utils import timezone
from django.contrib.auth import get_user_model
from django.core.cache import cache

try:
    from user_agents import parse as parse_user_agent
except ImportError:
    def parse_user_agent(user_agent_string):
        # Fallback if user-agents library is not installed
        class MockUserAgent:
            def __init__(self):
                self.is_mobile = False
                self.is_tablet = False
                self.browser = type('Browser', (), {'family': 'Unknown', 'version_string': ''})()
                self.os = type('OS', (), {'family': 'Unknown', 'version_string': ''})()
        return MockUserAgent()

from accounts.models import (
    UserDevice, UserLocation, UserSession, LoginAttempt, OTP
)

User = get_user_model()


def get_client_ip(request) -> str:
    """
    Get the client's IP address from the request
    """
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip


def custom_user_authentication_rule(user) -> bool:
    """
    Custom authentication rule for JWT tokens
    """
    # Check if user is active and not locked
    if not user.is_active:
        return False
    
    if user.is_account_locked:
        return False
    
    # Add any other custom authentication rules here
    return True


class DeviceTracker:
    """
    Utility class for tracking user devices and enforcing single-device login
    """
    
    @staticmethod
    def generate_device_fingerprint(request) -> str:
        """
        Generate a unique device fingerprint based on various device characteristics
        """
        user_agent = request.META.get('HTTP_USER_AGENT', '')
        accept_language = request.META.get('HTTP_ACCEPT_LANGUAGE', '')
        accept_encoding = request.META.get('HTTP_ACCEPT_ENCODING', '')
        
        # Create fingerprint from multiple sources
        fingerprint_data = f"{user_agent}|{accept_language}|{accept_encoding}"
        
        # Add IP address for additional uniqueness
        ip_address = get_client_ip(request)
        fingerprint_data += f"|{ip_address}"
        
        # Generate SHA256 hash
        return hashlib.sha256(fingerprint_data.encode()).hexdigest()
    
    @staticmethod
    def get_or_create_device(user, request) -> Tuple[UserDevice, bool]:
        """
        Get or create a device record for the user based on the request
        """
        device_id = DeviceTracker.generate_device_fingerprint(request)
        ip_address = get_client_ip(request)
        user_agent_string = request.META.get('HTTP_USER_AGENT', '')
        
        # Parse user agent
        user_agent = parse_user_agent(user_agent_string)
        
        # Determine device type
        device_type = 'desktop'
        if user_agent.is_mobile:
            device_type = 'mobile'
        elif user_agent.is_tablet:
            device_type = 'tablet'
        
        device, created = UserDevice.objects.get_or_create(
            user=user,
            device_id=device_id,
            defaults={
                'device_name': f"{user_agent.browser.family} on {user_agent.os.family}",
                'device_type': device_type,
                'user_agent': user_agent_string,
                'browser_name': user_agent.browser.family,
                'browser_version': user_agent.browser.version_string,
                'operating_system': f"{user_agent.os.family} {user_agent.os.version_string}",
                'ip_address': ip_address,
                'is_active': True,
                'is_trusted': False,  # New devices are not trusted by default
            }
        )
        
        if not created:
            # Update device information
            device.user_agent = user_agent_string
            device.browser_name = user_agent.browser.family
            device.browser_version = user_agent.browser.version_string
            device.operating_system = f"{user_agent.os.family} {user_agent.os.version_string}"
            device.ip_address = ip_address
            device.last_used_at = timezone.now()
            device.save()
        
        return device, created
    
    @staticmethod
    def check_device_restrictions(user, device):
        """
        Check if device login is allowed (max 2 different devices)
        """
        # Count active sessions from OTHER devices (distinct devices)
        other_devices_count = UserSession.objects.filter(
            user=user,
            is_active=True,
            expires_at__gt=timezone.now()
        ).exclude(device=device).values('device').distinct().count()
        
        # Allow if under 2 different device limit
        if other_devices_count < 2:
            return {'allowed': True}
        
        return {
            'allowed': False,
            'reason': 'concurrent_device_limit',
            'message': 'Maximum concurrent login limit exceeded. You can only be logged in from 2 devices at the same time.'
        }


class LocationTracker:
    """
    Utility class for tracking user locations and detecting suspicious logins
    """
    
    @staticmethod
    def get_location_from_ip(ip_address: str) -> Dict[str, any]:
        """
        Get location information from IP address using external API
        """
        geolocation_api = getattr(settings, 'GEOLOCATION_API', {})
        if not geolocation_api.get('PROVIDER'):
            return {}
        
        try:
            if geolocation_api['PROVIDER'] == 'ipapi':
                response = requests.get(
                    f"http://ip-api.com/json/{ip_address}",
                    timeout=5
                )
                if response.status_code == 200:
                    data = response.json()
                    return {
                        'country': data.get('country', ''),
                        'country_code': data.get('countryCode', ''),
                        'region': data.get('regionName', ''),
                        'city': data.get('city', ''),
                        'latitude': data.get('lat'),
                        'longitude': data.get('lon'),
                        'isp': data.get('isp', ''),
                        'organization': data.get('org', ''),
                        'is_vpn': data.get('proxy', False),
                        'threat_level': 'high' if data.get('proxy') else 'low'
                    }
        except Exception as e:
            print(f"Error getting location data: {e}")
        
        return {}
    
    @staticmethod
    def get_or_create_location(user, device, request) -> Tuple[UserLocation, bool]:
        """
        Get or create a location record for the user and device
        """
        ip_address = get_client_ip(request)
        location_data = LocationTracker.get_location_from_ip(ip_address)
        # print(f"Location Data: {location_data}")
        
        # Try to find existing location for this device and similar location
        existing_location = UserLocation.objects.filter(
            user=user,
            device=device,
            ip_address=ip_address
        ).first()
        
        if existing_location:
            existing_location.last_used_at = timezone.now()
            existing_location.save()
            return existing_location, False
        
        # Create new location record
        location = UserLocation.objects.create(
            user=user,
            device=device,
            ip_address=ip_address,
            country=location_data.get('country', ''),
            country_code=location_data.get('country_code', ''),
            region=location_data.get('region', ''),
            city=location_data.get('city', ''),
            latitude=location_data.get('latitude'),
            longitude=location_data.get('longitude'),
            isp=location_data.get('isp', ''),
            organization=location_data.get('organization', ''),
            is_vpn=location_data.get('is_vpn', False),
            is_proxy=location_data.get('is_proxy', False),
            threat_level=location_data.get('threat_level', 'low'),
            is_trusted=False  # New locations are not trusted by default
        )
        
        return location, True
    
    @staticmethod
    def check_location_restrictions(user, location) -> Dict[str, any]:
        """
        Check if the location is suspicious or should be restricted
        """
        # Check for high threat level
        if location.threat_level == 'high':
            return {
                'allowed': False,
                'reason': 'high_threat_location',
                'message': 'Login from high-risk location detected'
            }
        
        # Check for VPN/Proxy usage (if enabled)
        if location.is_vpn or location.is_proxy:
            if not location.is_trusted:
                return {
                    'allowed': False,
                    'reason': 'vpn_proxy_detected',
                    'message': 'Login from VPN/Proxy detected. Please verify your identity.'
                }
        
        # Check for new location (first time login from this location)
        if not location.is_trusted:
            # Count previous trusted locations for this user
            trusted_locations = UserLocation.objects.filter(
                user=user,
                is_trusted=True
            ).count()
            
            if trusted_locations > 0:
                return {
                    'allowed': False,
                    'reason': 'new_location',
                    'message': 'Login from new location detected. Please verify your identity.',
                    'requires_verification': True
                }
        
        return {'allowed': True}


class SessionManager:
    """
    Utility class for managing user sessions (max 2 devices)
    """
    
    @staticmethod
    def create_session(user, device, location, jwt_token_id: str) -> UserSession:
        """
        Create a new user session (automatically handles 2 device limit)
        """
        session_key = secrets.token_urlsafe(32)
        session_duration = getattr(settings, 'SESSION_MANAGEMENT', {}).get('SESSION_DURATION_DAYS', 30)
        expires_at = timezone.now() + timedelta(days=session_duration)
        
        # Automatically remove oldest session if we already have 2
        SessionManager._enforce_concurrent_device_limits(user, device)
        
        session = UserSession.objects.create(
            user=user,
            device=device,
            location=location,
            session_key=session_key,
            jwt_token_id=jwt_token_id,
            expires_at=expires_at,
            is_active=True
        )
        
        return session
    
    @staticmethod
    def _enforce_concurrent_device_limits(user, current_device):
        """
        Enforce session limits:
        1. End any existing sessions from the same device
        2. If we have 2 different devices, remove the oldest one
        """
        # First: End any existing active sessions from the SAME device
        same_device_sessions = UserSession.objects.filter(
            user=user,
            device=current_device,
            is_active=True,
            expires_at__gt=timezone.now()
        )
        
        for session in same_device_sessions:
            session.end_session()
            print(f"Ended previous session from same device: {session.id}")
        
        # Second: Check sessions from OTHER devices and enforce 2-device limit
        other_device_sessions = UserSession.objects.filter(
            user=user,
            is_active=True,
            expires_at__gt=timezone.now()
        ).exclude(device=current_device).order_by('last_activity_at')
        
        # If we have 2 or more sessions from OTHER devices, remove the oldest one
        if other_device_sessions.count() >= 2:
            oldest_session = other_device_sessions.first()
            oldest_session.end_session()
            print(f"Ended oldest session from different device: {oldest_session.id}")
    
    @staticmethod
    def end_other_sessions(user, current_session_id: str = None):
        """
        End all other active sessions for the user
        """
        sessions_to_end = UserSession.objects.filter(
            user=user,
            is_active=True
        )
        
        if current_session_id:
            sessions_to_end = sessions_to_end.exclude(id=current_session_id)
        
        for session in sessions_to_end:
            session.end_session()
    
    @staticmethod
    def extend_session_if_needed(session):
        """
        Extend session if auto-extension is enabled
        """
        if not getattr(settings, 'SESSION_MANAGEMENT', {}).get('EXTEND_SESSION_ON_ACTIVITY', True):
            return
        
        # Extend session if it's going to expire within 7 days
        if session.expires_at - timezone.now() < timedelta(days=7):
            session.extend_session(
                days=getattr(settings, 'SESSION_MANAGEMENT', {}).get('SESSION_DURATION_DAYS', 30)
            )


class AuthenticationTracker:
    """
    Utility class for tracking authentication attempts and managing security
    """
    
    @staticmethod
    def log_login_attempt(user, email, request, is_successful: bool, failure_reason: str = None):
        """
        Log a login attempt for security monitoring
        """
        ip_address = get_client_ip(request)
        user_agent = request.META.get('HTTP_USER_AGENT', '')
        
        # Get basic location info
        location_data = LocationTracker.get_location_from_ip(ip_address)
        
        LoginAttempt.objects.create(
            user=user,
            email_attempted=email,
            ip_address=ip_address,
            user_agent=user_agent,
            is_successful=is_successful,
            failure_reason=failure_reason or '',  # Use empty string instead of None
            country=location_data.get('country', ''),
            city=location_data.get('city', '')
        )
        
        # Update user's failed login attempts counter
        if user and not is_successful:
            user.failed_login_attempts += 1
            
            # Lock account if too many failed attempts
            device_tracking = getattr(settings, 'DEVICE_TRACKING', {})
            max_attempts = device_tracking.get('MAX_FAILED_LOGIN_ATTEMPTS', 5)
            if user.failed_login_attempts >= max_attempts:
                lock_duration = device_tracking.get('ACCOUNT_LOCK_DURATION_MINUTES', 30)
                user.lock_account(duration_minutes=lock_duration)
            
            user.save()
        elif user and is_successful:
            # Reset failed attempts on successful login
            user.failed_login_attempts = 0
            user.save()
    
    @staticmethod
    def check_rate_limiting(email: str, ip_address: str) -> Dict[str, any]:
        """
        Check rate limiting for login attempts
        """
        # Check IP-based rate limiting
        ip_key = f"login_attempts_ip_{ip_address}"
        ip_attempts = cache.get(ip_key, 0)
        
        if ip_attempts >= 10:  # Max 10 attempts per IP per hour
            return {
                'allowed': False,
                'reason': 'ip_rate_limited',
                'message': 'Too many login attempts from this IP address'
            }
        
        # Check email-based rate limiting
        email_key = f"login_attempts_email_{email}"
        email_attempts = cache.get(email_key, 0)
        
        if email_attempts >= 5:  # Max 5 attempts per email per 15 minutes
            return {
                'allowed': False,
                'reason': 'email_rate_limited',
                'message': 'Too many login attempts for this email address'
            }
        
        return {'allowed': True}
    
    @staticmethod
    def increment_rate_limiting(email: str, ip_address: str):
        """
        Increment rate limiting counters
        """
        # Increment IP counter (1 hour expiry)
        ip_key = f"login_attempts_ip_{ip_address}"
        ip_attempts = cache.get(ip_key, 0)
        cache.set(ip_key, ip_attempts + 1, 3600)
        
        # Increment email counter (15 minutes expiry)
        email_key = f"login_attempts_email_{email}"
        email_attempts = cache.get(email_key, 0)
        cache.set(email_key, email_attempts + 1, 900)


class OTPManager:
    """
    Utility class for managing OTPs for verification
    """
    
    @staticmethod
    def generate_otp() -> str:
        """
        Generate a 6-digit OTP
        """
        return str(secrets.randbelow(900000) + 100000)
    
    @staticmethod
    def hash_otp(otp: str) -> str:
        """
        Hash OTP for secure storage
        """
        return hashlib.sha256(otp.encode()).hexdigest()
    
    @staticmethod
    def create_otp(user, otp_type: str, sent_to: str, expiry_minutes: int = 10) -> Tuple[str, OTP]:
        """
        Create and store an OTP
        """
        otp_code = OTPManager.generate_otp()
        otp_hash = OTPManager.hash_otp(otp_code)
        
        otp_record = OTP.objects.create(
            user=user,
            otp_type=otp_type,
            otp_hash=otp_hash,
            expires_at=timezone.now() + timedelta(minutes=expiry_minutes),
            sent_to=sent_to
        )
        
        return otp_code, otp_record
    
    @staticmethod
    def verify_otp(user, otp_code: str, otp_type: str) -> Tuple[bool, str]:
        """
        Verify an OTP code
        """
        otp_hash = OTPManager.hash_otp(otp_code)
        
        try:
            otp_record = OTP.objects.get(
                user=user,
                otp_type=otp_type,
                otp_hash=otp_hash,
                is_used=False
            )
            
            if not otp_record.is_valid():
                return False, 'OTP has expired'
            
            otp_record.mark_as_used()
            return True, 'OTP verified successfully'
            
        except OTP.DoesNotExist:
            return False, 'Invalid OTP code' 