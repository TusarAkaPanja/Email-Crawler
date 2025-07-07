# Developer Guide

This guide provides comprehensive information for developers working on or contributing to the CliniDent Core Services API project.

## 🛠️ Development Environment Setup

### Prerequisites
- **Python**: 3.9 or higher
- **PostgreSQL**: 12 or higher
- **Redis**: 6.0 or higher (optional)
- **Git**: Latest version
- **Code Editor**: VS Code, PyCharm, or similar

### Local Development Setup

#### 1. Clone and Setup Repository
```bash
# Clone the repository
git clone https://github.com/your-org/clinident-core-services.git
cd clinident-core-services

# Create and activate virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Install development dependencies
pip install -r requirements-dev.txt
```

#### 2. Environment Configuration
```bash
# Copy environment template
cp .env.example .env

# Edit environment variables
nano .env
```

**Development Environment Variables:**
```env
# Django Settings
DEBUG=True
SECRET_KEY=your-development-secret-key
ALLOWED_HOSTS=localhost,127.0.0.1

# Database
DB_NAME=clinident_dev
DB_USER=your_db_user
DB_PASSWORD=your_db_password
DB_HOST=localhost
DB_PORT=5432

# JWT Settings
JWT_SECRET_KEY=your-jwt-development-key
AES_CRYPTO_KEY=your-aes-development-key

# Email (Development)
EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend
# For testing with real emails:
# EMAIL_HOST=smtp.gmail.com
# EMAIL_PORT=587
# EMAIL_HOST_USER=your-email@gmail.com
# EMAIL_HOST_PASSWORD=your-app-password

# Redis (optional)
REDIS_URL=redis://localhost:6379/0

# Logging
LOG_LEVEL=DEBUG
```

#### 3. Database Setup
```bash
# Create PostgreSQL database
createdb clinident_dev

# Run migrations
python manage.py migrate

# Create initial roles
python manage.py setup_initial_roles

# Create superadmin (optional)
python manage.py create_superadmin

# Load sample data (optional)
python manage.py loaddata fixtures/sample_data.json
```

#### 4. Start Development Server
```bash
# Run Django development server
python manage.py runserver

# In another terminal, start Redis (if using)
redis-server

# API will be available at http://localhost:8000/api/
```

## 🏗️ Project Structure

### Core Django Apps

#### 1. **accounts/** - User & Organization Management
```
accounts/
├── models.py           # User, Organization, Role models
├── views.py            # API endpoints for user management
├── serializers.py      # Data serialization/validation
├── urls.py             # URL routing
├── managers.py         # Custom model managers
├── admin.py            # Admin interface (disabled)
└── migrations/         # Database migrations
```

#### 2. **authentication/** - Security & Auth
```
authentication/
├── models.py           # Minimal auth models
├── views.py            # Auth endpoints (login, register, etc.)
├── serializers.py      # Auth data validation
├── permissions.py      # Custom permission classes
├── middleware.py       # Authentication middleware
├── utils.py            # Auth utilities (OTP, sessions, etc.)
└── urls.py             # Auth URL routing
```

#### 3. **utils/** - Shared Utilities
```
utils/
├── api_response.py     # Standardized API responses
├── crypto_utils.py     # Encryption/decryption utilities
├── email_utils.py      # Email sending functions
├── validators.py       # Custom validators
├── decorators.py       # Custom decorators
└── organization_utils.py # Organization helper functions
```

### Development Tools

#### 1. **Django Management Commands**
```bash
# Available custom commands
python manage.py setup_initial_roles    # Create default user roles
python manage.py create_superadmin      # Create superadmin user
python manage.py make_migrations        # Custom migration command
```

#### 2. **Database Migrations**
```bash
# Create new migration
python manage.py makemigrations app_name

# Apply migrations
python manage.py migrate

# Check migration status
python manage.py showmigrations

# Rollback migration
python manage.py migrate app_name 0001_initial
```

