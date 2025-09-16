# CliniDent Role-Based Guide

## 🎯 Overview

CliniDent is a comprehensive dental practice management system that serves different types of users with specific roles and responsibilities. Think of it like a digital ecosystem for dental practices where everyone has their own access level and capabilities.

---

## 📚 Table of Contents

- [System Roles Explained](#-system-roles-explained)
- [Role-Based Stories & Scenarios](#-role-based-stories--scenarios)
- [When to Use `organization_uuid` and When Not](#-when-to-use-organization_uuid-and-when-not)
- [API Usage Patterns by Role](#-api-usage-patterns-by-role)
- [Real-World Scenarios](#-real-world-scenarios)
- [Quick Reference Summary](#-quick-reference-summary)
- [Best Practices](#-best-practices)

---

## Abbreviations

- **Dentist**: A licensed dental professional who provides clinical care to patients.
- **Practice Manager**: The person responsible for running the business operations of a dental practice.
- **Super Admin**: The highest level of access in the CliniDent system. They can see and manage everything across all dental practices using the platform.
- **User**: A person who has an account in the CliniDent system.
- **Token**: A string of characters that is used to authenticate a user.
- **Organization**: A dental practice or clinic that is part of the CliniDent system. From now on, we will refer "practice" as an organization.
- **Organization UUID**: A unique identifier for an organization. It is a string of characters that is used to identify an organization.

## 👥 System Roles Explained

### 🦷 **Dentist**
**In Simple Terms:** The healthcare professional who treats patients

**What they are:** Licensed dental professionals who provide clinical care to patients. They are the end-users who focus on patient treatment and clinical work. Creating Dental Notes, and using the template engine to create and use templates and share them with other dentists.

**Real-world analogy:** Like a doctor in a hospital - they focus on treating patients and need access to patient records and clinical tools, but don't manage the business side.

**Key Characteristics:**
- Licensed healthcare professional
- Focuses on patient care and treatment
- Limited administrative responsibilities
- Works within one or more dental practices
- Needs access to clinical tools and patient data
- Can create/share/access templates and use them to create dental notes

### 🏢 **Practice Manager**
**In Simple Terms:** The business administrator of a dental practice

**What they are:** The person responsible for running the business operations of a dental practice. They manage staff, handle administrative tasks, and ensure the practice runs smoothly. They can create/share/access templates and use them to create dental notes.

**Real-world analogy:** Like a store manager - they hire staff, manage the team, handle business operations, but they operate within a specific location (dental practice).

**Key Characteristics:**
- Business administrator and operations manager
- Manages staff and practice operations
- Every users in clinident at the time of registering will be a practice manager.
- Has hiring and firing authority within their practice
- Handles financial and administrative tasks, and can create/share/access templates and use them to create dental notes.
- Can manage multiple practices but typically focuses on one primary practice.
- All the practice of dentists can also be managed by the practice manager.

### 🌐 **Super Admin**
**In Simple Terms:** The system-wide administrator across all dental practices

**What they are:** The highest level of access in the CliniDent system. They can see and manage everything across all dental practices using the platform.

**Real-world analogy:** Like a regional manager of a chain of stores - they can access and manage all locations, create new stores, and oversee the entire network.

**Key Characteristics:**
- System-wide administrative access
- Can view and manage all dental practices
- Can create new practices and practice managers
- Has access to system-wide analytics and reports
- Typically CliniDent company employees or enterprise customers
- Can create/share/access templates and use them to create dental notes.

---

## 📖 Role-Based Stories & Scenarios

### 🦷 **Dentist Story: Dr. Sarah's Daily Workflow**

**Background:** Dr. Sarah Thompson is a general dentist who works at "Bright Smiles Dental Clinic" in Boston.

**Morning Routine:**
1. **Arrives at office** → Logs into CliniDent system
2. **Reviews patient records** → Accesses treatment histories
3. **Updates treatment notes** → Records procedures performed
4. **Checks messages** → Communicates with practice team
5. **Creates/uses templates** → Creates and uses templates to create dental notes
6. **Shares templates** → Shares templates with other dentists
7. **Accesses templates** → Accesses templates created by other dentists, or rate them.

**API Usage Example:**
```bash
# Dr. Sarah logs in from her office computer
curl -X POST https://api.clinident.com/api/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{
    "email": "dr.sarah@brightsmiles.com",
    "password": "DentistSecure123!"
  }'

# She checks her profile to verify her credentials
curl -X GET https://api.clinident.com/api/accounts/profile \
  -H "Authorization: Bearer <dentist_token>"

# She gets her user information including organization details
curl -X GET https://api.clinident.com/api/auth/user-info/ \
  -H "Authorization: Bearer <dentist_token>"
```

**Responsibilities:**
- ✅ Access own profile and update personal information
- ✅ View patient records and treatment plans (if the dentist has access to the patient record) and notes.
- ✅ Update treatment notes and procedures
- ✅ Communicate with practice team
- ✅ Create/use/share/access templates and use them to create dental notes
- ✅ View sessions of other dentists/practice managers in the practice.
- ✅ End sessions of other dentists/practice managers in the practice.
- ✅ Force logout from all devices of other dentists/practice managers in the practice.
- ✅ View all templates in the system.
- ✅ Create/update/delete a template.
- ❌ Cannot create/share/access templates for other dentists.
- ❌ Cannot access practice financial data
- ❌ Cannot manage other users' accounts
- ❌ Cannot access system-wide analytics

---

### 🏢 **Practice Manager Story: Michael's Practice Management**

**Background:** Michael Rodriguez is the Practice Manager at "Bright Smiles Dental Clinic" and recently opened a second location.

**Weekly Responsibilities:**
1. **Team Management** → Hiring new dentists and staff
2. **Operations Oversight** → Managing both clinic locations
3. **Financial Management** → Reviewing practice performance
4. **Staff Coordination** → Ensuring smooth operations
5. **Patient Experience** → Overseeing patient satisfaction

**API Usage Example:**
```bash
# Michael logs in to manage his practice
curl -X POST https://api.clinident.com/api/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{
    "email": "michael@brightsmiles.com",
    "password": "ManagerSecure123!"
  }'

# He adds a new dentist to his practice team
curl -X POST https://api.clinident.com/api/accounts/create-user/ \
  -H "Authorization: Bearer <practice_manager_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "dr.new@brightsmiles.com",
    "first_name": "Jennifer",
    "last_name": "Kim",
    "role": "dentist"
  }'

# Note that the practice manager can only create dentists for his practice (organization), and cannot create practice managers for other practices (organizations).

# He reviews his team members
curl -X GET https://api.clinident.com/api/accounts/users \
  -H "Authorization: Bearer <practice_manager_token>"

# He views his organization's members
curl -X GET https://api.clinident.com/api/accounts/organizations/members/ \
  -H "Authorization: Bearer <practice_manager_token>"
```

**Responsibilities:**
- ✅ Hire and manage dentists and staff
- ✅ Create and manage practice accounts
- ✅ View practice analytics and reports
- ✅ Manage practice settings and configurations
- ✅ Access financial and operational data
- ✅ Remove members from organization
- ❌ Cannot access other practices' data
- ❌ Cannot create other practice managers
- ❌ Cannot access system-wide analytics

---

### 🌐 **Super Admin Story: Lisa's System Administration**

**Background:** Lisa Chen is a CliniDent Super Admin who oversees the entire platform, managing hundreds of dental practices across the country.

**Daily Operations:**
1. **System Monitoring** → Checking overall platform health
2. **Practice Support** → Helping practices with setup and issues
3. **User Management** → Creating practice managers for new customers
4. **Analytics Review** → Analyzing system-wide usage patterns
5. **Feature Deployment** → Rolling out new features to practices
6. **Session Management** → Managing sessions for dentists and practice managers. Can enable/disable sessions for dentists and practice managers.

**API Usage Example:**
```bash
# Lisa logs in with super admin credentials
curl -X POST https://api.clinident.com/api/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{
    "email": "lisa@clinident.com",
    "password": "SuperAdminSecure123!"
  }'

# She views all practices in the system
curl -X GET https://api.clinident.com/api/accounts/organizations/ \
  -H "Authorization: Bearer <superadmin_token>"

# She creates a practice manager for a new dental practice
curl -X POST https://api.clinident.com/api/accounts/create-user/ \
  -H "Authorization: Bearer <superadmin_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "manager@newdental.com",
    "first_name": "Robert",
    "last_name": "Johnson",
    "role": "practice_manager",
    "organization_uuid": "org-uuid-newdental-123"
  }'

# She can view members of any organization by specifying organization_uuid
curl -X GET https://api.clinident.com/api/accounts/organizations/members/?organization_uuid=org-uuid-123 \
  -H "Authorization: Bearer <superadmin_token>"

# She can manage user sessions across the platform
curl -X GET https://api.clinident.com/api/auth/sessions/ \
  -H "Authorization: Bearer <superadmin_token>"

# She can end specific sessions
curl -X POST https://api.clinident.com/api/auth/end-session/<session_uuid>/ \
  -H "Authorization: Bearer <superadmin_token>"
```

**Responsibilities:**
- ✅ View and manage all dental practices
- ✅ Create practice managers for new customers
- ✅ Access system-wide analytics and reports
- ✅ Manage system configurations and settings
- ✅ Provide technical support to practices
- ✅ Deploy new features and updates
- ✅ Monitor system performance and security
- ✅ Enable/disable sessions for dentists and practice managers.
- ✅ Create, update, and delete any organization
- ✅ Remove members from any organization
- ❌ Donot have access to the templates created by other dentists. 

---

## 🔑 When to Use `organization_uuid` and When Not

### 🎯 **Use `organization_uuid` When:**

#### **1. Super Admin Operations**
**Why:** Super admins work across multiple organizations and need to specify which one they're working with.

**Examples:**
```bash
# Super Admin creating a user for a specific practice
curl -X POST https://api.clinident.com/api/accounts/create-user/ \
  -H "Authorization: Bearer <superadmin_token>" \
  -d '{
    "email": "new.user@practice.com",
    "first_name": "John",
    "last_name": "Doe",
    "role": "dentist",
    "organization_uuid": "org-uuid-specific-practice"
  }'

# Super Admin viewing members of a specific organization
curl -X GET https://api.clinident.com/api/accounts/organizations/members/?organization_uuid=org-uuid-123 \
  -H "Authorization: Bearer <superadmin_token>"

# Super Admin removing a member from a specific organization
curl -X DELETE https://api.clinident.com/api/accounts/organizations/members/<member_uuid>/remove/?organization_uuid=org-uuid-123 \
  -H "Authorization: Bearer <superadmin_token>"
```

#### **2. Multi-Practice Management**
**Why:** When a practice manager manages multiple practices, they need to specify which practice they're working with.

### 🚫 **Don't Use `organization_uuid` When:**

#### **1. Practice Manager Operations Within Their Primary Practice**
**Why:** Practice managers have a primary organization context, so the system automatically uses their organization.

**Examples:**
```bash
# Practice Manager creating a user (automatically uses their organization)
curl -X POST https://api.clinident.com/api/accounts/create-user/ \
  -H "Authorization: Bearer <practice_manager_token>" \
  -d '{
    "email": "new.dentist@practice.com",
    "first_name": "Jane",
    "last_name": "Smith",
    "role": "dentist"
  }'

# Practice Manager viewing their team (automatically scoped to their organization)
curl -X GET https://api.clinident.com/api/accounts/users \
  -H "Authorization: Bearer <practice_manager_token>"

# Practice Manager viewing their organization members (automatically scoped)
curl -X GET https://api.clinident.com/api/accounts/organizations/members/ \
  -H "Authorization: Bearer <practice_manager_token>"
```

#### **2. Dentist Operations**
**Why:** Dentists work within their assigned organizations, so the system automatically knows their context.

**Examples:**
```bash
# Dentist viewing their profile (automatically scoped to their organization context)
curl -X GET https://api.clinident.com/api/accounts/profile \
  -H "Authorization: Bearer <dentist_token>"

# Dentist getting their user info (automatically includes their organization context)
curl -X GET https://api.clinident.com/api/auth/user-info/ \
  -H "Authorization: Bearer <dentist_token>"
```

#### **3. Authentication Operations**
**Why:** Authentication is user-specific, not organization-specific.

---

## 🗺️ API Usage Patterns by Role

### 🦷 **Dentist API Patterns**

**Primary APIs:**
- `GET /api/accounts/profile` - View own profile
- `POST /api/accounts/change-password/` - Change password
- `GET /api/auth/user-info/` - Get user information and organization details
- `POST /api/auth/logout/` - Logout
- `GET /api/auth/sessions/` - View own sessions
- `POST /api/auth/force-logout-all-devices/` - Force logout from all devices

**Characteristics:**
- ✅ Self-service operations only
- ✅ No organization management
- ✅ Focus on personal account management
- ✅ Session management for own account
- ❌ No user creation or management
- ❌ No organization-wide operations

### 🏢 **Practice Manager API Patterns**

**Primary APIs:**
- `GET /api/accounts/users` - View team members
- `POST /api/accounts/create-user/` - Add new team members
- `GET /api/accounts/organizations/` - View practice details
- `POST /api/accounts/organizations/create/` - Create new practice
- `GET /api/accounts/organizations/<uuid:uuid>/` - Get, update, or delete specific organization
- `GET /api/accounts/organizations/members/` - View practice members
- `DELETE /api/accounts/organizations/members/<uuid:member_uuid>/remove/` - Remove member from organization
- `GET /api/auth/sessions/` - View team sessions
- `POST /api/auth/end-session/<uuid:uuid>/` - End specific session

**Characteristics:**
- ✅ Team and practice management
- ✅ User creation within their practice
- ✅ Practice operations and analytics
- ✅ Session management for their team
- ✅ Organization member management
- ❌ No system-wide access
- ❌ Cannot manage other practices (unless specifically assigned)

### 🌐 **Super Admin API Patterns**

**Primary APIs:**
- All APIs available to dentists and practice managers
- `GET /api/accounts/organizations/` - View all practices
- `POST /api/accounts/create-user/` - Create users for any practice
- `GET /api/accounts/organizations/members/?organization_uuid=X` - View any practice's members
- `POST /api/accounts/organizations/create/` - Create new practice
- `GET /api/accounts/organizations/<uuid:uuid>/` - Get any practice by uuid
- `PUT /api/accounts/organizations/<uuid:uuid>/` - Update any practice by uuid
- `DELETE /api/accounts/organizations/<uuid:uuid>/` - Delete any practice by uuid
- `GET /api/auth/sessions/` - List all sessions system-wide
- `POST /api/auth/end-session/<uuid:uuid>/` - End any session by uuid
- `DELETE /api/accounts/organizations/members/<uuid:member_uuid>/remove/?organization_uuid=X` - Remove member from any organization

**Characteristics:**
- ✅ Full system access
- ✅ Cross-organization operations
- ✅ System-wide analytics and management
- ✅ User and organization creation anywhere
- ✅ System-wide session management
- ⚠️ Must specify organization_uuid for organization-specific operations

---

## 🎭 Real-World Scenarios

### **Scenario 1: New Dental Practice Setup**

**Characters:**
- **Lisa (Super Admin)** - CliniDent employee
- **Michael (Practice Manager)** - New customer
- **Dr. Sarah (Dentist)** - New team member

**The Story:**
1. **Lisa** receives a new customer request for "Downtown Dental Care"
2. **Lisa** creates a practice manager account for **Michael**
3. **Michael** logs in and sets up his practice details
4. **Michael** adds **Dr. Sarah** to his team
5. **Dr. Sarah** logs in and starts using the system

**API Flow:**
```bash
# Step 1: Lisa creates a new organization first
curl -X POST https://api.clinident.com/api/accounts/organizations/create/ \
  -H "Authorization: Bearer <superadmin_token>" \
  -d '{
    "name": "Downtown Dental Care",
    "organization_type": "dental_clinic",
    "email": "info@downtowndental.com"
  }'

# Step 2: Lisa creates Michael as practice manager for the new organization
curl -X POST https://api.clinident.com/api/accounts/create-user/ \
  -H "Authorization: Bearer <superadmin_token>" \
  -d '{
    "email": "michael@downtowndental.com",
    "first_name": "Michael",
    "last_name": "Rodriguez",
    "role": "practice_manager",
    "organization_uuid": "org-uuid-downtown-dental"
  }'

# Step 3: Michael updates his practice details
curl -X PUT https://api.clinident.com/api/accounts/organizations/<org-uuid>/ \
  -H "Authorization: Bearer <practice_manager_token>" \
  -d '{
    "name": "Downtown Dental Care - Updated",
    "organization_type": "dental_clinic",
    "email": "info@downtowndental.com"
  }'

# Step 4: Michael adds Dr. Sarah to his team
curl -X POST https://api.clinident.com/api/accounts/create-user/ \
  -H "Authorization: Bearer <practice_manager_token>" \
  -d '{
    "email": "dr.sarah@downtowndental.com",
    "first_name": "Sarah",
    "last_name": "Thompson",
    "role": "dentist"
  }'

# Step 5: Dr. Sarah logs in and gets her user info
curl -X POST https://api.clinident.com/api/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{
    "email": "dr.sarah@downtowndental.com",
    "password": "generated_password"
  }'

curl -X GET https://api.clinident.com/api/auth/user-info/ \
  -H "Authorization: Bearer <dentist_token>"
```

### **Scenario 2: Practice Manager Managing Team Sessions**

**Characters:**
- **Michael (Practice Manager)** - Manages team sessions
- **Dr. James (Dentist)** - Team member with multiple active sessions

**The Story:**
1. **Michael** notices unusual activity on **Dr. James**'s account
2. **Michael** reviews all active sessions for his team
3. **Michael** ends specific suspicious sessions
4. **Dr. James** is notified and can continue with secure sessions

**API Flow:**
```bash
# Step 1: Michael reviews all sessions for his team
curl -X GET https://api.clinident.com/api/auth/sessions/ \
  -H "Authorization: Bearer <practice_manager_token>"

# Step 2: Michael ends a specific suspicious session
curl -X POST https://api.clinident.com/api/auth/end-session/<suspicious_session_uuid>/ \
  -H "Authorization: Bearer <practice_manager_token>"

# Step 3: Dr. James can force logout from all devices if needed
curl -X POST https://api.clinident.com/api/auth/force-logout-all-devices/ \
  -H "Authorization: Bearer <dentist_token>"
```

---

## 📊 Quick Reference Summary

| Role | Can Create Users | Can View All Users | Can Manage Sessions | Needs organization_uuid | Primary Focus |
|------|------------------|-------------------|-------------------|------------------------|---------------|
| **Dentist** | ❌ No | ❌ No | ✅ Own sessions only | ✅ Yes | Patient care, personal profile |
| **Practice Manager** | ✅ Yes (within practice) | ✅ Yes (within practice) | ✅ Team sessions | ❌ Rarely | Team management, practice operations |
| **Super Admin** | ✅ Yes (any practice) | ✅ Yes (all practices) | ✅ All sessions | ✅ Often | System administration, cross-practice management |

---

## 🎯 Best Practices

### **For Dentists:**
- Focus on profile management and clinical workflows
- Use secure passwords and enable two-factor authentication
- Regularly update personal information and credentials
- Monitor your active sessions and logout when not needed
- Use OTP verification for enhanced security

### **For Practice Managers:**
- Regularly review team access and permissions
- Monitor practice analytics and user activity
- Maintain updated practice information and settings
- Monitor team sessions for security purposes
- Remove inactive team members promptly

### **For Super Admins:**
- Always specify organization_uuid when working with specific practices
- Monitor system-wide security and performance
- Provide support and training to practice managers
- Regular session audits across all organizations
- Implement proper access controls for organization management

---

## 🔒 Security Features

### **Authentication & Authorization:**
- JWT-based authentication with refresh tokens
- Role-based access control (RBAC)
- Email verification for new accounts
- Password reset functionality with OTP

### **Session Management:**
- Active session monitoring
- Force logout capabilities
- Session timeout policies
- Device-specific session tracking
- Suspicious activity detection

### **Organization Security:**
- Member removal capabilities
- Organization-scoped data access
- Audit trails for administrative actions
- Secure organization creation and management

---

This guide provides a comprehensive understanding of how roles work within the CliniDent system, when to use specific parameters, and real-world scenarios that demonstrate the practical application of these concepts with the actual API endpoints available in the system. 