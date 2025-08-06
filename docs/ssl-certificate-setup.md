# PostgreSQL SSL Certificate Configuration Guide

## Overview

This guide explains how to configure SSL certificates for PostgreSQL database connections in the CliniDent Core Services API.

## SSL Certificate Files

The following SSL certificate files are required for secure database connections:

1. **CA Certificate** (`ca-certificate.crt`) - Certificate Authority root certificate
2. **Client Certificate** (`client-certificate.crt`) - Client authentication certificate
3. **Client Key** (`client-key.pem`) - Client private key

## Environment Variables

The application uses the following environment variables for SSL configuration:

| Variable | Description | Default Value |
|----------|-------------|---------------|
| `DB_SSL_MODE` | SSL connection mode | `prefer` |
| `DB_SSL_ROOT_CERT` | Path to CA certificate | `<PROJECT_ROOT>/data/ca-certificate.crt` |
| `DB_SSL_CLIENT_CERT` | Path to client certificate | `<PROJECT_ROOT>/data/client-certificate.crt` |
| `DB_SSL_CLIENT_KEY` | Path to client private key | `<PROJECT_ROOT>/data/client-key.pem` |

## SSL Modes

The `DB_SSL_MODE` can be set to one of the following values:

- **`disable`** - No SSL connection
- **`allow`** - First try non-SSL, then try SSL
- **`prefer`** - First try SSL, then try non-SSL (default)
- **`require`** - Only SSL connections, don't verify certificates
- **`verify-ca`** - Only SSL connections, verify CA certificate
- **`verify-full`** - Only SSL connections, verify CA and hostname

## Setup Instructions

### 1. Development Environment

For development, you can use the default `prefer` mode which will attempt SSL first but fall back to non-SSL if certificates are not available.

### 2. Production Environment

For production environments, follow these steps:

1. **Obtain SSL certificates** from your PostgreSQL provider:
   - AWS RDS: Download from RDS console
   - Azure Database: Download from Azure portal
   - Google Cloud SQL: Download from Cloud Console
   - Self-hosted: Generate or obtain from your CA

2. **Place certificates in the data directory**:
   ```
   data/
   ├── ca-certificate.crt
   ├── client-certificate.crt
   └── client-key.pem
   ```

3. **Set environment variables**:
   ```bash
   export DB_SSL_MODE=require
   export DB_SSL_ROOT_CERT=/app/data/ca-certificate.crt
   export DB_SSL_CLIENT_CERT=/app/data/client-certificate.crt
   export DB_SSL_CLIENT_KEY=/app/data/client-key.pem
   ```

4. **Secure the private key**:
   ```bash
   chmod 600 data/client-key.pem
   ```

### 3. Docker Environment

The Dockerfile automatically handles SSL certificates:

1. Copies the `data/` directory to `/app/data/` in the container
2. Sets proper permissions (600 for private key, 644 for certificates)
3. Uses environment variables for configuration

## Certificate Formats

All certificates should be in PEM format:

**CA Certificate Example:**
```
-----BEGIN CERTIFICATE-----
[Certificate content]
-----END CERTIFICATE-----
```

**Client Certificate Example:**
```
-----BEGIN CERTIFICATE-----
[Certificate content]
-----END CERTIFICATE-----
```

**Client Key Example:**
```
-----BEGIN PRIVATE KEY-----
[Key content]
-----END PRIVATE KEY-----
```

## Security Best Practices

1. **Never commit actual certificates to version control**
2. **Use secure secret management** for production certificates
3. **Set restrictive permissions** on private key files (600)
4. **Use environment variables** for sensitive configuration
5. **Regularly rotate certificates** before expiration
6. **Monitor certificate expiration dates**

## Troubleshooting

### Common Issues

1. **SSL connection failed**: Check certificate paths and permissions
2. **Certificate verification failed**: Ensure certificates are valid and not expired
3. **Private key permissions**: Ensure private key has 600 permissions
4. **CA certificate not found**: Verify CA certificate path and format

### Testing SSL Connection

You can test the SSL connection using psql:

```bash
psql "postgresql://username:password@host:port/database?sslmode=require&sslrootcert=ca-certificate.crt&sslcert=client-certificate.crt&sslkey=client-key.pem"
```

### Debug Mode

To debug SSL issues, you can temporarily set the SSL mode to `allow` or `disable`:

```bash
export DB_SSL_MODE=allow
```

## Provider-Specific Instructions

### AWS RDS

1. Download the RDS CA certificate from AWS
2. Use the downloaded certificate as your CA certificate
3. Set `DB_SSL_MODE=require` for production

### Azure Database for PostgreSQL

1. Download the BaltimoreCyberTrustRoot.crt.pem from Azure
2. Use as your CA certificate
3. Set `DB_SSL_MODE=require` for production

### Google Cloud SQL

1. Download the server-ca.pem from Google Cloud Console
2. Use as your CA certificate
3. Set `DB_SSL_MODE=require` for production

## Environment Configuration Examples

### Development (.env file)
```
DB_SSL_MODE=prefer
DB_SSL_ROOT_CERT=./data/ca-certificate.crt
DB_SSL_CLIENT_CERT=./data/client-certificate.crt
DB_SSL_CLIENT_KEY=./data/client-key.pem
```

### Production (.env file)
```
DB_SSL_MODE=require
DB_SSL_ROOT_CERT=/app/data/ca-certificate.crt
DB_SSL_CLIENT_CERT=/app/data/client-certificate.crt
DB_SSL_CLIENT_KEY=/app/data/client-key.pem
```

## Docker Compose Example

```yaml
version: '3.8'
services:
  api:
    build: .
    environment:
      - DB_SSL_MODE=require
      - DB_SSL_ROOT_CERT=/app/data/ca-certificate.crt
      - DB_SSL_CLIENT_CERT=/app/data/client-certificate.crt
      - DB_SSL_CLIENT_KEY=/app/data/client-key.pem
    volumes:
      - ./data:/app/data:ro  # Read-only mount for security
```

## Support

For additional support or questions about SSL certificate configuration, please refer to:
- PostgreSQL SSL documentation
- Your database provider's SSL configuration guide
- The project's issue tracker 