#### 3. **Testing**
```bash
# Run all tests
python manage.py test

# Run specific app tests
python manage.py test accounts
python manage.py test authentication

# Run with coverage
coverage run --source='.' manage.py test
coverage report
coverage html  # Generate HTML report
```

## 🧪 Testing Strategy

### Test Structure
```
tests/
├── __init__.py
├── test_authentication.py
├── test_users.py
├── test_organizations.py
├── test_permissions.py
├── test_security.py
└── fixtures/
    ├── users.json
    └── organizations.json
```

### Writing Tests

#### 1. **Unit Tests Example**
```python
# tests/test_authentication.py
from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework import status

User = get_user_model()

class AuthenticationTestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user_data = {
            'email': 'test@example.com',
            'password': 'testpass123',
            'first_name': 'Test',
            'last_name': 'User'
        }
    
    def test_user_registration(self):
        """Test user registration endpoint"""
        response = self.client.post('/api/auth/register/', self.user_data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(User.objects.filter(email=self.user_data['email']).exists())
    
    def test_user_login(self):
        """Test user login endpoint"""
        # Create user first
        user = User.objects.create_user(**self.user_data)
        user.is_email_verified = True
        user.save()
        
        login_data = {
            'email': self.user_data['email'],
            'password': self.user_data['password']
        }
        
        response = self.client.post('/api/auth/login/', login_data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access_token', response.json()['data'])
```

#### 2. **Integration Tests Example**
```python
# tests/test_permissions.py
from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken
from accounts.models import User, UserRoles

class PermissionTestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        
        # Create roles
        self.dentist_role = UserRoles.objects.create(
            name='dentist',
            display_name='Dentist'
        )
        self.manager_role = UserRoles.objects.create(
            name='practice_manager',
            display_name='Practice Manager'
        )
    
    def get_jwt_token(self, user):
        """Helper to get JWT token for user"""
        refresh = RefreshToken.for_user(user)
        return str(refresh.access_token)
    
    def test_dentist_cannot_create_users(self):
        """Test that dentists cannot create other users"""
        dentist = User.objects.create_user(
            email='dentist@example.com',
            password='pass123',
            role=self.dentist_role
        )
        
        token = self.get_jwt_token(dentist)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        
        response = self.client.post('/api/accounts/create-user/', {
            'email': 'newuser@example.com',
            'first_name': 'New',
            'last_name': 'User',
            'role': 'dentist'
        })
        
        self.assertEqual(response.status_code, 403)
```

### Test Coverage
```bash
# Install coverage
pip install coverage

# Run tests with coverage
coverage run --source='.' manage.py test

# Generate coverage report
coverage report

# Generate HTML coverage report
coverage html
open htmlcov/index.html  # View in browser
```

## 🔧 Code Quality & Standards

### Code Style
We follow PEP 8 with some modifications:

#### 1. **Formatting Rules**
```python
# Line length: 100 characters (not 79)
# Use double quotes for strings
# Use trailing commas in multi-line structures

# Good
user_data = {
    "email": "user@example.com",
    "first_name": "John",
    "last_name": "Doe",
}

# Bad
user_data = {'email': 'user@example.com', 'first_name': 'John', 'last_name': 'Doe'}
```

#### 2. **Import Organization**
```python
# Standard library imports
import uuid
from datetime import timedelta

# Django imports
from django.db import models
from django.contrib.auth.models import AbstractBaseUser

# Third-party imports
from rest_framework import serializers
from rest_framework.views import APIView

# Local imports
from accounts.models import User
from utils.api_response import APIResponseBuilder
```

#### 3. **Documentation Standards**
```python
class UserManager(BaseUserManager):
    """
    Custom user manager for handling user creation and management.
    
    This manager provides methods for creating regular users and superusers
    with proper validation and security measures.
    """
    
    def create_user(self, email, password=None, **extra_fields):
        """
        Create and save a regular user with the given email and password.
        
        Args:
            email (str): User's email address
            password (str): User's password
            **extra_fields: Additional user fields
            
        Returns:
            User: Created user instance
            
        Raises:
            ValueError: If email is not provided
        """
        if not email:
            raise ValueError("The Email field must be set")
        
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user
```

