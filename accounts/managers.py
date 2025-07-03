from django.contrib.auth.base_user import BaseUserManager
from django.utils.translation import gettext_lazy as _
from utils.crypto_utils import PasswordCrypto
import random
import string

def generate_random_password():
    """Generate a random password"""
    return ''.join(random.choices(string.ascii_letters + string.digits, k=12))
class UserManager(BaseUserManager):
    """
    Custom user model manager where email is the unique identifiers
    for authentication instead of usernames.
    """
    
    def create_user(self, email, password, **extra_fields):
        """
        Create and save a regular User with the given email and password.
        """
        if not email:
            raise ValueError(_('The Email must be set'))
        
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        
        # Handle password setting with our custom encryption/hashing
        if password:
            user.set_password(password)
        
        user.save()
        return user
    
    def create_user_with_encrypted_password(self, email, encrypted_password, **extra_fields):
        """
        Create and save a User with frontend-encrypted password.
        """
        if not email:
            raise ValueError(_('The Email must be set'))
        
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        
        # Handle encrypted password from frontend
        if encrypted_password:
            user.set_encrypted_password(encrypted_password)
        
        user.save()
        return user
    
    def create_user_with_random_password(self, email, **extra_fields):
        """
        Create and save a User with a random password.
        """
        password = generate_random_password()
        extra_fields['is_system_generated_password'] = True
        return self.create_user(email, password, **extra_fields), password
    
    def create_superuser(self, email, password, **extra_fields):
        """
        Create and save a SuperUser with the given email and password.
        Note: Admin interface is disabled, but superuser creation is kept for management commands.
        """
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)
        extra_fields.setdefault('is_email_verified', True)
        extra_fields.setdefault('role', 'admin')
        
        if extra_fields.get('is_superuser') is not True:
            raise ValueError(_('Superuser must have is_superuser=True.'))
        
        return self.create_user(email, password, **extra_fields) 