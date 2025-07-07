# Getting Started with CliniDent Core Services API

This guide will help you quickly set up and start using the CliniDent Core Services API for your dental practice management application.

## 🚀 Quick Start

### Prerequisites
- Python 3.9+
- PostgreSQL 12+
- Redis (optional, for session management)
- SMTP server (for email functionality)

### 1. Environment Setup

```bash
# Clone the repository
git clone https://github.com/your-org/clinident-core-services.git
cd clinident-core-services

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Database Configuration

```bash
# Create PostgreSQL database
createdb clinident_dev

# Copy environment file
cp .env.example .env

# Edit .env with your settings
nano .env
```

**Environment Variables:**
```env
# Database
DB_NAME=clinident_dev
DB_USER=your_db_user
DB_PASSWORD=your_db_password
DB_HOST=localhost
DB_PORT=5432

# Security
SECRET_KEY=your-secret-key-here
JWT_SECRET_KEY=your-jwt-secret-key
AES_CRYPTO_KEY=your-aes-encryption-key

# Email (optional)
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_HOST_USER=your-email@gmail.com
EMAIL_HOST_PASSWORD=your-app-password
```

### 3. Database Migration

```bash
# Run migrations
python manage.py migrate

# Create initial roles
python manage.py setup_initial_roles

# Create superadmin (optional)
python manage.py create_superadmin
```

### 4. Start Development Server

```bash
# Run the development server
python manage.py runserver

# API will be available at http://localhost:8000/api/
```

## 📝 First API Calls

### 1. Register a New User

```bash
curl -X POST http://localhost:8000/api/auth/register/ \
  -H "Content-Type: application/json" \
  -d '{
    "email": "manager@dentalpractice.com",
    "password": "SecurePassword123!",
    "first_name": "John",
    "last_name": "Doe"
  }'
```

**Response:**
```json
{
  "success": true,
  "message": "User registered successfully. Please verify your email.",
  "data": {
    "user": {
      "uuid": "f47ac10b-58cc-4372-a567-0e02b2c3d479",
      "email": "manager@dentalpractice.com",
      "full_name": "John Doe",
      "role": "practice_manager",
      "is_email_verified": false
    }
  }
}
```

### 2. Verify Email (Development Mode)

```bash
# Check your email for OTP or check Django logs
curl -X POST http://localhost:8000/api/auth/verify-email/ \
  -H "Content-Type: application/json" \
  -d '{
    "email": "manager@dentalpractice.com",
    "otp": "123456"
  }'
```

### 3. Login to Get Access Token

```bash
curl -X POST http://localhost:8000/api/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{
    "email": "manager@dentalpractice.com",
    "password": "SecurePassword123!"
  }'
```

**Response:**
```json
{
  "success": true,
  "message": "Login successful",
  "data": {
    "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "user": {
      "uuid": "f47ac10b-58cc-4372-a567-0e02b2c3d479",
      "email": "manager@dentalpractice.com",
      "full_name": "John Doe",
      "role": "practice_manager"
    }
  }
}
```

### 4. Create Your First Organization

```bash
curl -X POST http://localhost:8000/api/accounts/organizations/create/ \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Bright Smiles Dental",
    "organization_type": "dental_clinic",
    "email": "info@brightsmiles.com",
    "phone": "+1234567890",
    "address_line_1": "123 Dental Ave",
    "city": "Boston",
    "state": "MA",
    "postal_code": "02101",
    "country": "USA"
  }'
```

### 5. Add a Dentist to Your Practice

```bash
curl -X POST http://localhost:8000/api/accounts/create-user/ \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "dr.smith@brightsmiles.com",
    "first_name": "Jane",
    "last_name": "Smith",
    "role": "dentist"
  }'
```

## 🔧 Development Tools

### 1. Django Admin (Disabled by Default)

The Django admin interface is disabled for security. Use API endpoints for all operations.

### 2. Database Management

```bash
# Create custom migration
python manage.py makemigrations

