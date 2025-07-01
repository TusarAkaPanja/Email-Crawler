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
    
    # Device and Location Management
    path('force-logout-other-device/', views.ForceLogoutOtherDeviceView.as_view(), name='force_logout_other_device'), # force logout other device
    # path('verify-location-otp/', views.VerifyLocationOTPView.as_view(), name='verify_location_otp'), # verify location otp
    
    # Session Management
    path('sessions/', views.UserSessionsView.as_view(), name='user_sessions'), # get user sessions
    path('sessions/end/', views.EndSessionView.as_view(), name='end_session'), # end session
    
    # User Info
    path('user-info/', views.UserInfoView.as_view(), name='user_info'), # get user info and organization info
] 