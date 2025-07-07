# Code Architecture & Structure

This document provides a comprehensive overview of the CliniDent Core Services architecture, codebase organization, design patterns, and scalability considerations.

## 📋 Table of Contents

1. [System Architecture Overview](#system-architecture-overview)
2. [Folder Structure & Organization](#folder-structure--organization)
3. [Design Patterns & Best Practices](#design-patterns--best-practices)
4. [Database Architecture](#database-architecture)
5. [Security Architecture](#security-architecture)
6. [Scalability & Performance](#scalability--performance)
7. [Future Expansion Planning](#future-expansion-planning)

---

## 🏗️ System Architecture Overview

### High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    CliniDent Core Services                       │
├─────────────────────────────────────────────────────────────────┤
│  Frontend Applications (Web, Mobile, Desktop)                   │
├─────────────────────────────────────────────────────────────────┤
│  API Gateway & Load Balancer                                    │
├─────────────────────────────────────────────────────────────────┤
│  Django REST Framework Application                              │
│  ┌─────────────────┐ ┌─────────────────┐ ┌─────────────────┐   │
│  │   Authentication│ │   Accounts      │ │   Organizations │   │
│  │   Module        │ │   Management    │ │   Management    │   │
│  └─────────────────┘ └─────────────────┘ └─────────────────┘   │
├─────────────────────────────────────────────────────────────────┤
│  Middleware Layer                                               │
│  ┌─────────────────┐ ┌─────────────────┐ ┌─────────────────┐   │
│  │   JWT Auth      │ │   Rate Limiting │ │   CORS Headers  │   │
│  │   Middleware    │ │   Middleware    │ │   Middleware    │   │
│  └─────────────────┘ └─────────────────┘ └─────────────────┘   │
├─────────────────────────────────────────────────────────────────┤
│  Database Layer                                                 │
│  ┌─────────────────┐ ┌─────────────────┐ ┌─────────────────┐   │
│  │   PostgreSQL    │ │   Redis Cache   │ │   File Storage  │   │
│  │   Primary DB    │ │   Sessions      │ │   Media Files   │   │
│  └─────────────────┘ └─────────────────┘ └─────────────────┘   │
├─────────────────────────────────────────────────────────────────┤
│  External Services                                              │
│  ┌─────────────────┐ ┌─────────────────┐ ┌─────────────────┐   │
│  │   Email Service │ │   SMS Service   │ │   Geolocation   │   │
│  │   (SMTP/SES)    │ │   (Future)      │ │   API           │   │
│  └─────────────────┘ └─────────────────┘ └─────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
```

### Technology Stack

**Backend Framework:**
- **Django 5.0.1** - Web framework
- **Django REST Framework 3.14.0** - API framework
- **SimpleJWT 5.5.0** - JWT authentication

**Database:**
- **PostgreSQL** - Primary database
- **Redis** - Session storage and caching

**Security:**
- **JWT Authentication** with device tracking
- **Rate Limiting** with django-ratelimit
- **Cryptography** for password encryption
- **CORS** handling for cross-origin requests

**Utilities:**
- **Celery** (planned) - Asynchronous task processing
- **Docker** (planned) - Containerization
- **Nginx** (planned) - Reverse proxy and load balancing

---

## 📁 Folder Structure & Organization

### Current Project Structure

```
core-services/
├── 📁 accounts/                      # User & Organization Management
│   ├── 📄 __init__.py
│   ├── 📄 apps.py                   # App configuration
│   ├── 📄 models.py                 # User, Organization, Role models
│   ├── 📄 serializers.py            # API serializers
│   ├── 📄 views.py                  # API endpoints
│   ├── 📄 urls.py                   # URL routing
│   ├── 📄 managers.py               # Custom model managers
│   ├── 📁 migrations/               # Database migrations
│   └── 📁 management/               # Django management commands
│       └── 📁 commands/
│           ├── 📄 create_superadmin.py
│           ├── 📄 setup_initial_roles.py
│           └── 📄 make_migrations.py
├── 📁 authentication/               # Authentication & Security
│   ├── 📄 __init__.py
│   ├── 📄 apps.py
│   ├── 📄 models.py                 # Minimal auth models
│   ├── 📄 serializers.py            # Auth serializers
│   ├── 📄 views.py                  # Auth endpoints
│   ├── 📄 urls.py                   # Auth URL routing
│   ├── 📄 permissions.py            # Custom permissions
│   ├── 📄 middleware.py             # Auth middleware
│   ├── 📄 utils.py                  # Auth utilities
│   └── 📁 migrations/
├── 📁 core_services/                # Django Project Configuration
│   ├── 📄 __init__.py
│   ├── 📄 settings.py               # Django settings
│   ├── 📄 urls.py                   # Main URL configuration
│   ├── 📄 wsgi.py                   # WSGI application
│   └── 📄 asgi.py                   # ASGI application
├── 📁 utils/                        # Shared Utilities
│   ├── 📄 __init__.py
│   ├── 📄 api_response.py           # Standardized API responses
│   ├── 📄 crypto_utils.py           # Cryptographic utilities
│   ├── 📄 decorators.py             # Custom decorators
│   ├── 📄 email_utils.py            # Email functionality
│   ├── 📄 organization_utils.py     # Organization helpers
│   └── 📄 validators.py             # Data validators
├── 📁 templates/                    # HTML Templates
│   └── 📁 emails/                   # Email templates
│       ├── 📄 email_verification.html
│       ├── 📄 password_reset.html
│       ├── 📄 password_reset_success.html
│       ├── 📄 password_to_user.html
│       └── 📄 welcome_email.html
├── 📁 static/                       # Static files
├── 📁 docs/                         # Documentation
│   ├── 📄 README.md
│   ├── 📄 api-reference.md
│   ├── 📄 code-architecture.md
│   ├── 📄 code-flow.md
│   └── 📄 authentication-guide.md
├── 📄 manage.py                     # Django management script
├── 📄 requirements.txt              # Python dependencies
├── 📄 pyproject.toml               # Project configuration
├── 📄 README.md                    # Project overview
└── 📄 CHANGELOG.md                 # Version history
```

### Architectural Principles

#### 1. **Modular Design**
- **Separation of Concerns**: Each app handles specific business logic
- **Loose Coupling**: Apps interact through well-defined interfaces
- **High Cohesion**: Related functionality grouped together

#### 2. **Scalable Structure**
- **Horizontal Scaling**: Easy to add new apps/modules
- **Vertical Scaling**: Each module can be optimized independently
- **Microservices Ready**: Can be split into separate services

#### 3. **Maintainable Code**
- **Consistent Naming**: Clear, descriptive names throughout
- **Documentation**: Comprehensive docstrings and comments
- **Testing**: Structured for easy unit and integration testing

---

## 🎨 Design Patterns & Best Practices

### 1. **Model-View-Serializer (MVS) Pattern**

```python
# Model Layer - Data representation
class User(AbstractBaseUser, PermissionsMixin):
    """
    Custom User model with role-based permissions
    """
    email = models.EmailField(unique=True)
    role = models.ForeignKey(UserRoles, on_delete=models.PROTECT)
    # ... other fields

# Serializer Layer - Data transformation
class UserSerializer(serializers.ModelSerializer):
    """
    User serializer with role-based field filtering
    """
    class Meta:
        model = User
        fields = ['uuid', 'email', 'full_name', 'role']

# View Layer - Business logic
class UserListView(APIView):
    """
    List users with role-based filtering
    """
    permission_classes = [HasRoles]
    required_roles = ['practice_manager', 'superadmin']
```

### 2. **Repository Pattern Implementation**

```python
# Custom Manager (Repository)
class UserManager(BaseUserManager):
    """
    Custom user manager with business logic
    """
    def create_user(self, email, password=None, **extra_fields):
        # Business logic for user creation
        pass
    
    def create_superuser(self, email, password=None, **extra_fields):
        # Business logic for superuser creation
        pass
```

### 3. **Service Layer Pattern**

```python
# Authentication Utils (Service Layer)
class AuthenticationTracker:
    """
    Service class for authentication tracking
    """
    @staticmethod
    def log_login_attempt(user, email, request, success, reason=None):
        # Login tracking logic
        pass
    
    @staticmethod
    def check_rate_limiting(email, ip_address):
        # Rate limiting logic
        pass
```

### 4. **Factory Pattern for Object Creation**

```python
# OTP Factory
class OTPManager:
    """
    Factory for creating different types of OTPs
    """
    @staticmethod
    def create_otp(user, otp_type, sent_to, **kwargs):
        # OTP creation logic
        pass
```

### 5. **Decorator Pattern for Permissions**

```python
# Permission Decorators
class HasRoles:
    """
    Permission class for role-based access control
    """
    def has_permission(self, request, view):
        # Permission checking logic
        pass
```

---

## 🗄️ Database Architecture

### Entity Relationship Diagram

```
┌─────────────────┐       ┌─────────────────┐       ┌─────────────────┐
│   UserRoles     │       │      User       │       │  Organization   │
├─────────────────┤       ├─────────────────┤       ├─────────────────┤
│ + id            │◄──────┤ + role_id       │       │ + id            │
│ + name          │       │ + email         │       │ + name          │
│ + display_name  │       │ + password      │       │ + type          │
│ + description   │       │ + first_name    │       │ + address       │
└─────────────────┘       │ + last_name     │       │ + contact_info  │
                          │ + is_active     │       └─────────────────┘
                          │ + created_at    │              │
                          └─────────────────┘              │
                                   │                       │
                                   │                       │
                          ┌─────────────────┐              │
                          │ OrganizationMember              │
                          ├─────────────────┤              │
                          │ + user_id       │◄─────────────┘
                          │ + org_id        │
                          │ + status        │
                          │ + is_primary    │
                          │ + joined_at     │
                          └─────────────────┘
                                   │
                                   │
                          ┌─────────────────┐
                          │   UserDetails   │
                          ├─────────────────┤
                          │ + user_id       │
                          │ + phone         │
                          │ + license_num   │
                          │ + specialization│
                          │ + profile_pic   │
                          └─────────────────┘
```

### Database Design Principles

#### 1. **Normalization**
- **3NF Compliance**: Eliminates data redundancy
- **Referential Integrity**: Foreign key constraints
- **Data Consistency**: Proper constraints and validations

#### 2. **Indexing Strategy**
```sql
-- Performance-critical indexes
CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_role ON users(role_id);
CREATE INDEX idx_org_members_user ON organization_members(user_id);
CREATE INDEX idx_org_members_org ON organization_members(organization_id);
CREATE INDEX idx_login_attempts_email ON login_attempts(email_attempted);
CREATE INDEX idx_user_sessions_user ON user_sessions(user_id);
```

#### 3. **Data Types & Constraints**
- **UUID Fields**: For external references and security
- **Timestamps**: Comprehensive audit trail
- **Validation**: Database-level constraints
- **Encryption**: Sensitive data protection

---

## 🔒 Security Architecture

### 1. **Authentication Flow**

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   User Login    │ -> │  Device Track   │ -> │  JWT Generate   │
│   Validation    │    │  & Location     │    │  & Session      │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         v                       v                       v
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│  Rate Limiting  │    │  Security Check │    │  Token Response │
│  & Brute Force  │    │  & Audit Log    │    │  & User Info    │
│  Protection     │    │                 │    │                 │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

### 2. **Security Layers**

#### **Application Layer Security**
- **JWT Authentication**: Stateless token-based auth
- **Role-Based Access Control**: Fine-grained permissions
- **Input Validation**: SQL injection prevention
- **CSRF Protection**: Cross-site request forgery prevention

#### **Database Layer Security**
- **Encrypted Passwords**: Bcrypt hashing with salt
- **Sensitive Data Encryption**: AES encryption for PII
- **Database Constraints**: Data integrity enforcement
- **Connection Security**: SSL/TLS encryption

#### **Network Layer Security**
- **HTTPS Only**: TLS 1.3 encryption
- **CORS Configuration**: Controlled cross-origin access
- **Rate Limiting**: DDoS protection
- **IP Whitelisting**: Trusted source verification

### 3. **Security Monitoring**

```python
# Security Event Tracking
class SecurityTracker:
    """
    Comprehensive security monitoring system
    """
    @staticmethod
    def log_security_event(event_type, user, details, severity='info'):
        # Security event logging
        pass
    
    @staticmethod
    def detect_anomalies(user_id, action, context):
        # Anomaly detection logic
        pass
```

---

## 📈 Scalability & Performance

### 1. **Current Performance Optimizations**

#### **Database Optimizations**
- **Optimized Queries**: select_related() and prefetch_related()
- **Database Indexes**: Strategic indexing for common queries
- **Connection Pooling**: Efficient database connections
- **Query Caching**: Redis-based query result caching

#### **Application Optimizations**
- **Pagination**: Efficient data loading
- **Lazy Loading**: On-demand data fetching
- **Bulk Operations**: Batch processing for large datasets
- **Caching Strategy**: Multiple cache layers

### 2. **Scaling Strategies**

#### **Horizontal Scaling**
```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Load Balancer │ -> │  API Server 1   │    │  API Server 2   │
│   (Nginx)       │    │  (Django App)   │    │  (Django App)   │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         v                       v                       v
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│  Redis Cluster  │    │  PostgreSQL     │    │  File Storage   │
│  (Sessions)     │    │  (Primary DB)   │    │  (Media Files)  │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

#### **Vertical Scaling**
- **CPU Optimization**: Efficient algorithm implementation
- **Memory Management**: Proper object lifecycle management
- **Database Tuning**: Query optimization and indexing
- **Caching**: Multi-level caching strategy

### 3. **Performance Monitoring**

```python
# Performance Metrics
class PerformanceMonitor:
    """
    Application performance monitoring
    """
    @staticmethod
    def track_api_performance(endpoint, response_time, status_code):
        # API performance tracking
        pass
    
    @staticmethod
    def monitor_database_performance(query, execution_time):
        # Database performance monitoring
        pass
```

---

## 🚀 Future Expansion Planning

### 1. **Microservices Architecture**

```
┌─────────────────────────────────────────────────────────────────┐
│                      API Gateway                                 │
├─────────────────────────────────────────────────────────────────┤
│ ┌─────────────────┐ ┌─────────────────┐ ┌─────────────────┐     │
│ │   Auth Service  │ │  User Service   │ │  Org Service    │     │
│ │   (Current)     │ │   (Current)     │ │   (Current)     │     │
│ └─────────────────┘ └─────────────────┘ └─────────────────┘     │
│ ┌─────────────────┐ ┌─────────────────┐ ┌─────────────────┐     │
│ │ Patient Service │ │ Appointment     │ │ Billing Service │     │
│ │    (Future)     │ │   Service       │ │    (Future)     │     │
│ │                 │ │   (Future)      │ │                 │     │
│ └─────────────────┘ └─────────────────┘ └─────────────────┘     │
├─────────────────────────────────────────────────────────────────┤
│                    Message Queue (RabbitMQ)                     │
├─────────────────────────────────────────────────────────────────┤
│ ┌─────────────────┐ ┌─────────────────┐ ┌─────────────────┐     │
│ │  Database 1     │ │  Database 2     │ │  Database 3     │     │
│ │  (Auth & Users) │ │  (Patients)     │ │  (Billing)      │     │
│ └─────────────────┘ └─────────────────┘ └─────────────────┘     │
└─────────────────────────────────────────────────────────────────┘
```

### 2. **Module Expansion Plan**

#### **Phase 1: Core Foundation (Current)**
- ✅ User Management
- ✅ Organization Management
- ✅ Authentication & Security
- ✅ Role-Based Access Control

#### **Phase 2: Patient Management (Q2 2025)**
```
📁 patients/
├── 📄 models.py                 # Patient, MedicalHistory
├── 📄 views.py                  # Patient CRUD APIs
├── 📄 serializers.py            # Patient serializers
└── 📄 urls.py                   # Patient endpoints
```

#### **Phase 3: Appointment System (Q3 2025)**
```
📁 appointments/
├── 📄 models.py                 # Appointment, Schedule
├── 📄 views.py                  # Appointment APIs
├── 📄 serializers.py            # Appointment serializers
└── 📄 scheduling_utils.py       # Scheduling logic
```

#### **Phase 4: Treatment & Billing (Q4 2025)**
```
📁 treatments/
├── 📄 models.py                 # Treatment, Procedure
├── 📄 views.py                  # Treatment APIs
└── 📄 serializers.py            # Treatment serializers

📁 billing/
├── 📄 models.py                 # Invoice, Payment
├── 📄 views.py                  # Billing APIs
└── 📄 payment_utils.py          # Payment processing
```

### 3. **Technology Evolution**

#### **Current Technology Stack**
- Django 5.0.1
- PostgreSQL 15
- Redis 7.0
- Python 3.9+

#### **Future Technology Additions**
- **GraphQL**: Alternative API interface
- **WebSocket**: Real-time notifications
- **Elasticsearch**: Advanced search capabilities
- **Docker**: Containerization
- **Kubernetes**: Orchestration
- **Monitoring**: Prometheus + Grafana

### 4. **Integration Points**

#### **External Systems Integration**
```python
# Future Integration Architecture
class IntegrationManager:
    """
    Manages external system integrations
    """
    @staticmethod
    def integrate_ehr_system(ehr_provider, credentials):
        # EHR system integration
        pass
    
    @staticmethod
    def integrate_payment_gateway(gateway_provider, config):
        # Payment gateway integration
        pass
    
    @staticmethod
    def integrate_insurance_system(insurance_provider, api_key):
        # Insurance verification integration
        pass
```

#### **API Evolution Strategy**
- **Versioning**: Semantic versioning for breaking changes
- **Backward Compatibility**: Maintain older API versions
- **Deprecation Policy**: Gradual phase-out of old features
- **Documentation**: Automatic API documentation generation

---

## 📊 Best Practices Summary

### 1. **Code Organization**
- **Modular Architecture**: Each app serves a specific purpose
- **Consistent Structure**: Follow Django conventions
- **Clear Naming**: Descriptive names for all components
- **Documentation**: Comprehensive docstrings and comments

### 2. **Performance**
- **Database Optimization**: Proper indexing and query optimization
- **Caching Strategy**: Multi-level caching implementation
- **Efficient Algorithms**: Optimize for time and space complexity
- **Resource Management**: Proper cleanup and resource handling

### 3. **Security**
- **Defense in Depth**: Multiple security layers
- **Least Privilege**: Minimum required permissions
- **Regular Updates**: Keep dependencies updated
- **Security Audits**: Regular vulnerability assessments

### 4. **Maintainability**
- **Clean Code**: Follow PEP 8 and Django best practices
- **Testing**: Comprehensive test coverage
- **Version Control**: Proper Git workflow
- **Documentation**: Keep documentation updated

This architecture provides a solid foundation for the current requirements while being flexible enough to accommodate future growth and changing needs. The modular design allows for easy expansion and maintenance, while the security-first approach ensures robust protection of sensitive healthcare data. 