from django.core.mail import EmailMultiAlternatives
from django.template.loader import get_template
from django.conf import settings
from django.utils.html import strip_tags
import logging

logger = logging.getLogger(__name__)


def send_twofa_verification_email(user, otp_code, expiry_minutes=10):
    """
    Send 2FA verification email to user
    """
    try:
        context = {
            'user': user,
            'otp_code': otp_code,
            'frontend_url': getattr(settings, 'FRONTEND_URL', 'http://localhost:3000')
        }
        
        html_template = get_template('emails/twofa_verification.html')
        html_content = html_template.render(context)
        text_content = strip_tags(html_content)
        
        # Create plain text version
        text_content = f"""
        Hello {user.first_name or 'there'}!
        To login to your account, please enter the verification code below.
        Verification Code: {otp_code}
        Important: This verification code will expire in {expiry_minutes} minutes for security reasons.
        If you didn't request this verification code, please ignore this email.
        Best regards,
        The CliniDent Team
        """

        email = EmailMultiAlternatives(
            subject='2FA Verification - CliniDent',
            body=text_content,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[user.email]
        )
        email.attach_alternative(html_content, "text/html")
        email.send()

        logger.info(f"2FA verification email sent to {user.email}")
        return True
        
    except Exception as e:
        logger.error(f"Error sending 2FA verification email to {user.email}: {str(e)}")
        return False

def send_verification_email(user, otp_code, expiry_minutes=10   ):
    """
    Send email verification email with OTP to user
    """
    try:
        context = {
            'user': user,
            'otp_code': otp_code,
            'frontend_url': getattr(settings, 'FRONTEND_URL', 'http://localhost:3000')
        }
        
        html_template = get_template('emails/email_verification.html')
        html_content = html_template.render(context)
        text_content = strip_tags(html_content)
        
        # Create plain text version
        text_content = f"""
Hello {user.first_name or 'there'}!

Thank you for registering with CliniDent! To complete your account setup, please verify your email address using the verification code below:

Verification Code: {otp_code}

Important: This verification code will expire in 10 minutes for security reasons.

If you didn't create an account with CliniDent, please ignore this email.

Best regards,
The CliniDent Team
        """.strip()
        
        email = EmailMultiAlternatives(
            subject='Verify Your Email Address - CliniDent',
            body=text_content,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[user.email]
        )
        email.attach_alternative(html_content, "text/html")
        email.send()
        
        logger.info(f"Email verification OTP sent to {user.email}")
        return True
        
    except Exception as e:
        logger.error(f"Error sending verification email to {user.email}: {str(e)}")
        return False


def send_password_reset_email(user, otp_code, expiry_minutes=2):
    """
    Send password reset email to user
    Note: Email sending function left blank as requested by user
    """
    try:
        context = {
            'user': user,
            'otp_code': otp_code,
            'frontend_url': getattr(settings, 'FRONTEND_URL', 'http://localhost:3000'),
            'expiry_minutes': expiry_minutes
        }
        
        html_template = get_template('emails/password_reset.html')
        html_content = html_template.render(context)
        text_content = strip_tags(html_content)
        
        # Create plain text version
        text_content = f"""
Hello {user.first_name or 'there'}!

We received a request to reset your password. To proceed with the reset, please use the following verification code:

Verification Code: {otp_code}

Important: This verification code will expire in {expiry_minutes} minutes for security reasons.

If you didn't request a password reset, please ignore this email.

Best regards,
The CliniDent Team
        """.strip()

        email = EmailMultiAlternatives(
            subject='Password Reset Request - CliniDent',
            body=text_content,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[user.email]
        )
        email.attach_alternative(html_content, "text/html")
        email.send()
        
        logger.info(f"Password reset email sent to {user.email}")
        return True
        
    except Exception as e:
        logger.error(f"Error sending password reset email to {user.email}: {str(e)}")
        return False


def send_welcome_email(user):
    """
    Send welcome email to new users after successful verification
    """
    try:
        context = {
            'user': user,
            'login_url': f"{getattr(settings, 'FRONTEND_URL', 'http://localhost:3000')}/login",
            'frontend_url': getattr(settings, 'FRONTEND_URL', 'http://localhost:3000')
        }
        
        html_template = get_template('emails/welcome_email.html')
        html_content = html_template.render(context)
        
        # Create plain text version
        text_content = f"""
Welcome to CliniDent, {user.first_name or 'there'}!

Congratulations! Your email has been successfully verified and your CliniDent account is now active.

Your dental practice management journey starts here. CliniDent offers:
- Patient Management: Organize patient records and treatment plans
- Appointment Scheduling: Smart scheduling with automated reminders  
- Practice Analytics: Track performance with detailed insights
- Secure & Compliant: HIPAA compliant with enterprise-grade security

Your Next Steps:
✓ Complete your profile setup
✓ Create your first organization/practice
✓ Invite team members if needed
✓ Explore the dashboard features

Ready to get started? Log in to your account: {context['login_url']}

If you have any questions, our support team is here to help.

Welcome aboard!
The CliniDent Team
        """.strip()
        
        email = EmailMultiAlternatives(
            subject='Welcome to CliniDent! Your Account is Ready 🎉',
            body=text_content,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[user.email]
        )
        email.attach_alternative(html_content, "text/html")
        email.send()
        
        logger.info(f"Welcome email sent to {user.email}")
        return True
        
    except Exception as e:
        logger.error(f"Error sending welcome email to {user.email}: {str(e)}")
        return False


def send_password_reset_success_email(user):
    """
    Send notification email when password is reset successfully
    """
    try:
        context = {
            'user': user,
            'frontend_url': getattr(settings, 'FRONTEND_URL', 'http://localhost:3000')
        }
        
        html_template = get_template('emails/password_reset_success.html')
        html_content = html_template.render(context)

        text_content = f"""
        Congratulations! Your password has been reset successfully. You can now login with your new password.
        Please note that you will be logged out from all other devices.
        If you have any questions or need assistance getting started, our support team is here to help. Don't hesitate to reach out!
        """.strip()
        
        email = EmailMultiAlternatives(
            subject='Password Reset Success! - CliniDent',
            body=text_content,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[user.email]
        )
        email.attach_alternative(html_content, "text/html")
        email.send()
        
        logger.info(f"Password reset success email sent to {user.email}")
        return True
        
    except Exception as e:
        logger.error(f"Error sending password reset success email to {user.email}: {str(e)}")
        return False 
    
def send_password_to_user(user, password):
    """
    Send password to user's email
    """
    try:
        context = {
            'user': user,
            'password': password
        }
        html_template = get_template('emails/password_to_user.html')
        html_content = html_template.render(context)
        text_content = strip_tags(html_content)
        
        email = EmailMultiAlternatives(
            subject='Your Password - CliniDent',
            body=text_content,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[user.email]
        )
        email.attach_alternative(html_content, "text/html")
        email.send()
        
        logger.info(f"Password sent to {user.email}")
        return True
        
    except Exception as e:
        logger.error(f"Error sending password to {user.email}: {str(e)}")
        return False    