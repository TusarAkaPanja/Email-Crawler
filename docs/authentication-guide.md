# Authentication & Security Guide

This guide provides comprehensive information about the CliniDent Core Services authentication system, security features, and best practices for developers.

## 🔐 Authentication Overview

### Authentication Method
CliniDent Core Services uses **JWT (JSON Web Tokens)** for stateless authentication with the following features:
- **Access Tokens**: 1-hour lifetime for API requests
- **Refresh Tokens**: 30-day lifetime for token renewal
- **Device Tracking**: Maximum 2 concurrent devices per user
- **Location Monitoring**: Geolocation-based security alerts
- **Session Management**: Comprehensive session tracking and control

### Security Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Client App    │ -> │  JWT Validation │ -> │  Permission     │
│   (Frontend)    │    │  & Device Track │    │  Check & Access │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         v                       v                       v
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│  Token Storage  │    │  Session Track  │    │  Audit Logging  │
│  (Secure)       │    │  & Monitoring   │    │  & Analytics    │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

## 🎭 Role-Based Access Control

### User Roles

#### 1. **Super Admin** (`superadmin`)
- **Scope**: System-wide administration
- **Permissions**:
  - Manage all users across all organizations
  - Create, update, delete any organization
  - View all system statistics and analytics
  - Access all administrative functions
  - Manage system-wide settings

#### 2. **Practice Manager** (`practice_manager`)
- **Scope**: Organization-specific administration
- **Permissions**:
  - Create and manage dentist users in their organization
  - Manage their organization's settings and information
  - View organization members and statistics
  - Access organization-specific reports
  - Cannot create other practice managers

#### 3. **Dentist** (`dentist`)
- **Scope**: Individual user account
- **Permissions**:
  - View and update their own profile
  - Change their own password
  - Access their organization information
  - Limited to read-only access for most resources

### Permission Matrix

| Action | Super Admin | Practice Manager | Dentist |
|--------|-------------|------------------|---------|
| Create Organization | ✅ | ✅ | ❌ |
| Manage Own Organization | ✅ | ✅ | ❌ |
| View All Organizations | ✅ | ❌ | ❌ |
| Create Practice Manager | ✅ | ❌ | ❌ |
| Create Dentist | ✅ | ✅ | ❌ |
| View All Users | ✅ | ❌ | ❌ |
| View Organization Users | ✅ | ✅ | ❌ |
| Manage Own Profile | ✅ | ✅ | ✅ |
| Change Own Password | ✅ | ✅ | ✅ |
| View Sessions | ✅ | ❌ | ❌ |
| Force Logout Devices | ✅ | ✅ | ✅ |

## 🔑 JWT Token Management

### Token Structure

#### Access Token Claims
```json
{
  "token_type": "access",
  "exp": 1705741800,
  "iat": 1705738200,
  "jti": "unique-token-id",
  "user_id": 123,
  "email": "user@example.com",
  "role": "dentist",
  "device_id": "device-fingerprint",
  "session_key": "session-uuid"
}
```

#### Refresh Token Claims
```json
{
  "token_type": "refresh",
  "exp": 1708330200,
  "iat": 1705738200,
  "jti": "refresh-token-id",
  "user_id": 123
}
```

### Token Lifecycle

1. **Token Generation**: During login, both access and refresh tokens are created
2. **Token Validation**: Every API request validates the access token
3. **Token Refresh**: When access token expires, use refresh token to get new access token
4. **Token Blacklisting**: Tokens are blacklisted during logout or security incidents

### Best Practices for Token Handling

#### ✅ Do's
- Store tokens securely (never in localStorage)
- Use HTTPS for all token transmissions
- Implement automatic token refresh
- Handle token expiration gracefully
- Validate tokens on server-side

#### ❌ Don'ts
- Don't store tokens in localStorage or cookies without proper security
- Don't send tokens in URL parameters
- Don't ignore token expiration
- Don't use the same token across multiple applications

## 🛡️ Security Features

### 1. Device Tracking

**How it works:**
- Each login generates a unique device fingerprint
- Device information is stored including browser, OS, and IP
- Users can be logged in from maximum 2 devices simultaneously
- Suspicious device activity triggers security alerts

**Implementation:**
```python
# Device tracking in authentication
device, created = DeviceTracker.get_or_create_device(user, request)
if created:
    # New device detected - may trigger security alert
    SecurityAlert.notify_new_device(user, device)
```

### 2. Location Monitoring

**Features:**
- IP-based geolocation tracking
- VPN/Proxy detection
- Unusual location alerts
- Location-based access restrictions

**Security Flow:**
```python
# Location verification
location = LocationTracker.get_location(user, request)
if location.is_suspicious():
    # Trigger additional verification
    OTPManager.send_location_verification(user)
```

