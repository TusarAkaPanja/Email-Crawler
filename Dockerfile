FROM python:3.12-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy project files needed for installation
COPY pyproject.toml README.md ./
COPY emailcrawler/ ./emailcrawler/

# Install Python dependencies
RUN pip install -e .

# Copy remaining application code
COPY . .

# Expose port
EXPOSE 8035

# Default command
CMD ["uvicorn", "emailcrawler.api:app", "--host", "0.0.0.0", "--port", "8035"] 