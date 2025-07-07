# API Reference Guide

This comprehensive API reference covers all endpoints, request/response formats, and includes real-world examples for different user roles in dental practice management.

## 📋 Table of Contents

1. [Authentication APIs](#authentication-apis)
2. [User Management APIs](#user-management-apis)
3. [Organization Management APIs](#organization-management-apis)
4. [Security & Session Management APIs](#security--session-management-apis)
5. [Response Format Standards](#response-format-standards)
6. [Error Handling](#error-handling)
7. [Role-Based Examples](#role-based-examples)

---

## 🔐 Authentication APIs

### Base URL
```
POST /api/auth/
```

### 1. User Registration

**Endpoint:** `POST /api/auth/register/`

**Description:** Register a new user account with email verification required.

**Request Body:**
```json
{
    "email": "string (required)",
    "password": "string (required, min 8 chars)",
    "first_name": "string (required)",
    "last_name": "string (required)",
    "middle_name": "string (optional)"
}
```

**Response Example:**
```json
{
    "success": true,
    "message": "User registered successfully. Please verify your email.",
    "data": {
        "user": {
            "uuid": "f47ac10b-58cc-4372-a567-0e02b2c3d479",
            "email": "dentist@example.com",
            "first_name": "John",
            "last_name": "Doe",
            "role": "practice_manager",
            "is_email_verified": false,
            "created_at": "2025-01-15T10:30:00Z"
        }
    },
    "timestamp": "2025-01-15T10:30:00Z"
}
```

**Role-Based Example - New Dental Practice:**
```bash
# Practice Manager registering their dental practice
curl -X POST https://api.clinident.com/api/auth/register/ \
  -H "Content-Type: application/json" \
  -d '{
    "email": "manager@brightsmiles.com",
    "password": "BrightSmiles2025!",
    "first_name": "Sarah",
    "last_name": "Johnson",
    "middle_name": "Marie"
  }'
```

### 2. User Login

**Endpoint:** `POST /api/auth/login/`

**Description:** Authenticate user with device tracking and location monitoring.

**Request Body:**
```json
{
    "email": "string (required)",
    "password": "string (required)"
}
```

**Response Example:**
```json
{
    "success": true,
    "message": "Login successful",
    "data": {
        "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
        "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
        "user": {
            "uuid": "f47ac10b-58cc-4372-a567-0e02b2c3d479",
            "email": "dentist@example.com",
            "full_name": "Dr. John Doe",
            "role": "dentist",
            "is_email_verified": true,
            "organizations": [
                {
                    "uuid": "org-uuid-123",
                    "name": "Bright Smiles Dental",
                    "is_primary": true
                }
            ]
        },
        "device_info": {
            "device_id": "device-123",
            "is_new_device": false,
            "device_type": "desktop"
        },
        "session_info": {
            "session_key": "session-abc-123",
            "expires_at": "2025-02-14T10:30:00Z"
        }
    },
    "timestamp": "2025-01-15T10:30:00Z"
}
```

**Role-Based Examples:**

**Dentist Login:**
```bash
# Dentist logging in from their office computer
curl -X POST https://api.clinident.com/api/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{
    "email": "dr.smith@brightsmiles.com",
    "password": "DentistSecure123!"
  }'
```

**Practice Manager Login:**
```bash
# Practice Manager logging in from mobile device
curl -X POST https://api.clinident.com/api/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{
    "email": "manager@brightsmiles.com",
    "password": "ManagerSecure123!"
  }'
```

**Super Admin Login:**
```bash
# Super Admin logging in for system administration
curl -X POST https://api.clinident.com/api/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{
    "email": "admin@clinident.com",
    "password": "AdminSecure123!"
  }'
```

### 3. Token Refresh

**Endpoint:** `POST /api/auth/refresh/`

**Description:** Refresh access token using refresh token.

**Request Body:**
```json
{
    "refresh": "string (required)"
}
```

**Response Example:**
```json
{
    "success": true,
    "message": "Token refreshed successfully",
    "data": {
        "access": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
        "refresh": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
        "expires_at": "2025-01-15T11:30:00Z"
    },
    "timestamp": "2025-01-15T10:30:00Z"
}
```

### 4. Email Verification

**Endpoint:** `POST /api/auth/verify-email/`

**Description:** Verify user email using OTP code.

**Request Body:**
```json
{
    "email": "string (required)",
    "otp": "string (required, 6 digits)"
}
```

**Response Example:**
```json
{
    "success": true,
    "message": "Email verified successfully",
    "data": {
        "user": {
            "uuid": "f47ac10b-58cc-4372-a567-0e02b2c3d479",
            "email": "dentist@example.com",
            "is_email_verified": true,
            "verified_at": "2025-01-15T10:30:00Z"
        }
    },
    "timestamp": "2025-01-15T10:30:00Z"
}
```

### 5. Forgot Password

**Endpoint:** `POST /api/auth/forgot-password/`

**Description:** Request password reset email with OTP.

**Request Body:**
```json
{
    "email": "string (required)"
}
```

**Response Example:**
```json
{
    "success": true,
    "message": "Password reset email sent successfully",
    "data": {
        "email": "dentist@example.com",
        "otp_sent": true,
        "expires_at": "2025-01-15T11:30:00Z"
    },
    "timestamp": "2025-01-15T10:30:00Z"
}
```

### 6. Reset Password

**Endpoint:** `POST /api/auth/reset-password/`

**Description:** Reset password using OTP code.

**Request Body:**
```json
{
    "email": "string (required)",
    "otp": "string (required, 6 digits)",
    "new_password": "string (required, min 8 chars)"
}
```

**Response Example:**
```json
{
    "success": true,
    "message": "Password reset successfully",
    "data": {
        "user": {
            "uuid": "f47ac10b-58cc-4372-a567-0e02b2c3d479",
            "email": "dentist@example.com",
            "password_changed_at": "2025-01-15T10:30:00Z"
        }
    },
    "timestamp": "2025-01-15T10:30:00Z"
}
```

### 7. User Logout

**Endpoint:** `POST /api/auth/logout/`

**Description:** Logout user and invalidate current session.

**Headers:**
```
Authorization: Bearer <access_token>
```

**Request Body:**
```json
{
    "refresh_token": "string (required)"
}
```

**Response Example:**
```json
{
    "success": true,
    "message": "Logout successful",
    "data": {
        "session_ended": true,
        "logout_time": "2025-01-15T10:30:00Z"
    },
    "timestamp": "2025-01-15T10:30:00Z"
}
```

---

## 👥 User Management APIs

### Base URL
```
/api/accounts/
```

### 1. List Users

**Endpoint:** `GET /api/accounts/users`

**Description:** List users with role-based filtering and statistics.

**Required Roles:** `practice_manager`, `superadmin`

**Headers:**
```
Authorization: Bearer <access_token>
```

**Query Parameters:**
- `page`: Page number for pagination (default: 1)
- `page_size`: Number of items per page (default: 20)

**Response Example:**
```json
{
    "success": true,
    "message": "Users fetched successfully",
    "data": {
        "users": [
            {
                "uuid": "f47ac10b-58cc-4372-a567-0e02b2c3d479",
                "email": "dr.smith@brightsmiles.com",
                "full_name": "Dr. John Smith",
                "role": "dentist",
                "is_active": true,
                "is_email_verified": true,
                "created_at": "2025-01-10T09:00:00Z",
                "last_login": "2025-01-15T08:30:00Z",
                "organizations": [
                    {
                        "uuid": "org-uuid-123",
                        "name": "Bright Smiles Dental",
                        "role": "dentist",
                        "is_primary": true
                    }
                ]
            }
        ],
        "total_count": 15,
        "total_count_increased_last_month": 3,
        "total_active_users": 14,
        "total_active_users_increased_last_month": 2,
        "pagination": {
            "page": 1,
            "page_size": 20,
            "total_pages": 1,
            "has_next": false,
            "has_previous": false
        }
    },
    "timestamp": "2025-01-15T10:30:00Z"
}
```

**Role-Based Examples:**

**Practice Manager - View Team:**
```bash
# Practice Manager viewing their dental team
curl -X GET https://api.clinident.com/api/accounts/users \
  -H "Authorization: Bearer <practice_manager_token>"
```

**Super Admin - View All Users:**
```bash
# Super Admin viewing all users across all practices
curl -X GET https://api.clinident.com/api/accounts/users \
  -H "Authorization: Bearer <superadmin_token>"
```

### 2. Create User

**Endpoint:** `POST /api/accounts/create-user/`

**Description:** Create a new user with role-based restrictions.

**Required Roles:** `practice_manager`, `superadmin`

**Headers:**
```
Authorization: Bearer <access_token>
```

**Request Body:**
```json
{
    "email": "string (required)",
    "first_name": "string (required)",
    "last_name": "string (required)",
    "middle_name": "string (optional)",
    "role": "string (required: 'dentist', 'practice_manager', 'superadmin')",
    "organization_uuid": "string (required for practice_manager)"
}
```

**Response Example:**
```json
{
    "success": true,
    "message": "User created successfully. Login credentials sent to email.",
    "data": {
        "user": {
            "uuid": "new-user-uuid-456",
            "email": "new.dentist@brightsmiles.com",
            "full_name": "Dr. Jane Wilson",
            "role": "dentist",
            "is_active": true,
            "is_email_verified": false,
            "is_system_generated_password": true,
            "created_at": "2025-01-15T10:30:00Z",
            "organization_membership": {
                "uuid": "org-uuid-123",
                "name": "Bright Smiles Dental",
                "status": "active",
                "joined_at": "2025-01-15T10:30:00Z"
            }
        }
    },
    "timestamp": "2025-01-15T10:30:00Z"
}
```

**Role-Based Examples:**

**Practice Manager - Add New Dentist:**
```bash
# Practice Manager adding a new dentist to their practice
curl -X POST https://api.clinident.com/api/accounts/create-user/ \
  -H "Authorization: Bearer <practice_manager_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "dr.wilson@brightsmiles.com",
    "first_name": "Jane",
    "last_name": "Wilson",
    "role": "dentist"
  }'
```

**Super Admin - Add Practice Manager:**
```bash
# Super Admin adding a new practice manager to a specific practice
curl -X POST https://api.clinident.com/api/accounts/create-user/ \
  -H "Authorization: Bearer <superadmin_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "manager@newpractice.com",
    "first_name": "Michael",
    "last_name": "Johnson",
    "role": "practice_manager",
    "organization_uuid": "org-uuid-456"
  }'
```

### 3. Get User Profile

**Endpoint:** `GET /api/accounts/profile`

**Description:** Get current user's profile information.

**Required Roles:** `dentist`, `practice_manager`, `superadmin`

**Headers:**
```
Authorization: Bearer <access_token>
```

**Response Example:**
```json
{
    "success": true,
    "message": "Profile fetched successfully",
    "data": {
        "user": {
            "uuid": "f47ac10b-58cc-4372-a567-0e02b2c3d479",
            "email": "dr.smith@brightsmiles.com",
            "full_name": "Dr. John Smith",
            "first_name": "John",
            "last_name": "Smith",
            "middle_name": "Michael",
            "role": "dentist",
            "is_active": true,
            "is_email_verified": true,
            "created_at": "2025-01-10T09:00:00Z",
            "last_login": "2025-01-15T08:30:00Z",
            "details": {
                "phone_number": "+1234567890",
                "license_number": "DDS-12345",
                "specialization": "General Dentistry",
                "years_of_experience": 8,
                "address": {
                    "address_line_1": "123 Main St",
                    "city": "Boston",
                    "state": "MA",
                    "postal_code": "02101",
                    "country": "USA"
                },
                "profile_picture": "https://api.clinident.com/media/profiles/user-123.jpg"
            },
            "organizations": [
                {
                    "uuid": "org-uuid-123",
                    "name": "Bright Smiles Dental",
                    "role": "dentist",
                    "is_primary": true,
                    "status": "active",
                    "joined_at": "2025-01-10T09:00:00Z"
                }
            ]
        }
    },
    "timestamp": "2025-01-15T10:30:00Z"
}
```

### 4. Change Password

**Endpoint:** `POST /api/accounts/change-password/`

**Description:** Change user's password with current password verification.

**Required Roles:** `dentist`, `practice_manager`, `superadmin`

**Headers:**
```
Authorization: Bearer <access_token>
```

**Request Body:**
```json
{
    "current_password": "string (required)",
    "new_password": "string (required, min 8 chars)",
    "confirm_password": "string (required)"
}
```

**Response Example:**
```json
{
    "success": true,
    "message": "Password changed successfully",
    "data": {
        "password_changed_at": "2025-01-15T10:30:00Z",
        "requires_login": true
    },
    "timestamp": "2025-01-15T10:30:00Z"
}
```

---

## 🏥 Organization Management APIs

### Base URL
```
/api/accounts/organizations/
```

### 1. List Organizations

**Endpoint:** `GET /api/accounts/organizations/`

**Description:** List organizations with role-based filtering and comprehensive statistics.

**Required Roles:** `practice_manager`, `superadmin`

**Headers:**
```
Authorization: Bearer <access_token>
```

**Response Example:**
```json
{
    "success": true,
    "message": "Organizations fetched successfully",
    "data": {
        "organizations": [
            {
                "uuid": "org-uuid-123",
                "name": "Bright Smiles Dental",
                "slug": "bright-smiles-dental",
                "organization_type": "dental_clinic",
                "email": "info@brightsmiles.com",
                "phone": "+1234567890",
                "website": "https://brightsmiles.com",
                "address": {
                    "address_line_1": "123 Dental Ave",
                    "city": "Boston",
                    "state": "MA",
                    "postal_code": "02101",
                    "country": "USA"
                },
                "is_active": true,
                "is_verified": true,
                "created_at": "2025-01-01T00:00:00Z",
                "member_count": 8,
                "active_member_count": 7,
                "role_distribution": {
                    "dentist": 5,
                    "practice_manager": 1,
                    "superadmin": 0
                },
                "user_membership": {
                    "status": "active",
                    "is_primary": true,
                    "joined_at": "2025-01-01T00:00:00Z"
                }
            }
        ],
        "total_count": 1,
        "statistics": {
            "total_organizations": 1,
            "total_members": 8,
            "total_active_members": 7,
            "organizations_created_last_month": 0
        }
    },
    "timestamp": "2025-01-15T10:30:00Z"
}
```

**Role-Based Examples:**

**Practice Manager - View Their Practice:**
```bash
# Practice Manager viewing their practice details
curl -X GET https://api.clinident.com/api/accounts/organizations/ \
  -H "Authorization: Bearer <practice_manager_token>"
```

**Super Admin - View All Practices:**
```bash
# Super Admin viewing all practices in the system
curl -X GET https://api.clinident.com/api/accounts/organizations/ \
  -H "Authorization: Bearer <superadmin_token>"
```

### 2. Create Organization

**Endpoint:** `POST /api/accounts/organizations/create/`

**Description:** Create a new dental practice organization.

**Required Roles:** `practice_manager`, `superadmin`

**Headers:**
```
Authorization: Bearer <access_token>
```

**Request Body:**
```json
{
    "name": "string (required)",
    "organization_type": "string (required)",
    "email": "string (optional)",
    "phone": "string (optional)",
    "website": "string (optional)",
    "address_line_1": "string (optional)",
    "address_line_2": "string (optional)",
    "city": "string (optional)",
    "state": "string (optional)",
    "postal_code": "string (optional)",
    "country": "string (optional)",
    "license_number": "string (optional)",
    "tax_id": "string (optional)"
}
```

**Response Example:**
```json
{
    "success": true,
    "message": "Organization created successfully",
    "data": {
        "organization": {
            "uuid": "new-org-uuid-789",
            "name": "Downtown Dental Care",
            "slug": "downtown-dental-care",
            "organization_type": "dental_clinic",
            "email": "info@downtowndental.com",
            "phone": "+1987654321",
            "website": "https://downtowndental.com",
            "address": {
                "address_line_1": "456 Downtown St",
                "city": "New York",
                "state": "NY",
                "postal_code": "10001",
                "country": "USA"
            },
            "is_active": true,
            "is_verified": false,
            "created_at": "2025-01-15T10:30:00Z",
            "created_by": "f47ac10b-58cc-4372-a567-0e02b2c3d479"
        },
        "membership": {
            "status": "active",
            "is_primary": true,
            "joined_at": "2025-01-15T10:30:00Z"
        }
    },
    "timestamp": "2025-01-15T10:30:00Z"
}
```

**Role-Based Example:**

**Practice Manager - Create New Practice:**
```bash
# Practice Manager creating a new dental practice
curl -X POST https://api.clinident.com/api/accounts/organizations/create/ \
  -H "Authorization: Bearer <practice_manager_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Downtown Dental Care",
    "organization_type": "dental_clinic",
    "email": "info@downtowndental.com",
    "phone": "+1987654321",
    "website": "https://downtowndental.com",
    "address_line_1": "456 Downtown St",
    "city": "New York",
    "state": "NY",
    "postal_code": "10001",
    "country": "USA",
    "license_number": "NY-DENTAL-2025-001"
  }'
```

### 3. Get Organization Members

**Endpoint:** `GET /api/accounts/organizations/members/`

**Description:** List members of an organization with detailed information.

**Required Roles:** `practice_manager`, `superadmin`

**Headers:**
```
Authorization: Bearer <access_token>
```

**Query Parameters (Super Admin only):**
- `organization_uuid`: UUID of the organization to view members

**Response Example:**
```json
{
    "success": true,
    "message": "Organization members fetched successfully",
    "data": {
        "organization": {
            "uuid": "org-uuid-123",
            "name": "Bright Smiles Dental",
            "organization_type": "dental_clinic"
        },
        "members": [
            {
                "uuid": "member-uuid-1",
                "user": {
                    "uuid": "f47ac10b-58cc-4372-a567-0e02b2c3d479",
                    "email": "dr.smith@brightsmiles.com",
                    "full_name": "Dr. John Smith",
                    "role": "dentist",
                    "is_active": true,
                    "last_login": "2025-01-15T08:30:00Z"
                },
                "status": "active",
                "is_primary": false,
                "joined_at": "2025-01-10T09:00:00Z",
                "employee_id": "EMP-001",
                "department": "Clinical",
                "job_title": "General Dentist"
            },
            {
                "uuid": "member-uuid-2",
                "user": {
                    "uuid": "manager-uuid-456",
                    "email": "manager@brightsmiles.com",
                    "full_name": "Sarah Johnson",
                    "role": "practice_manager",
                    "is_active": true,
                    "last_login": "2025-01-15T09:15:00Z"
                },
                "status": "active",
                "is_primary": true,
                "joined_at": "2025-01-01T00:00:00Z",
                "employee_id": "EMP-MANAGER",
                "department": "Administration",
                "job_title": "Practice Manager"
            }
        ],
        "total_members": 2,
        "role_distribution": {
            "dentist": 1,
            "practice_manager": 1,
            "superadmin": 0
        }
    },
    "timestamp": "2025-01-15T10:30:00Z"
}
```

---

## 🔒 Security & Session Management APIs

### 1. Get User Info

**Endpoint:** `GET /api/auth/user-info/`

**Description:** Get current user information with organization details.

**Required Roles:** `dentist`, `practice_manager`, `superadmin`

**Headers:**
```
Authorization: Bearer <access_token>
```

**Response Example:**
```json
{
    "success": true,
    "message": "User info fetched successfully",
    "data": {
        "user": {
            "uuid": "f47ac10b-58cc-4372-a567-0e02b2c3d479",
            "email": "dr.smith@brightsmiles.com",
            "full_name": "Dr. John Smith",
            "role": "dentist",
            "is_active": true,
            "is_email_verified": true,
            "last_login": "2025-01-15T08:30:00Z"
        },
        "organizations": [
            {
                "uuid": "org-uuid-123",
                "name": "Bright Smiles Dental",
                "organization_type": "dental_clinic",
                "is_primary": true,
                "status": "active",
                "role": "dentist"
            }
        ],
        "permissions": {
            "can_manage_users": false,
            "can_view_all_users": false,
            "can_manage_organization": false,
            "can_access_admin": false
        }
    },
    "timestamp": "2025-01-15T10:30:00Z"
}
```

### 2. Force Logout All Devices

**Endpoint:** `POST /api/auth/force-logout-all-devices/`

**Description:** Force logout from all devices for security purposes.

**Required Roles:** `dentist`, `practice_manager`, `superadmin`

**Headers:**
```
Authorization: Bearer <access_token>
```

**Response Example:**
```json
{
    "success": true,
    "message": "Successfully logged out from all devices",
    "data": {
        "sessions_ended": 3,
        "devices_logged_out": ["device-123", "device-456", "device-789"],
        "force_logout_at": "2025-01-15T10:30:00Z"
    },
    "timestamp": "2025-01-15T10:30:00Z"
}
```

---

## 📊 Response Format Standards

### Success Response Format
```json
{
    "success": true,
    "message": "Operation completed successfully",
    "data": {
        // Response data object
    },
    "timestamp": "2025-01-15T10:30:00Z"
}
```

### Error Response Format
```json
{
    "success": false,
    "message": "Error message describing what went wrong",
    "errors": {
        "field_name": ["Error message for this field"]
    },
    "status_code": 400,
    "timestamp": "2025-01-15T10:30:00Z"
}
```

### Pagination Format
```json
{
    "pagination": {
        "page": 1,
        "page_size": 20,
        "total_items": 150,
        "total_pages": 8,
        "has_next": true,
        "has_previous": false,
        "next_page": 2,
        "previous_page": null
    }
}
```

---

## ⚠️ Error Handling

### Common HTTP Status Codes

| Status Code | Description | Example |
|-------------|-------------|---------|
| 200 | Success | Request completed successfully |
| 201 | Created | Resource created successfully |
| 400 | Bad Request | Invalid request data |
| 401 | Unauthorized | Authentication required |
| 403 | Forbidden | Insufficient permissions |
| 404 | Not Found | Resource not found |
| 409 | Conflict | Resource already exists |
| 422 | Validation Error | Data validation failed |
| 429 | Too Many Requests | Rate limit exceeded |
| 500 | Internal Server Error | Server error occurred |

### Error Examples

**Validation Error (400):**
```json
{
    "success": false,
    "message": "Validation failed",
    "errors": {
        "email": ["This field is required."],
        "password": ["Password must be at least 8 characters long."]
    },
    "status_code": 400,
    "timestamp": "2025-01-15T10:30:00Z"
}
```

**Authentication Error (401):**
```json
{
    "success": false,
    "message": "Invalid email or password",
    "status_code": 401,
    "timestamp": "2025-01-15T10:30:00Z"
}
```

**Permission Error (403):**
```json
{
    "success": false,
    "message": "You don't have permission to access this resource",
    "status_code": 403,
    "timestamp": "2025-01-15T10:30:00Z"
}
```

**Rate Limit Error (429):**
```json
{
    "success": false,
    "message": "Too many login attempts. Please try again in 15 minutes.",
    "status_code": 429,
    "timestamp": "2025-01-15T10:30:00Z"
}
```

---

## 🎭 Role-Based Examples

### Scenario 1: New Dental Practice Setup

**Step 1: Practice Manager Registration**
```bash
# Practice Manager registers for a new dental practice
curl -X POST https://api.clinident.com/api/auth/register/ \
  -H "Content-Type: application/json" \
  -d '{
    "email": "manager@newdental.com",
    "password": "SecurePassword123!",
    "first_name": "Alice",
    "last_name": "Wilson"
  }'
```

**Step 2: Email Verification**
```bash
# Practice Manager verifies email with OTP
curl -X POST https://api.clinident.com/api/auth/verify-email/ \
  -H "Content-Type: application/json" \
  -d '{
    "email": "manager@newdental.com",
    "otp": "123456"
  }'
```

**Step 3: Create Organization**
```bash
# Practice Manager creates their dental practice
curl -X POST https://api.clinident.com/api/accounts/organizations/create/ \
  -H "Authorization: Bearer <manager_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "New Dental Practice",
    "organization_type": "dental_clinic",
    "email": "info@newdental.com",
    "phone": "+1234567890",
    "address_line_1": "123 Dental Street",
    "city": "Boston",
    "state": "MA",
    "postal_code": "02101",
    "country": "USA"
  }'
```

**Step 4: Add Dentist**
```bash
# Practice Manager adds a dentist to their practice
curl -X POST https://api.clinident.com/api/accounts/create-user/ \
  -H "Authorization: Bearer <manager_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "dr.jones@newdental.com",
    "first_name": "Robert",
    "last_name": "Jones",
    "role": "dentist"
  }'
```

### Scenario 2: Dentist Daily Workflow

**Step 1: Dentist Login**
```bash
# Dentist logs in from office computer
curl -X POST https://api.clinident.com/api/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{
    "email": "dr.jones@newdental.com",
    "password": "DentistPassword123!"
  }'
```

**Step 2: Check Profile**
```bash
# Dentist checks their profile information
curl -X GET https://api.clinident.com/api/accounts/profile \
  -H "Authorization: Bearer <dentist_token>"
```

**Step 3: Change Password**
```bash
# Dentist changes their password
curl -X POST https://api.clinident.com/api/accounts/change-password/ \
  -H "Authorization: Bearer <dentist_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "current_password": "DentistPassword123!",
    "new_password": "NewSecurePassword123!",
    "confirm_password": "NewSecurePassword123!"
  }'
```

### Scenario 3: Super Admin System Management

**Step 1: Super Admin Login**
```bash
# Super Admin logs in for system administration
curl -X POST https://api.clinident.com/api/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{
    "email": "admin@clinident.com",
    "password": "SuperAdminPassword123!"
  }'
```

**Step 2: View All Organizations**
```bash
# Super Admin views all dental practices
curl -X GET https://api.clinident.com/api/accounts/organizations/ \
  -H "Authorization: Bearer <superadmin_token>"
```

**Step 3: Create Practice Manager**
```bash
# Super Admin creates a practice manager for a specific organization
curl -X POST https://api.clinident.com/api/accounts/create-user/ \
  -H "Authorization: Bearer <superadmin_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "manager@specificdental.com",
    "first_name": "Maria",
    "last_name": "Garcia",
    "role": "practice_manager",
    "organization_uuid": "org-uuid-specific-123"
  }'
```

**Step 4: View Organization Members**
```bash
# Super Admin views members of a specific organization
curl -X GET https://api.clinident.com/api/accounts/organizations/members/?organization_uuid=org-uuid-specific-123 \
  -H "Authorization: Bearer <superadmin_token>"
```

---

## 🔐 Security Best Practices

### 1. Token Management
- Store access tokens securely (not in localStorage)
- Always use HTTPS in production
- Implement token refresh logic
- Handle token expiration gracefully

### 2. Rate Limiting
- Implement exponential backoff for failed requests
- Respect rate limiting responses
- Monitor API usage patterns

### 3. Error Handling
- Never expose sensitive information in error messages
- Implement proper logging for debugging
- Use consistent error response formats

### 4. Authentication Flow
- Always verify email addresses
- Implement strong password policies
- Use OTP for sensitive operations
- Monitor login attempts and suspicious activity

---

This comprehensive API reference provides all the information needed to integrate with the CliniDent Core Services API. For additional questions or support, please contact our developer support team. 