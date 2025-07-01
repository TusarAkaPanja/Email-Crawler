# Core Services - Django JWT & Role-Based Authentication API

A Django REST API project with JWT authentication and role-based access control system.

## Features

- **JWT Authentication**: Secure token-based authentication using SimpleJWT
- **Role-Based Access Control**: Admin, Manager, Employee, and Client roles
- **Email Verification**: Account verification via email tokens
- **Password Reset**: Secure password reset functionality
- **Custom User Model**: Extended user model with roles and permissions
- **Middleware Authentication**: Automatic JWT validation for protected endpoints
- **API-Only Design**: Pure REST API without frontend templates or admin interface
- **Email Templates**: HTML email templates for notifications
- **Utility Functions**: Validators, decorators, and email utilities
- **No Admin Interface**: Django admin is completely disabled for security

## User Roles

1. **Admin**: Full system access
2. **Manager**: Can manage employees and clients
3. **Employee**: Standard user access
4. **Client**: Limited client access

## Project Structure

```
core-services/
├── apps/
│   ├── accounts/              # User management
│   │   ├── models.py         # Custom User model with roles
│   │   ├── serializers.py    # User serializers
│   │   ├── views.py          # User CRUD operations
│   │   ├── admin.py          # Admin interface
│   │   └── urls.py           # User endpoints
│   └── authentication/        # Auth system
│       ├── serializers.py    # Auth serializers
│       ├── views.py          # Login, register, etc.
│       ├── permissions.py    # Custom permissions
│       ├── middleware.py     # JWT & role middleware
│       └── urls.py           # Auth endpoints
├── core_services/            # Django project settings
│   ├── settings.py          # Main configuration
│   ├── urls.py              # URL routing
│   ├── wsgi.py              # WSGI config
│   └── asgi.py              # ASGI config
├── templates/emails/         # Email templates
│   ├── email_verification.html
│   └── password_reset.html
├── utils/                    # Utility functions
│   ├── email_utils.py       # Email functions (blank for implementation)
│   ├── validators.py        # Custom validators
│   └── decorators.py        # Role decorators
├── requirements.txt         # Python dependencies
├── manage.py               # Django management
└── .env.example           # Environment variables template
```

## Installation

1. **Clone and Setup Environment**
   ```bash
   git clone <repository-url>
   cd core-services
   python -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   ```

2. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Environment Configuration**
   ```bash
   cp .env.example .env
   # Edit .env with your configuration
   ```

4. **Database Setup**
   ```bash
   python manage.py makemigrations
   python manage.py migrate
   # Note: Django admin is disabled - manage users via API endpoints
   ```

5. **Run Development Server**
   ```bash
   python manage.py runserver
   ```

## API Endpoints

### Authentication Endpoints (No Auth Required)
- `POST /api/auth/register/` - User registration
- `POST /api/auth/login/` - User login
- `POST /api/auth/forgot-password/` - Request password reset
- `POST /api/auth/reset-password/` - Reset password with token
- `POST /api/auth/verify-email/` - Verify email with token
- `POST /api/auth/resend-verification/` - Resend verification email
- `POST /api/auth/refresh/` - Refresh JWT token

### Authenticated Endpoints (JWT Required)
- `POST /api/auth/logout/` - User logout
- `GET /api/auth/user-info/` - Current user information
- `GET /api/accounts/profile/` - Get/Update user profile
- `POST /api/accounts/change-password/` - Change password

### Admin/Manager Endpoints (Role-Based)
- `GET /api/accounts/users/` - List users
- `POST /api/accounts/users/create/` - Create new user
- `GET /api/accounts/users/{uid}/` - Get user details
- `PUT /api/accounts/users/{uid}/` - Update user
- `DELETE /api/accounts/users/{uid}/` - Delete user

## Authentication & Authorization

### JWT Token Usage
```javascript
// Include JWT token in headers
headers: {
  'Authorization': 'Bearer <access_token>'
}
```

### Role-Based Access Examples

**Middleware Protection**: All API endpoints (except auth) are automatically protected by JWT middleware.

**Permission Classes**:
```python
# View requires admin role
permission_classes = [IsAuthenticated, IsAdminUser]

# View requires admin or manager role
permission_classes = [IsAuthenticated, IsAdminOrManager]

# View requires user to be owner or admin
permission_classes = [IsAuthenticated, IsOwnerOrAdmin]
```

**Decorators**:
```python
@role_required(['admin', 'manager'])
def my_view(request):
    # Only admins and managers can access
    pass

@admin_required
def admin_only_view(request):
    # Only admins can access
    pass
```

## Email Configuration

Email functions are prepared but left blank for implementation:

1. **Email Verification**: `utils/email_utils.py` - `send_verification_email()`
2. **Password Reset**: `utils/email_utils.py` - `send_password_reset_email()`
3. **Email Templates**: Available in `templates/emails/`

To implement email sending, uncomment and configure the email functions in `utils/email_utils.py`.

## Environment Variables

Create `.env` file with:

```env
DEBUG=True
SECRET_KEY=your-secret-key
DB_NAME=core_services
DB_USER=postgres
DB_PASSWORD=password
DB_HOST=localhost
DB_PORT=5432

# Email Configuration
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=your-email@gmail.com
EMAIL_HOST_PASSWORD=your-app-password

# JWT Configuration
JWT_ACCESS_TOKEN_LIFETIME=15
JWT_REFRESH_TOKEN_LIFETIME=7

# Frontend URL
FRONTEND_URL=http://localhost:3000
```

## Role Permissions

| Role | Can Create Users | Can View All Users | Can Delete Users | Access Level |
|------|------------------|-------------------|------------------|--------------|
| Admin | ✅ All roles | ✅ All users | ✅ All users | Full system |
| Manager | ✅ Employee/Client only | ✅ Employee/Client only | ✅ Employee/Client only | Management |
| Employee | ❌ | ❌ Own profile only | ❌ | Standard |
| Client | ❌ | ❌ Own profile only | ❌ | Limited |

## Security Features

- **Django Admin Disabled**: No admin interface access for enhanced security
- JWT token blacklisting on logout
- Password strength validation
- Email verification requirement
- Token expiration (15min access, 7 days refresh)
- Role-based URL protection
- CORS configuration
- SQL injection protection (Django ORM)
- XSS protection (Django built-in)

## Development

### Adding New Protected Endpoints

1. Create your view/endpoint
2. JWT authentication is automatic via middleware
3. Add role-based permissions as needed:

```python
from apps.authentication.permissions import IsAdminOrManager

class MyProtectedView(APIView):
    permission_classes = [IsAuthenticated, IsAdminOrManager]
    
    def get(self, request):
        # Your logic here
        return Response(data)
```

### Background Tasks

Background tasks like email sending are handled synchronously. If you need asynchronous task processing in the future, you can integrate a task queue system as needed.

## Testing

```bash
# Run tests
python manage.py test

# Create admin user for API management (no admin interface access)
python manage.py shell
>>> from apps.accounts.models import User
>>> admin_user = User.objects.create_user(
...     email='admin@example.com', 
...     password='securepassword123',
...     first_name='Admin',
...     last_name='User',
...     role='admin'
... )
```

## Production Deployment

1. Set `DEBUG=False` in production
2. Configure proper database (PostgreSQL recommended)
3. Configure proper email backend
4. Set secure `SECRET_KEY`
5. Use environment variables for sensitive data
6. Configure HTTPS and secure headers

## License

This project is licensed under the MIT License.
