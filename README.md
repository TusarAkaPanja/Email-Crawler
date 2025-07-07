# CliniDent Core Services API Documentation

Welcome to the CliniDent Core Services API documentation. This comprehensive guide provides everything you need to understand, integrate, and work with our dental practice management API.

## 📚 Documentation Structure

### Core Documentation
- **[API Reference](./api-reference.md)** - Complete API endpoint documentation with examples
- **[Code Architecture](./code-architecture.md)** - System architecture and design patterns
- **[Code Flow](./code-flow.md)** - Detailed flow diagrams and process explanations
- **[Authentication Guide](./authentication-guide.md)** - Authentication and authorization details
- **[Developer Guide](./developer-guide.md)** - Setup, deployment, and development workflows

### Quick Start
- **[Getting Started](./getting-started.md)** - Quick setup and first API calls
- **[Integration Examples](./integration-examples.md)** - Real-world integration scenarios

## 🚀 What is CliniDent Core Services?

CliniDent Core Services is a robust Django REST API designed specifically for dental practice management. It provides a comprehensive backend solution for managing users, organizations, authentication, and security across multiple dental practices.

## ✨ Key Features

### 🔐 Advanced Authentication & Security
- **JWT-based Authentication** with token refresh and blacklisting
- **Role-Based Access Control** (Dentist, Practice Manager, Super Admin)
- **Multi-Device Management** with 2-device concurrent login limit
- **Device Tracking & Location Monitoring** for enhanced security
- **Rate Limiting & Brute Force Protection**
- **OTP System** for email verification and 2FA

### 🏥 Multi-Organization Support
- **Organization Management** for dental practices, clinics, and hospitals
- **Hierarchical Role Structure** with organization-specific permissions
- **Member Management** with invitation and role assignment
- **Cross-Organization Administration** for Super Admins

### 📊 User Management
- **Complete User Lifecycle** (creation, activation, deactivation)
- **Profile Management** with professional details
- **Password Management** with secure reset flows
- **Session Management** with detailed tracking

### 🛡️ Enterprise Security
- **Audit Trail** for all user activities
- **Login Attempt Monitoring** with detailed failure tracking
- **Session Tracking** with device and location information
- **Account Lockout** mechanisms for security

## 🎯 Target Audience

This API is designed for:
- **Frontend Developers** building dental practice management applications
- **Mobile App Developers** creating dental practice mobile solutions
- **System Integrators** connecting dental practices with other healthcare systems
- **DevOps Engineers** deploying and managing the API infrastructure

## 🌟 Why Choose CliniDent Core Services?

### Production-Ready Architecture
- **Scalable Design** with Django REST Framework
- **PostgreSQL Database** for robust data management
- **Redis Integration** for session management and caching
- **Docker Support** for containerized deployment

### Developer-Friendly
- **Comprehensive API Documentation** with real examples
- **Consistent Response Format** across all endpoints
- **Detailed Error Handling** with meaningful error messages
- **Extensive Testing** coverage for reliability

### Security-First Approach
- **OWASP Compliance** following security best practices
- **Data Encryption** for sensitive information
- **Regular Security Audits** and updates
- **GDPR Compliance** ready features

## 📋 API Overview

### Base URL
```
https://api.clinident.com/api/
```

### Authentication
All authenticated endpoints require a JWT Bearer token in the Authorization header:
```
Authorization: Bearer <your-jwt-token>
```

### Response Format
All API responses follow a consistent format:
```json
{
    "success": true,
    "message": "Operation completed successfully",
    "data": { /* Response data */ },
    "timestamp": "2025-07-07T10:30:00Z"
}
```

## 🚦 Quick Start Example

Here's a quick example to get you started:

```bash
# 1. Register a new user
curl -X POST https://api.clinident.com/api/auth/register/ \
  -H "Content-Type: application/json" \
  -d '{
    "email": "dentist@example.com",
    "password": "SecurePassword123!",
    "first_name": "John",
    "last_name": "Doe"
  }'

# 2. Login to get access token
curl -X POST https://api.clinident.com/api/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{
    "email": "dentist@example.com",
    "password": "SecurePassword123!"
  }'

# 3. Get user profile
curl -X GET https://api.clinident.com/api/accounts/profile \
  -H "Authorization: Bearer <your-access-token>"
```

## 🔄 Version Information

- **Current Version**: v0.1
- **API Version**: v1
- **Release Date**: July 2025
- **Django Version**: 5.0.1
- **Python Version**: 3.10+

## 📞 Support & Community

- **Documentation**: This comprehensive guide
- **Issue Tracking**: GitHub Issues
- **API Status**: [status.clinident.com](https://status.clinident.com)
- **Developer Support**: developer@clinident.com

## 🗺️ Roadmap

### Upcoming Features
- **SSO Integration** (Google, Microsoft, SAML)
- **Advanced Analytics** APIs
- **Mobile SDKs** for iOS and Android
- **Webhook Support** for real-time notifications
- **GraphQL API** alternative endpoint

### Version 0.2 (Q3 2025)
- Patient Management APIs
- Appointment Scheduling APIs
- Treatment Planning APIs
- Billing and Insurance APIs

## 📝 License & Terms

This API is provided under commercial license. Please refer to our Terms of Service and Privacy Policy for usage guidelines.

---

Ready to start building? Check out our [Getting Started Guide](./getting-started.md) or dive into the [API Reference](./api-reference.md) for detailed endpoint documentation. 