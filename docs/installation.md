# Installation Guide 🚀

Complete installation guide for EmailCrawler with multiple setup options.

## System Requirements

### Minimum Requirements
- **Python**: 3.12 or higher
- **Memory**: 512MB RAM (1GB+ recommended)
- **Disk Space**: 100MB for installation + storage for results
- **Network**: Internet connection for crawling

### Recommended Requirements
- **Python**: 3.12+
- **Memory**: 2GB+ RAM for high-performance crawling
- **Disk Space**: 1GB+ for large result sets
- **CPU**: Multi-core for optimal concurrent processing

## Prerequisites

- **Python 3.12+** (recommended) or Python 3.8+
- **Git** for cloning the repository
- **PostgreSQL 12+** (optional, for production use)

## Installation Methods

### Method 1: Using uv (Recommended)

`uv` is the fastest Python package manager and provides the best development experience.

#### Install uv
```bash
# On macOS and Linux
curl -LsSf https://astral.sh/uv/install.sh | sh

# On Windows (PowerShell)
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"

# Using pip
pip install uv
```

#### Install EmailCrawler
```bash
# Clone repository
git clone https://github.com/yourusername/emailcrawler.git
cd emailcrawler

# Install dependencies (creates virtual environment automatically)
uv sync

# Verify installation
uv run python -m emailcrawler --help
```

### Method 2: Using pip + venv

Traditional Python installation method.

```bash
# Clone repository
git clone https://github.com/yourusername/emailcrawler.git
cd emailcrawler

# Create virtual environment
python -m venv .venv

# Activate virtual environment
# On macOS/Linux:
source .venv/bin/activate
# On Windows:
.venv\Scripts\activate

# Install dependencies
pip install -e .

# Verify installation
python -m emailcrawler --help
```

### Method 3: Using pipx (Isolated Installation)

Install EmailCrawler as a standalone tool without affecting system Python.

```bash
# Install pipx if not already installed
pip install pipx

# Install EmailCrawler
pipx install git+https://github.com/yourusername/emailcrawler.git

# Use directly from anywhere
emailcrawler --help
```

### Method 4: Using Docker (Containerized)

Run EmailCrawler in a Docker container for complete isolation.

```dockerfile
# Dockerfile
FROM python:3.12-slim

WORKDIR /app

COPY pyproject.toml uv.lock ./
RUN pip install uv && uv sync --no-dev

COPY emailcrawler/ ./emailcrawler/
COPY main.py run_api.py ./

EXPOSE 8035
CMD ["python", "run_api.py"]
```

```bash
# Build image
docker build -t emailcrawler .

# Run CLI
docker run --rm emailcrawler python -m emailcrawler https://example.com

# Run API server
docker run -p 8035:8035 emailcrawler
```

## Database Configuration

EmailCrawler supports two storage backends:

### SQLite (Default)
- **Pros**: No setup required, single file database
- **Cons**: Limited concurrency, not suitable for high-traffic production
- **Use case**: Development, testing, low-traffic deployments

### PostgreSQL (Recommended for Production)
- **Pros**: High performance, excellent concurrency, production-ready
- **Cons**: Requires PostgreSQL server setup
- **Use case**: Production deployments, high-traffic scenarios

#### PostgreSQL Setup

##### Option 1: Using Docker Compose (Easiest)
```bash
# Start PostgreSQL and EmailCrawler
docker-compose up -d

# View logs
docker-compose logs -f
```

##### Option 2: Manual PostgreSQL Setup
```bash
# Install PostgreSQL (Ubuntu/Debian)
sudo apt update
sudo apt install postgresql postgresql-contrib

# Create database and user
sudo -u postgres psql
CREATE DATABASE emailcrawler;
CREATE USER emailcrawler_user WITH PASSWORD 'your_secure_password';
GRANT ALL PRIVILEGES ON DATABASE emailcrawler TO emailcrawler_user;
\q

# Set environment variables
export STORAGE_TYPE=postgresql
export DATABASE_URL="postgresql://emailcrawler_user:your_secure_password@localhost:5432/emailcrawler"

# Run the application
python run_api.py
```

##### Option 3: Using Managed PostgreSQL (AWS RDS, Google Cloud SQL, etc.)
```bash
# Set environment variables
export STORAGE_TYPE=postgresql
export DATABASE_URL="postgresql://username:password@your-postgres-host:5432/emailcrawler"

# Run the application
python run_api.py
```

