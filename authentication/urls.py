from django.urls import path
from rest_framework_simplejwt.views import TokenVerifyView
from . import views

app_name = 'authentication'

urlpatterns = [
    # Core Authentication
    path('login/', views.CustomTokenObtainPairView.as_view(), name='login'), # login with email and password
    path('refresh/', views.CustomTokenRefreshView.as_view(), name='token_refresh'), # refresh token
    path('verify/', TokenVerifyView.as_view(), name='token_verify'), # verify token
    path('logout/', views.LogoutView.as_view(), name='logout'), # logout
    
    # Registration and User Management
    path('register/', views.RegisterView.as_view(), name='register'), # register with email and password
    path('verify-email/', views.EmailVerificationView.as_view(), name='verify_email'), # verify email
    path('resend-verification/', views.ResendVerificationView.as_view(), name='resend_verification'), # resend verification email
    
    # Password Management
    path('forgot-password/', views.ForgotPasswordView.as_view(), name='forgot_password'), # forgot password
    path('reset-password/', views.ResetPasswordView.as_view(), name='reset_password'), # reset password

    # Verify Any OTP
    path('verify-otp/', views.VerifyOTPView.as_view(), name='verify_otp'), # verify otp
    path('resend-otp/', views.ResendOTPView.as_view(), name='resend_otp'), # resend otp
    
    # Device and Location Management
    path('force-logout-all-devices/', views.ForceLogoutAllDevicesView.as_view(), name='force_logout_all_devices'), # force logout all devices
    # path('verify-location-otp/', views.VerifyLocationOTPView.as_view(), name='verify_location_otp'), # verify location otp
    
    # 2FA Management
    path('enable-2fa/', views.Enable2FAView.as_view(), name='enable_2fa'), # enable 2fa
    path('disable-2fa/', views.Disable2FAView.as_view(), name='disable_2fa'), # disable 2fa

    # Session Management
    path('sessions/', views.UserSessionsView.as_view(), name='user_sessions'),
    path('end-session/<uuid:uuid>/', views.EndSessionView.as_view(), name='end_session'),
    path('me/', views.SessionView.as_view(), name='session'),  # NEW: Current session endpoint

    # User Info
    path('user-info/', views.UserInfoView.as_view(), name='user_info'), # get user info and organization info
] 