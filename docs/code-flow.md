# Code Flow Documentation

This document explains the flow of each API endpoint in simple terms, showing how requests are processed through the system.

## 🔐 Authentication Flows

### 1. User Registration Flow

```
📱 Client Request → 🔍 Validation → 🗄️ Database → 📧 Email → ✅ Response
```

**Step-by-step:**
1. **Client sends registration data** (email, password, names)
2. **Validation checks** (email format, password strength, duplicate email)
3. **Create user record** in database with unverified status
4. **Generate OTP** and save to database
5. **Send verification email** with OTP code
6. **Return success response** with user UUID

**Key Files:**
- `authentication/views.py` - RegisterView
- `accounts/models.py` - User model
- `authentication/utils.py` - OTPManager
- `utils/email_utils.py` - Email sending

### 2. User Login Flow

```
📱 Login Request → 🔍 Auth Check → 🖥️ Device Track → 📍 Location → 🔑 JWT → ✅ Response
```

**Step-by-step:**
1. **Receive login credentials** (email, password)
2. **Rate limiting check** (prevent brute force)
3. **Authenticate user** (verify password)
4. **Security checks** (account locked, email verified)
5. **Track device** (browser, OS, IP address)
6. **Check location** (geolocation, VPN detection)
7. **Generate JWT tokens** (access + refresh)
8. **Create session record** (device, location, tokens)
9. **Return tokens and user info**

**Key Files:**
- `authentication/views.py` - CustomTokenObtainPairView
- `authentication/utils.py` - DeviceTracker, LocationTracker
- `accounts/models.py` - LoginAttempt, UserSession

### 3. Token Refresh Flow

```
📱 Refresh Request → 🔍 Token Check → 🖥️ Session Update → 🔑 New Token → ✅ Response
```

**Step-by-step:**
1. **Receive refresh token**
2. **Validate refresh token** (not expired, not blacklisted)
3. **Find user session** using token JTI
4. **Update session activity** (last used timestamp)
5. **Generate new access token** with same device/session info
6. **Return new access token**

**Key Files:**
- `authentication/views.py` - CustomTokenRefreshView
- `authentication/utils.py` - SessionManager

## 👥 User Management Flows

### 1. Create User Flow (Practice Manager)

```
📱 Create Request → 🔍 Permission Check → 🔐 Password Gen → 🗄️ Save User → 📧 Send Creds → ✅ Response
```

**Step-by-step:**
1. **Check permissions** (only Practice Manager/Super Admin)
2. **Validate user data** (email, names, role)
3. **Check organization access** (Practice Manager can only add to their org)
4. **Generate secure password** (system-generated)
5. **Create user record** with encrypted password
6. **Create organization membership** (link user to organization)
7. **Send credentials email** with login details
8. **Return user info** with organization details

**Key Files:**
- `accounts/views.py` - UserCreateView
- `accounts/models.py` - User, OrganizationMember
- `utils/crypto_utils.py` - Password encryption

### 2. List Users Flow

```
📱 List Request → 🔍 Role Check → 🗄️ Filter Query → 📊 Stats → ✅ Response
```

**Step-by-step:**
1. **Check user role** (Practice Manager sees their org, Super Admin sees all)
2. **Build query filter** based on permissions
3. **Execute optimized query** with joins and aggregations
4. **Calculate statistics** (total users, active users, growth)
5. **Apply pagination** (default 20 items per page)
6. **Return users list** with metadata

**Key Files:**
- `accounts/views.py` - UserListView
- `accounts/serializers.py` - UserSerializer

## 🏥 Organization Management Flows

### 1. Create Organization Flow

```
📱 Create Request → 🔍 Permission Check → 🔤 Generate Slug → 🗄️ Save Org → 👥 Add Member → ✅ Response
```

**Step-by-step:**
1. **Check permissions** (Practice Manager/Super Admin)
2. **Validate organization data** (name, type, contact info)
3. **Generate unique slug** from organization name
4. **Create organization record** with all details
5. **Create membership** (link creator as primary member)
6. **Set organization as active** and verified if Super Admin
7. **Return organization details** with membership info

**Key Files:**
- `accounts/views.py` - OrganizationCreateView
- `accounts/models.py` - Organization, OrganizationMember

### 2. List Organizations Flow

```
📱 List Request → 🔍 Role Check → 🗄️ Query Filter → 📊 Calculate Stats → ✅ Response
```

**Step-by-step:**
1. **Check user role** (determines data access level)
2. **Build query** (Practice Manager: their orgs, Super Admin: all orgs)
3. **Join member data** (efficient query with relationships)
4. **Calculate statistics** (member counts, role distribution)
5. **Apply organization filters** (active, verified status)
6. **Return organizations** with comprehensive stats

**Key Files:**
- `accounts/views.py` - OrganizationListView
- `accounts/serializers.py` - OrganizationSerializer

## 🔒 Security Flows

### 1. Password Reset Flow

```
📱 Forgot Request → 🔍 User Check → 🔐 Generate OTP → 📧 Send Email → ✅ Response
```