### 3. Rate Limiting

**Protection Against:**
- Brute force attacks
- Password spraying
- API abuse
- DDoS attempts

**Implementation:**
```python
# Rate limiting configuration
RATE_LIMITS = {
    'login': '5/minute',
    'password_reset': '3/hour',
    'email_verification': '10/hour'
}
```

### 4. Session Management

**Features:**
- Comprehensive session tracking
- Session timeout management
- Force logout from all devices
- Session analytics and monitoring

**Session Data:**
```python
# Session tracking
session = UserSession.objects.create(
    user=user,
    device=device,
    location=location,
    jwt_token_id=token_jti,
    expires_at=timezone.now() + timedelta(days=30)
)
```

## 📧 Email Verification & OTP System

### OTP Types

1. **Email Verification** (`email_verification`)
   - Sent during registration
   - 6-digit numeric code
   - 15-minute expiration

2. **Password Reset** (`password_reset`)
   - Sent for forgotten passwords
   - 6-digit numeric code
   - 15-minute expiration

3. **Two-Factor Authentication** (`two_factor`)
   - Sent for suspicious activities
   - 6-digit numeric code
   - 15-minute expiration

### OTP Security

**Generation:**
```python
# Secure OTP generation
otp_code = secrets.randbelow(900000) + 100000  # 6-digit code
otp_hash = bcrypt.hashpw(str(otp_code).encode(), bcrypt.gensalt())
```

**Verification:**
```python
# OTP verification with rate limiting
if not OTPManager.verify_otp(email, otp_code, otp_type):
    # Increment failed attempts
    # Lock account if too many failures
```

## 🔒 Password Security

### Password Requirements
- **Minimum Length**: 8 characters
- **Complexity**: Mix of uppercase, lowercase, numbers, and symbols
- **Common Password Check**: Prevents use of common passwords
- **User Attribute Check**: Prevents passwords similar to email/name

### Password Encryption
```python
# Multi-layer password security
class PasswordSecurity:
    @staticmethod
    def encrypt_password(password):
        # AES encryption for storage
        return AESCrypto.encrypt(password)
    
    @staticmethod
    def hash_password(password):
        # Bcrypt hashing for verification
        return bcrypt.hashpw(password.encode(), bcrypt.gensalt())
```

### Password Reset Flow
1. User requests password reset
2. OTP sent to registered email
3. User enters OTP and new password
4. Password is validated and encrypted
5. Old sessions are invalidated
6. Success confirmation sent

## 🚨 Security Monitoring

### Audit Trail

**Tracked Events:**
- Login attempts (successful and failed)
- Password changes
- Profile updates
- Organization changes
- Device registrations
- Location changes
- Security alerts

**Audit Data:**
```python
# Comprehensive audit logging
AuditLog.objects.create(
    user=user,
    action='login_attempt',
    ip_address=request.META.get('REMOTE_ADDR'),
    user_agent=request.META.get('HTTP_USER_AGENT'),
    result='success',
    details={'device_id': device.id, 'location': location.city}
)
```

### Anomaly Detection

**Monitored Patterns:**
- Unusual login times
- Multiple failed attempts
- New device registrations
- Location changes
- Rapid API requests
- Permission escalation attempts

**Response Actions:**
- Account lockout
- Additional verification required
- Email notifications
- Security team alerts
- Session termination

## 🔧 Implementation Examples

### 1. Frontend Authentication Flow

```javascript
// Login flow
async function login(email, password) {
    try {
        const response = await fetch('/api/auth/login/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ email, password }),
        });
        
        const data = await response.json();
        
        if (data.success) {
            // Store tokens securely
            await secureStorage.setItem('access_token', data.data.access_token);
            await secureStorage.setItem('refresh_token', data.data.refresh_token);
            
            // Set up automatic token refresh
            setupTokenRefresh();
            
            return data.data.user;
        } else {
            throw new Error(data.message);
        }
    } catch (error) {
        console.error('Login failed:', error);
        throw error;
    }
}

// Automatic token refresh
function setupTokenRefresh() {
    const refreshInterval = 50 * 60 * 1000; // 50 minutes
    
    setInterval(async () => {
        try {
            const refreshToken = await secureStorage.getItem('refresh_token');
            const response = await fetch('/api/auth/refresh/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ refresh: refreshToken }),
            });
            
            const data = await response.json();
            if (data.success) {
                await secureStorage.setItem('access_token', data.data.access);
            }
        } catch (error) {
            // Redirect to login if refresh fails
            window.location.href = '/login';
        }
    }, refreshInterval);
}
```

### 2. API Request with Authentication