# Apply migrations
python manage.py migrate

# Reset database (development only)
python manage.py flush
```

### 3. Testing

```bash
# Run all tests
python manage.py test

# Run specific app tests
python manage.py test accounts
python manage.py test authentication
```

## 🐛 Common Issues & Solutions

### 1. Database Connection Error

**Error:** `django.db.utils.OperationalError: could not connect to server`

**Solution:**
- Ensure PostgreSQL is running
- Check database credentials in `.env`
- Verify database exists: `createdb clinident_dev`

### 2. Email Not Sending

**Error:** OTP emails not being sent

**Solution:**
- Check SMTP settings in `.env`
- For Gmail, use App Password instead of regular password
- Check Django logs for email errors

### 3. JWT Token Issues

**Error:** `401 Unauthorized` with valid token

**Solution:**
- Ensure token is not expired (1 hour lifetime)
- Check Authorization header format: `Bearer <token>`
- Use refresh token to get new access token

### 4. Permission Denied

**Error:** `403 Forbidden` for API endpoints

**Solution:**
- Verify user role has required permissions
- Check if user email is verified
- Ensure proper role assignment during user creation

## 🔄 Token Management

### Refresh Token Flow

```bash
# When access token expires, use refresh token
curl -X POST http://localhost:8000/api/auth/refresh/ \
  -H "Content-Type: application/json" \
  -d '{
    "refresh": "YOUR_REFRESH_TOKEN"
  }'
```

### Token Expiry Times

- **Access Token**: 1 hour
- **Refresh Token**: 30 days
- **OTP**: 15 minutes

## 📊 Development Workflow

### 1. Feature Development

```bash
# Create feature branch
git checkout -b feature/new-feature

# Make changes
# Add tests
# Update documentation

# Commit changes
git add .
git commit -m "Add new feature"

# Push and create PR
git push origin feature/new-feature
```

### 2. Database Schema Changes

```bash
# After model changes
python manage.py makemigrations

# Review migration file
# Test migration
python manage.py migrate

# Commit migration files
git add */migrations/
git commit -m "Add migration for new feature"
```

### 3. Testing Strategy

```python
# Test file structure
tests/
├── test_authentication.py
├── test_users.py
├── test_organizations.py
└── test_permissions.py

# Run specific tests
python manage.py test authentication.tests.test_login
```

## 🌐 Production Deployment

### 1. Environment Setup

```bash
# Production environment variables
DEBUG=False
ALLOWED_HOSTS=yourdomain.com,api.yourdomain.com

# Database (production)
DB_HOST=your-production-db-host
DB_NAME=clinident_prod

# Security keys (generate new ones)
SECRET_KEY=your-production-secret-key
JWT_SECRET_KEY=your-production-jwt-key
```

### 2. Static Files

```bash
# Collect static files
python manage.py collectstatic

# Configure web server to serve static files
```

### 3. Security Checklist

- [ ] Set `DEBUG=False`
- [ ] Configure proper `ALLOWED_HOSTS`
- [ ] Use HTTPS in production
- [ ] Set secure database credentials
- [ ] Configure proper CORS settings
- [ ] Set up proper logging
- [ ] Configure backup strategy

## 📚 Next Steps

1. **Explore API Documentation**: Check out the [API Reference](./api-reference.md)
2. **Understand Architecture**: Read the [Code Architecture](./code-architecture.md)
3. **Learn Authentication**: Study the [Authentication Guide](./authentication-guide.md)
4. **See Examples**: Look at [Integration Examples](./integration-examples.md)

## 🆘 Getting Help

- **Documentation**: Comprehensive guides in `/docs/`
- **Issues**: Create GitHub issues for bugs
- **Discussions**: GitHub Discussions for questions
- **Email**: developer@clinident.com for support

---

You're now ready to start building with CliniDent Core Services API! 🚀 