### Linting and Formatting Tools

#### 1. **Setup Development Tools**
```bash
# Install development dependencies
pip install black flake8 isort mypy

# Add to requirements-dev.txt
echo "black==23.0.0" >> requirements-dev.txt
echo "flake8==6.0.0" >> requirements-dev.txt
echo "isort==5.12.0" >> requirements-dev.txt
echo "mypy==1.5.0" >> requirements-dev.txt
```

#### 2. **Pre-commit Configuration**
```yaml
# .pre-commit-config.yaml
repos:
  - repo: https://github.com/psf/black
    rev: 23.0.0
    hooks:
      - id: black
        language_version: python3
        
  - repo: https://github.com/pycqa/flake8
    rev: 6.0.0
    hooks:
      - id: flake8
        
  - repo: https://github.com/pycqa/isort
    rev: 5.12.0
    hooks:
      - id: isort
```

#### 3. **VS Code Configuration**
```json
// .vscode/settings.json
{
    "python.formatting.provider": "black",
    "python.linting.flake8Enabled": true,
    "python.linting.enabled": true,
    "editor.formatOnSave": true,
    "python.defaultInterpreterPath": "./.venv/bin/python",
    "files.exclude": {
        "**/__pycache__": true,
        "**/*.pyc": true
    }
}
```

## 🚀 Deployment

### Development Deployment

#### 1. **Docker Setup** (Optional)
```dockerfile
# Dockerfile
FROM python:3.9-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]
```

```yaml
# docker-compose.yml
version: '3.8'

services:
  db:
    image: postgres:13
    environment:
      POSTGRES_DB: clinident_dev
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: password
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data

  redis:
    image: redis:6-alpine
    ports:
      - "6379:6379"

  web:
    build: .
    ports:
      - "8000:8000"
    depends_on:
      - db
      - redis
    environment:
      - DEBUG=True
      - DB_HOST=db
      - REDIS_URL=redis://redis:6379/0
    volumes:
      - .:/app

volumes:
  postgres_data:
```

#### 2. **Production Considerations**
```bash
# Production environment variables
DEBUG=False
ALLOWED_HOSTS=yourdomain.com,api.yourdomain.com
SECRET_KEY=your-production-secret-key

# Database (production)
DB_HOST=your-production-db-host
DB_NAME=clinident_prod
DB_USER=clinident_user
DB_PASSWORD=secure-production-password

# Security
SECURE_SSL_REDIRECT=True
SECURE_HSTS_SECONDS=31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS=True
SECURE_HSTS_PRELOAD=True
```

## 🐳 Docker Deployment

### Docker Setup

#### 1. **Build Docker Image**
```bash
# Build the Docker image
docker build -t clinident-core-services:latest .

# Verify the build
docker images | grep clinident-core-services
```

#### 2. **Run Development Container**
```bash
# Development with local PostgreSQL
docker run -p 8000:8000 \
  --name clinident-api \
  -e DEBUG=True \
  -e DB_HOST=host.docker.internal \
  -e DB_NAME=clinident \
  -e DB_USER=postgres \
  -e DB_PASSWORD=password \
  -e DB_PORT=5432 \
  -e SECRET_KEY=your-secret-key-here \
  clinident-core-services:latest
```

#### 3. **Run Production Container**
```bash
# Production deployment
docker run -p 8000:8000 \
  --name clinident-api-prod \
  -e DEBUG=False \
  -e DB_HOST=your-db-host \
  -e DB_NAME=clinident_prod \
  -e DB_USER=your-db-user \
  -e DB_PASSWORD=your-db-password \
  -e DB_PORT=5432 \
  -e SECRET_KEY=your-production-secret-key \
  -e ALLOWED_HOSTS=yourdomain.com,api.yourdomain.com \
  clinident-core-services:latest
```

#### 4. **Docker Commands**
```bash
# Check running containers
docker ps

# View container logs
docker logs clinident-api

# Stop container
docker stop clinident-api

# Remove container
docker rm clinident-api

# Remove image
docker rmi clinident-core-services:latest
```

