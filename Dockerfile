# Use Python 3.10 slim image for smaller size
FROM python:3.10-slim AS base

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONIOENCODING=utf-8 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    postgresql-client \
    netcat-openbsd \
    pkg-config \
    libxml2-dev \
    libxmlsec1-dev \
    libxmlsec1-openssl \
    supervisor \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Create app directory
WORKDIR /app

# Copy requirements first for better caching
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Install Daphne and uvicorn for ASGI support
RUN pip install daphne uvicorn[standard]

# Copy application code
COPY . .

# Create necessary directories
RUN mkdir -p /app/staticfiles /app/media /app/logs /app/data /app/temp/audio /var/log/supervisor

# Copy SSL certificates and configuration files
# Note: The data directory should contain your SSL certificates
COPY data/ /app/data/

# Set proper permissions for SSL certificates (security best practice)
RUN if [ -f /app/data/client-key.key ]; then chmod 600 /app/data/client-key.key; fi && \
    if [ -f /app/data/client-certificate.crt ]; then chmod 644 /app/data/client-certificate.crt; fi && \
    if [ -f /app/data/ca-certificate.crt ]; then chmod 644 /app/data/ca-certificate.crt; fi

# Copy supervisord configuration
COPY supervisord.conf /etc/supervisor/conf.d/supervisord.conf

# Copy and set permissions for entrypoint
COPY entrypoint.sh /app/entrypoint.sh
RUN chmod +x /app/entrypoint.sh
RUN chmod 600 /app/data/root.crt
RUN chmod 600 /app/data/clinident_admin.crt
RUN chmod 600 /app/data/clinident_admin.key


# Expose ports
EXPOSE 8000 4545

# Set entrypoint
ENTRYPOINT ["/app/entrypoint.sh"]

# Default command - use supervisord to manage all services
CMD ["/usr/bin/supervisord", "-c", "/etc/supervisor/conf.d/supervisord.conf"]