## Environment Variables

Create a `.env` file in the project root:

```bash
# Storage Configuration
STORAGE_TYPE=sqlite  # or 'postgresql'/'postgres'

# PostgreSQL Configuration (only if STORAGE_TYPE=postgresql)
DATABASE_URL=postgresql://username:password@localhost:5432/emailcrawler
# OR individual settings:
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=emailcrawler
POSTGRES_USER=postgres
POSTGRES_PASSWORD=password
POSTGRES_MIN_CONNECTIONS=5
POSTGRES_MAX_CONNECTIONS=20

# API Configuration
API_HOST=0.0.0.0
API_PORT=8035
LOG_LEVEL=info
```

## Performance Configuration

### Development Profile (SQLite)
```bash
# Uses SQLite with moderate rate limits
export STORAGE_TYPE=sqlite
python run_api.py
```

### Production Profile (PostgreSQL)
```bash
# High-performance PostgreSQL setup
export STORAGE_TYPE=postgresql
export DATABASE_URL="postgresql://user:pass@host:5432/db"
export POSTGRES_MIN_CONNECTIONS=10
export POSTGRES_MAX_CONNECTIONS=50
python run_api.py
```

## Development Installation

For contributors and developers who want to modify EmailCrawler.

### Using uv (Recommended)
```bash
git clone https://github.com/yourusername/emailcrawler.git
cd emailcrawler

# Install with development dependencies
uv sync --dev

# Install pre-commit hooks
uv run pre-commit install

# Run tests
uv run pytest
```

### Using pip
```bash
git clone https://github.com/yourusername/emailcrawler.git
cd emailcrawler

python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install with development dependencies
pip install -e ".[dev]"

# Install pre-commit hooks
pre-commit install

# Run tests
pytest
```

## Verifying Installation

### 1. Check CLI Installation
```bash
# Test CLI help
python -m emailcrawler --help

# Test basic crawl (should work)
python -m emailcrawler https://httpbin.org/html --max-pages 1
```

Expected output:
```
🚀 Starting EmailCrawler for: https://httpbin.org/html
⚙️  Settings: 10 concurrent, 5.0 req/sec, max 1 pages

============================================================
📧 EMAIL CRAWLER RESULTS
============================================================
🌐 Website: https://httpbin.org/html
📄 Pages crawled: 1
📧 Emails found: 0
...
```

### 2. Check API Installation
```bash
# Start API server
python run_api.py

# In another terminal, test API
curl http://localhost:8035/
```

Expected output:
```json
{
  "name": "Email Crawler API",
  "version": "1.0.0",
  "description": "Fast email crawler with real-time streaming progress"
}
```

### 3. Run Test Suite
```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=emailcrawler
```

## Platform-Specific Instructions

### Windows

#### PowerShell Execution Policy
```powershell
# Enable script execution
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

#### Windows Terminal (Recommended)
Install Windows Terminal for better console experience:
```powershell
winget install Microsoft.WindowsTerminal
```

#### Path Issues
If Python is not in PATH:
```powershell
# Add Python to PATH
$env:PATH += ";C:\Python312\Scripts;C:\Python312"
```

### macOS

#### Homebrew Python (Recommended)
```bash
# Install Python via Homebrew
brew install python@3.12

# Install uv
brew install uv
```

#### Xcode Command Line Tools
```bash
# Install if not already installed
xcode-select --install
```

### Linux

#### Ubuntu/Debian
```bash
# Install Python 3.12
sudo apt update
sudo apt install python3.12 python3.12-venv python3.12-dev

# Install uv
curl -LsSf https://astral.sh/uv/install.sh | sh
source $HOME/.cargo/env
```

#### CentOS/RHEL/Fedora
```bash
# Install Python 3.12
sudo dnf install python3.12 python3.12-devel

# Install uv
curl -LsSf https://astral.sh/uv/install.sh | sh
source $HOME/.cargo/env
```

#### Arch Linux
```bash
# Install Python
sudo pacman -S python python-pip

