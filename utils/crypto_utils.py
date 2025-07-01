import os
import base64
import hashlib
import secrets
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.backends import default_backend
from django.conf import settings
from typing import Tuple


class PasswordCrypto:
    """
    Utility class for password encryption/decryption and hashing with salting
    """
    
    @staticmethod
    def get_aes_key() -> bytes:
        """
        Get AES encryption key from environment variable
        """
        key = getattr(settings, 'AES_CRYPTO_KEY', os.getenv('AES_CRYPTO_KEY'))
        if not key:
            raise ValueError("AES_CRYPTO_KEY not found in settings or environment variables")
        # Ensure key is exactly 32 bytes for AES-256
        key_bytes = key.encode('utf-8')
        if len(key_bytes) >= 32:
            return key_bytes[:32]
        else:
            # Pad with zeros if key is too short
            return key_bytes.ljust(32, b'\0')
    
    @staticmethod
    def decrypt_password(encrypted_data: str) -> str:
        """
        Decrypt password that was encrypted on frontend using AES-256-CBC
        
        Args:
            encrypted_data: Format "base64_iv:base64_encrypted_data"
            
        Returns:
            Decrypted password string
        """
        try:
            # Split IV and encrypted data
            parts = encrypted_data.split(':')
            if len(parts) != 2:
                raise ValueError("Invalid encrypted data format")
            
            iv_b64, encrypted_b64 = parts
            
            # Decode from base64
            iv = base64.b64decode(iv_b64)
            encrypted = base64.b64decode(encrypted_b64)
            
            # Get AES key
            key = PasswordCrypto.get_aes_key()
            
            # Decrypt
            cipher = Cipher(
                algorithms.AES(key),
                modes.CBC(iv),
                backend=default_backend()
            )
            decryptor = cipher.decryptor()
            
            # Decrypt and remove padding
            decrypted_padded = decryptor.update(encrypted) + decryptor.finalize()
            
            # Remove PKCS7 padding
            padding_length = decrypted_padded[-1]
            decrypted = decrypted_padded[:-padding_length]
            
            return decrypted.decode('utf-8')
            
        except Exception as e:
            raise ValueError(f"Failed to decrypt password: {str(e)}")
    
    @staticmethod
    def generate_salt() -> str:
        """
        Generate a random salt for password hashing
        
        Returns:
            Base64 encoded salt string
        """
        salt_bytes = secrets.token_bytes(32)  # 32 bytes = 256 bits
        return base64.b64encode(salt_bytes).decode('utf-8')
    
    @staticmethod
    def hash_password(password: str, salt: str = None) -> Tuple[str, str]:
        """
        Hash password with salt using PBKDF2-SHA256
        
        Args:
            password: Plain text password
            salt: Optional salt (if None, a new one will be generated)
            
        Returns:
            Tuple of (hashed_password, salt) both as base64 strings
        """
        if salt is None:
            salt = PasswordCrypto.generate_salt()
        
        # Convert salt from base64 to bytes
        salt_bytes = base64.b64decode(salt.encode('utf-8'))
        
        # Hash password using PBKDF2-SHA256 with 100,000 iterations
        password_hash = hashlib.pbkdf2_hmac(
            'sha256',
            password.encode('utf-8'),
            salt_bytes,
            100000  # iterations
        )
        
        # Convert hash to base64
        hashed_password = base64.b64encode(password_hash).decode('utf-8')
        
        return hashed_password, salt
    
    @staticmethod
    def verify_password(password: str, hashed_password: str, salt: str) -> bool:
        """
        Verify a password against its hash and salt
        
        Args:
            password: Plain text password to verify
            hashed_password: Base64 encoded hashed password
            salt: Base64 encoded salt
            
        Returns:
            True if password matches, False otherwise
        """
        try:
            # Hash the provided password with the same salt
            new_hash, _ = PasswordCrypto.hash_password(password, salt)
            
            # Compare hashes using secure comparison
            return secrets.compare_digest(new_hash, hashed_password)
            
        except Exception:
            return False


class SecurityUtils:
    """
    Additional security utilities
    """
    
    @staticmethod
    def generate_secure_token(length: int = 32) -> str:
        """
        Generate a cryptographically secure token
        
        Args:
            length: Length of token in bytes
            
        Returns:
            Base64 encoded token
        """
        token_bytes = secrets.token_bytes(length)
        return base64.b64encode(token_bytes).decode('utf-8')
    
    @staticmethod
    def constant_time_compare(val1: str, val2: str) -> bool:
        """
        Perform constant time string comparison to prevent timing attacks
        
        Args:
            val1: First string
            val2: Second string
            
        Returns:
            True if strings match, False otherwise
        """
        return secrets.compare_digest(val1, val2) 