**Step-by-step:**
1. **Receive email address** for password reset
2. **Find user account** (return success even if not found for security)
3. **Generate OTP code** (6-digit random number)
4. **Hash and save OTP** with expiration time
5. **Send reset email** with OTP code
6. **Return success message** (don't reveal if user exists)

**Key Files:**
- `authentication/views.py` - ForgotPasswordView
- `authentication/utils.py` - OTPManager
- `utils/email_utils.py` - Password reset email

### 2. Device Tracking Flow

```
📱 Login Request → 🔍 Parse Headers → 🖥️ Create/Update Device → 📍 Get Location → 🗄️ Save Session
```

**Step-by-step:**
1. **Parse user agent** (browser, OS, device type)
2. **Generate device fingerprint** (unique identifier)
3. **Check existing device** (same user + device combo)
4. **Update device info** (IP, last used, trust status)
5. **Get geolocation** (country, city from IP)
6. **Create session record** (links user, device, location)
7. **Check device limits** (max 2 concurrent devices)

**Key Files:**
- `authentication/utils.py` - DeviceTracker, LocationTracker
- `accounts/models.py` - UserDevice, UserLocation, UserSession

### 3. Session Management Flow

```
📱 API Request → 🔍 JWT Check → 🖥️ Session Validate → 🔄 Update Activity → ✅ Continue
```

**Step-by-step:**
1. **Extract JWT token** from Authorization header
2. **Validate token** (signature, expiration, blacklist)
3. **Find session record** using token JTI claim
4. **Check session status** (active, not expired)
5. **Update last activity** timestamp
6. **Continue processing** request with user context

**Key Files:**
- `authentication/middleware.py` - RoleBasedAuthMiddleware
- `authentication/utils.py` - SessionManager

## 📧 Email & OTP Flows

### 1. Email Verification Flow

```
📱 Verify Request → 🔍 OTP Check → 🗄️ Update User → 📧 Welcome Email → ✅ Response
```

**Step-by-step:**
1. **Receive email and OTP** from user
2. **Find OTP record** (email, type, not used, not expired)
3. **Validate OTP hash** (compare with stored hash)
4. **Mark OTP as used** (prevent reuse)
5. **Update user status** (set email_verified = True)
6. **Send welcome email** (account activated)
7. **Return success response** with user info

**Key Files:**
- `authentication/views.py` - EmailVerificationView
- `authentication/utils.py` - OTPManager
- `accounts/models.py` - OTP, User

### 2. OTP Generation Flow

```
🔐 Generate Request → 🎲 Random Code → 🔒 Hash Code → 🗄️ Save OTP → 📧 Send Code
```

**Step-by-step:**
1. **Generate 6-digit code** (random number)
2. **Hash the code** (bcrypt for security)
3. **Set expiration time** (15 minutes from now)
4. **Save OTP record** (user, type, hash, expiry)
5. **Invalidate old OTPs** (same user + type)
6. **Send code via email** (formatted message)

**Key Files:**
- `authentication/utils.py` - OTPManager
- `utils/crypto_utils.py` - Hashing functions

## 🔄 Middleware Processing Flow

### 1. Request Processing Chain

```
📱 Request → 🔒 CORS → 🔐 Auth → 👤 Permissions → 🎯 View → 📤 Response
```

**Step-by-step:**
1. **CORS Middleware** (check allowed origins)
2. **Authentication Middleware** (parse JWT, load user)
3. **Permission Middleware** (check role-based access)
4. **View Processing** (execute business logic)
5. **Response Formatting** (standardize response format)
6. **Return to client** (JSON response)

**Key Files:**
- `core_services/settings.py` - Middleware configuration
- `authentication/middleware.py` - Custom auth middleware
- `authentication/permissions.py` - Permission classes

### 2. Error Handling Flow

```
❌ Exception → 🔍 Error Type → 📝 Log Error → 🔄 Format Response → 📤 Return Error
```

**Step-by-step:**
1. **Exception occurs** (validation, permission, system error)
2. **Determine error type** (client error vs server error)
3. **Log error details** (for debugging and monitoring)
4. **Format error response** (consistent structure)
5. **Return appropriate status** (400, 401, 403, 500, etc.)

**Key Files:**
- `utils/api_response.py` - APIResponseBuilder
- `authentication/views.py` - Error handling in views

## 📊 Data Flow Patterns

### 1. Database Query Optimization

```
📱 Request → 🔍 Query Builder → 🗄️ Optimized Query → 📊 Results → 🔄 Serialization → 📤 Response
```

**Optimization Techniques:**
- **Select Related** (join related tables)
- **Prefetch Related** (efficient many-to-many queries)
- **Aggregate Queries** (count, sum in single query)
- **Pagination** (limit results, offset for pages)
- **Indexing** (database indexes for fast lookups)

### 2. Caching Strategy

```
📱 Request → 🔍 Cache Check → 💾 Cache Hit/Miss → 🗄️ Database → 💾 Cache Update → 📤 Response
```

**Cache Levels:**
- **Session Cache** (Redis for user sessions)
- **Query Cache** (Database query results)
- **Object Cache** (Serialized model instances)
- **Page Cache** (Full page responses)

## 🔧 Utility Functions Flow

### 1. Email Sending Flow

```
📧 Email Request → 🔍 Template Select → 🎨 Render HTML → 📤 SMTP Send → 📝 Log Result
```

**Key Functions:**
- `send_verification_email(user, otp_code)`
- `send_password_reset_email(user, otp_code)`
- `send_welcome_email(user)`
- `send_password_to_user(user, password)`

### 2. Cryptography Flow

```
🔐 Encrypt Request → 🔑 Key Generation → 🔒 AES Encryption → 💾 Store Encrypted → 🔓 Decrypt on Read
```

**Key Functions:**
- `encrypt_password(password)` - AES encryption
- `decrypt_password(encrypted)` - AES decryption
- `hash_password(password)` - Bcrypt hashing
- `verify_password(password, hash)` - Password verification

---

## 🎯 Summary

This flow documentation shows how each API processes requests through a series of well-defined steps. The architecture emphasizes:

- **Security First**: Every flow includes security checks
- **Performance**: Optimized queries and caching
- **Reliability**: Comprehensive error handling
- **Auditability**: Detailed logging and tracking
- **Scalability**: Efficient resource usage

Each flow is designed to be maintainable, testable, and secure, following Django and REST API best practices. 