### Default Superadmin Account

The Docker container automatically creates a superadmin account:
- **Email**: `superadmin@baseel.com`
- **Password**: `Password@123`
- **⚠️ Important**: Change the default password after first login!

### Docker Features

✅ **Non-root user**: Runs as `appuser` for security  
✅ **Health checks**: Database connection validation  
✅ **Auto-migration**: Runs migrations on startup  
✅ **Static files**: Automatic collection  
✅ **Graceful shutdown**: Proper signal handling  
✅ **Multi-stage build**: Optimized image size  

## 🔄 Contribution Workflow

### Git Workflow

#### 1. **Branch Naming Convention**
```bash
# Feature branches
feature/user-profile-api
feature/organization-management

# Bug fixes
bugfix/jwt-token-expiration
bugfix/email-verification-issue

# Hotfixes
hotfix/security-patch-auth
hotfix/critical-data-loss

# Documentation
docs/api-reference-update
docs/authentication-guide
```

#### 2. **Commit Message Format**
```bash
# Format: <type>(<scope>): <description>

# Examples
feat(auth): add two-factor authentication support
fix(users): resolve duplicate email validation bug
docs(api): update endpoint documentation
test(auth): add integration tests for login flow
refactor(models): optimize user query performance
```

#### 3. **Pull Request Process**
```bash
# 1. Create feature branch
git checkout -b feature/new-api-endpoint

# 2. Make changes and commit
git add .
git commit -m "feat(api): add new endpoint for user statistics"

# 3. Push branch
git push origin feature/new-api-endpoint

# 4. Create Pull Request with:
# - Clear description
# - Testing instructions
# - Screenshots/examples if applicable
# - Link to related issues
```

### Code Review Guidelines

#### 1. **Review Checklist**
- [ ] Code follows project style guidelines
- [ ] All tests pass
- [ ] New features have corresponding tests
- [ ] Documentation is updated
- [ ] No security vulnerabilities introduced
- [ ] Performance impact considered
- [ ] Error handling is appropriate

#### 2. **Review Process**
1. **Automated Checks**: CI/CD pipeline runs tests and linting
2. **Peer Review**: At least one team member reviews code
3. **Security Review**: Security-sensitive changes get additional review
4. **Documentation Review**: Ensure docs are updated
5. **Final Approval**: Lead developer approves before merge

## 📝 Documentation

### API Documentation
All API endpoints must be documented with:
- Clear descriptions
- Request/response examples
- Error codes and messages
- Authentication requirements
- Role-based access information

### Code Documentation
- All classes and functions need docstrings
- Complex logic should have inline comments
- Use type hints where possible
- Keep README files updated

## 🐛 Debugging

### Common Debug Commands
```bash
# Django shell for debugging
python manage.py shell

# Check database state
python manage.py dbshell

# Inspect migrations
python manage.py showmigrations

# Reset database (development only)
python manage.py flush

# Create sample data
python manage.py loaddata fixtures/sample_data.json
```

### Logging Configuration
```python
# Development logging
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
        },
    },
    'loggers': {
        'django': {
            'handlers': ['console'],
            'level': 'INFO',
        },
        'accounts': {
            'handlers': ['console'],
            'level': 'DEBUG',
        },
        'authentication': {
            'handlers': ['console'],
            'level': 'DEBUG',
        },
    },
}
```

## 🆘 Getting Help

### Resources
- **Documentation**: `/docs/` directory
- **Code Examples**: `examples/` directory
- **API Testing**: Use Postman collection in `api-tests/`
- **Issue Tracking**: GitHub Issues
- **Team Chat**: Slack/Discord channel

### Contact
- **Lead Developer**: lead@clinident.com
- **Security Issues**: security@clinident.com
- **General Questions**: developer@clinident.com

---

This developer guide provides everything needed to contribute effectively to the CliniDent Core Services API project. Keep this guide updated as the project evolves! 