# Install uv
sudo pacman -S uv
```

## Dependencies

### Core Dependencies
- **aiohttp**: Async HTTP client for web requests
- **asyncio-throttle**: Rate limiting for respectful crawling
- **beautifulsoup4**: HTML parsing and link extraction
- **lxml**: Fast XML/HTML parser
- **validators**: URL validation
- **tqdm**: Progress bars for CLI
- **aiofiles**: Async file operations

### API Dependencies
- **fastapi**: Modern web framework for API
- **uvicorn**: ASGI server for FastAPI
- **pydantic**: Data validation and serialization

### Development Dependencies
- **pytest**: Testing framework
- **pytest-asyncio**: Async testing support
- **pytest-cov**: Coverage reporting
- **black**: Code formatting
- **flake8**: Code linting
- **mypy**: Type checking
- **pre-commit**: Git hooks

## Configuration

### Environment Variables
```bash
# Optional: Override default settings
export EMAILCRAWLER_DEFAULT_RATE_LIMIT=3.0
export EMAILCRAWLER_DEFAULT_MAX_CONCURRENT=8
export EMAILCRAWLER_LOG_LEVEL=INFO

# API server configuration
export EMAILCRAWLER_HOST=0.0.0.0
export EMAILCRAWLER_PORT=8035
```

### Configuration File (Future)
```toml
# emailcrawler.toml
[default]
max_concurrent_requests = 10
rate_limit_per_second = 5.0
max_pages_per_domain = 50
max_depth = 2
timeout = 30

[profiles.aggressive]
max_concurrent_requests = 25
rate_limit_per_second = 10.0
max_pages_per_domain = 200
max_depth = 3

[profiles.gentle]
max_concurrent_requests = 3
rate_limit_per_second = 1.0
max_pages_per_domain = 20
max_depth = 2
```

## Troubleshooting

### Common Issues

#### 1. "Command not found" Error
```bash
# Problem: emailcrawler command not found
# Solution: Check if virtual environment is activated
source .venv/bin/activate  # Linux/macOS
# or
.venv\Scripts\activate  # Windows

# Or use uv run
uv run python -m emailcrawler --help
```

#### 2. "Permission denied" Error
```bash
# Problem: Permission denied when installing
# Solution: Use --user flag or virtual environment
pip install --user emailcrawler

# Or create virtual environment
python -m venv .venv
source .venv/bin/activate
pip install emailcrawler
```

#### 3. "Module not found" Error
```bash
# Problem: ImportError or ModuleNotFoundError
# Solution: Install in development mode
pip install -e .

# Or check Python path
python -c "import sys; print(sys.path)"
```

#### 4. SSL Certificate Errors
```bash
# Problem: SSL certificate verification failed
# Solution: Update certificates (macOS)
/Applications/Python\ 3.12/Install\ Certificates.command

# Or install certificates (Ubuntu)
sudo apt-get update && sudo apt-get install ca-certificates
```

#### 5. Rate Limiting Issues
```bash
# Problem: Getting blocked by websites
# Solution: Reduce rate limits
python -m emailcrawler https://example.com --rate-limit 1.0 --max-concurrent 3
```

### Performance Issues

#### High Memory Usage
```bash
# Reduce concurrent requests
python -m emailcrawler https://example.com --max-concurrent 5 --max-pages 50
```

#### Slow Performance
```bash
# Increase concurrent requests (if not blocked)
python -m emailcrawler https://example.com --max-concurrent 20 --rate-limit 8.0
```

### Debug Mode

Enable verbose logging for troubleshooting:
```bash
# CLI debug mode
python -m emailcrawler https://example.com --verbose

# API debug mode
uvicorn emailcrawler.api:app --log-level debug
```

## Updating EmailCrawler

### Using uv
```bash
cd emailcrawler
git pull origin main
uv sync
```

### Using pip
```bash
cd emailcrawler
git pull origin main
pip install -e .
```

### Using pipx
```bash
pipx upgrade emailcrawler
```

## Uninstalling

### Virtual Environment
```bash
# Simply delete the virtual environment
rm -rf .venv
```

### pipx Installation
```bash
pipx uninstall emailcrawler
```

### System Installation
```bash
pip uninstall emailcrawler
```

## Next Steps

After successful installation:

1. 📖 Read the [Quick Start Guide](quick-start.md)
2. 🌐 Try the [API Tutorial](tutorials/api-tutorial.md)
3. ⚙️ Configure with [Configuration Guide](configuration.md)
4. 🏗️ Understand the [Architecture](architecture/overview.md)

---

**Installation complete! Ready to start crawling for emails! 📧🚀** 