```javascript
// Authenticated API request
async function makeAuthenticatedRequest(url, options = {}) {
    const token = await secureStorage.getItem('access_token');
    
    const response = await fetch(url, {
        ...options,
        headers: {
            ...options.headers,
            'Authorization': `Bearer ${token}`,
            'Content-Type': 'application/json',
        },
    });
    
    if (response.status === 401) {
        // Token expired, try to refresh
        await refreshToken();
        // Retry the request
        return makeAuthenticatedRequest(url, options);
    }
    
    return response;
}
```

### 3. Role-Based Component Protection

```javascript
// Role-based access control in frontend
function ProtectedComponent({ requiredRoles, children }) {
    const user = useContext(UserContext);
    
    if (!user || !requiredRoles.includes(user.role)) {
        return <div>Access Denied</div>;
    }
    
    return children;
}

// Usage
<ProtectedComponent requiredRoles={['practice_manager', 'superadmin']}>
    <UserManagementPanel />
</ProtectedComponent>
```

## 📱 Mobile App Considerations

### Token Storage
- Use secure storage (iOS Keychain, Android Keystore)
- Never store tokens in plain text
- Implement biometric authentication for token access

### Device Management
- Register device tokens for push notifications
- Handle device rotation scenarios
- Implement offline authentication caching

### Network Security
- Use certificate pinning
- Implement proper SSL/TLS validation
- Handle network errors gracefully

## 🚀 Testing Authentication

### Unit Tests
```python
# Test authentication functionality
class AuthenticationTestCase(TestCase):
    def test_login_success(self):
        user = User.objects.create_user(
            email='test@example.com',
            password='testpass123'
        )
        
        response = self.client.post('/api/auth/login/', {
            'email': 'test@example.com',
            'password': 'testpass123'
        })
        
        self.assertEqual(response.status_code, 200)
        self.assertIn('access_token', response.json()['data'])
    
    def test_invalid_credentials(self):
        response = self.client.post('/api/auth/login/', {
            'email': 'test@example.com',
            'password': 'wrongpass'
        })
        
        self.assertEqual(response.status_code, 401)
```

### Integration Tests
```python
# Test role-based access
class RoleBasedAccessTestCase(TestCase):
    def test_practice_manager_access(self):
        # Create practice manager user
        user = self.create_practice_manager()
        token = self.get_jwt_token(user)
        
        # Test access to user creation
        response = self.client.post('/api/accounts/create-user/', {
            'email': 'dentist@example.com',
            'role': 'dentist',
            'first_name': 'John',
            'last_name': 'Doe'
        }, HTTP_AUTHORIZATION=f'Bearer {token}')
        
        self.assertEqual(response.status_code, 201)
```

## 🔍 Security Best Practices

### For Developers

1. **Never Log Sensitive Data**
   - Don't log passwords, tokens, or PII
   - Use secure logging practices
   - Implement log rotation and retention policies

2. **Validate All Inputs**
   - Use serializers for input validation
   - Implement proper error handling
   - Sanitize all user inputs

3. **Follow OWASP Guidelines**
   - Implement proper authentication
   - Use secure session management
   - Prevent injection attacks
   - Validate all inputs and outputs

4. **Regular Security Audits**
   - Update dependencies regularly
   - Scan for vulnerabilities
   - Monitor security advisories
   - Conduct penetration testing

### For Users

1. **Strong Passwords**
   - Use unique passwords for each account
   - Enable two-factor authentication
   - Change passwords regularly
   - Use password managers

2. **Device Security**
   - Keep devices updated
   - Use secure networks
   - Log out from shared devices
   - Monitor login activity

3. **Email Security**
   - Verify sender before clicking links
   - Report suspicious emails
   - Use secure email providers
   - Enable email encryption

## 🆘 Troubleshooting

### Common Issues

1. **Token Expired**
   - Use refresh token to get new access token
   - Implement automatic token refresh
   - Handle expiration gracefully

2. **Permission Denied**
   - Verify user role and permissions
   - Check if email is verified
   - Ensure proper authentication

3. **Account Locked**
   - Wait for automatic unlock (30 minutes)
   - Contact administrator for manual unlock
   - Check for suspicious activity

4. **Device Limit Reached**
   - Force logout from old devices
   - Use device management features
   - Contact support if needed

### Error Codes

| Code | Description | Solution |
|------|-------------|----------|
| 401 | Unauthorized | Check token validity |
| 403 | Forbidden | Verify permissions |
| 423 | Locked | Account temporarily locked |
| 429 | Too Many Requests | Implement rate limiting |

---

This authentication guide provides comprehensive information for implementing secure authentication in your applications. For additional security questions or concerns, please contact our security team at security@clinident.com. 