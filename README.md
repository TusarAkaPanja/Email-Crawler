# EmailCrawler 🚀

Fast and optimized email crawler for extracting contact emails from websites with real-time streaming progress.

![Python](https://img.shields.io/badge/python-3.8+-blue.svg)
![FastAPI](https://img.shields.io/badge/FastAPI-0.104+-green.svg)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-12+-blue.svg)
![SQLite](https://img.shields.io/badge/SQLite-3.0+-lightgrey.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)

## ✨ Key Features

- **🔥 High Performance**: Async/await architecture with concurrent crawling
- **📊 Real-time Progress**: Server-Sent Events (SSE) streaming with live updates
- **🗄️ Dual Storage**: SQLite for development, PostgreSQL for production
- **🌐 Web API**: FastAPI-based REST API with OpenAPI documentation
- **🎯 Smart Crawling**: Prioritizes contact pages and common email patterns
- **⚡ Rate Limiting**: Configurable throttling to respect website policies
- **📱 Web Interface**: Built-in frontend for easy testing and monitoring
- **🐳 Docker Ready**: Container support with PostgreSQL integration

## 🚀 Quick Start

### Using Docker (Recommended)

#### SQLite Version (Development)
```bash
git clone <repository-url>
cd emailcrawler
docker run -p 8035:8035 emailcrawler
```

#### PostgreSQL Version (Production)
```bash
git clone <repository-url>
cd emailcrawler
docker-compose up -d
```

### Using Python

#### Installation
```bash
# Install with uv (fastest)
curl -LsSf https://astral.sh/uv/install.sh | sh
uv install

# Or with pip
pip install -e .
```

#### Run with SQLite (Default)
```bash
python run_api.py
```

#### Run with PostgreSQL
```bash
export STORAGE_TYPE=postgresql
export DATABASE_URL="postgresql://user:pass@localhost:5432/emailcrawler"
python run_api.py
```

### Access the Application
- **Web Interface**: http://localhost:8035/ui
- **API Documentation**: http://localhost:8035/docs
- **Health Check**: http://localhost:8035/health

## 🗄️ Storage Backends

### SQLite (Default)
- ✅ Zero configuration
- ✅ Single file database
- ✅ Perfect for development
- ❌ Limited concurrency
- ❌ Not suitable for production scale

### PostgreSQL (Production)
- ✅ High performance
- ✅ Excellent concurrency
- ✅ Production-ready
- ✅ Advanced indexing and querying
- ✅ Connection pooling
- ❌ Requires PostgreSQL setup

## 📊 Storage Comparison

| Feature | SQLite | PostgreSQL |
|---------|--------|------------|
| **Setup Complexity** | None | Moderate |
| **Concurrent Jobs** | Limited | Unlimited |
| **Data Persistence** | File-based | Server-based |
| **Query Performance** | Good | Excellent |
| **Scalability** | Low | High |
| **Production Ready** | No | Yes |
| **Connection Pooling** | No | Yes |
| **Advanced Analytics** | Limited | Full SQL |

## 🔧 Configuration

### Environment Variables

```bash
# Storage Configuration
STORAGE_TYPE=sqlite              # or 'postgresql'

# PostgreSQL Settings (if using PostgreSQL)
DATABASE_URL=postgresql://user:pass@host:5432/db
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=emailcrawler
POSTGRES_USER=postgres
POSTGRES_PASSWORD=password
POSTGRES_MIN_CONNECTIONS=5
POSTGRES_MAX_CONNECTIONS=20

# API Settings
API_HOST=0.0.0.0
API_PORT=8035
LOG_LEVEL=info
```

### Performance Profiles

#### Development (SQLite)
```json
{
  "max_concurrent_requests": 5,
  "rate_limit_per_second": 2.0,
  "max_pages_per_domain": 20
}
```

#### Production (PostgreSQL)
```json
{
  "max_concurrent_requests": 20,
  "rate_limit_per_second": 10.0,
  "max_pages_per_domain": 100
}
```

## 📡 API Usage

### Start Crawling Job
```bash
curl -X POST "http://localhost:8035/crawl" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://example.com",
    "max_pages_per_domain": 50,
    "max_concurrent_requests": 10
  }'
```

### Stream Real-time Progress
```bash
curl -N "http://localhost:8035/crawl/{job_id}/stream"
```

### Get Job Results
```bash
curl "http://localhost:8035/crawl/{job_id}"
```

### List All Jobs
```bash
curl "http://localhost:8035/jobs?limit=10&offset=0"
```

## 🐳 Docker Deployment

### Development Setup
```bash
# SQLite version
docker build -t emailcrawler .
docker run -p 8035:8035 emailcrawler
```

### Production Setup
```bash
# PostgreSQL version with Docker Compose
docker-compose up -d

# View logs
docker-compose logs -f emailcrawler
docker-compose logs -f postgres
```

### Docker Compose Configuration
```yaml
version: '3.8'
services:
  postgres:
    image: postgres:15
    environment:
      POSTGRES_DB: emailcrawler
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: password
    volumes:
      - postgres_data:/var/lib/postgresql/data
    
  emailcrawler:
    build: .
    environment:
      STORAGE_TYPE: postgresql
      DATABASE_URL: postgresql://postgres:password@postgres:5432/emailcrawler
    ports:
      - "8035:8035"
    depends_on:
      - postgres
```

## 📊 Monitoring & Analytics

### Health Check
```bash
curl http://localhost:8035/health
```

**Response:**
```json
{
  "status": "healthy",
  "timestamp": "2024-01-01T12:00:00Z",
  "stats": {
    "total_jobs": 150,
    "active_jobs": 5,
    "total_emails_found": 1250,
    "avg_processing_time_seconds": 45.2
  }
}
```

### Job Statistics (PostgreSQL only)
- Total jobs processed
- Jobs by status distribution
- Recent activity (last 24 hours)
- Total emails discovered
- Average processing time
- Top crawled domains
- Job history per URL

## 🛠️ Advanced Features

### Connection Pooling (PostgreSQL)
```python
# Automatic connection pooling
min_connections = 5
max_connections = 20
# Connections are managed automatically
```

### Database Indexes
```sql
-- Automatically created indexes for performance
CREATE INDEX idx_crawl_jobs_status ON crawl_jobs(status);
CREATE INDEX idx_crawl_jobs_created_at ON crawl_jobs(created_at);
CREATE INDEX idx_crawl_jobs_url ON crawl_jobs USING GIN ((settings->>'url'));
```

### Job Persistence
- **SQLite**: File-based persistence
- **PostgreSQL**: Full ACID compliance with transactions
- **Memory Cache**: Hot cache for active jobs
- **Automatic Cleanup**: Configurable old job removal

## 🔒 Production Considerations

### Security
- No authentication (add reverse proxy with auth)
- Rate limiting per job (no global API limits yet)
- Input validation with Pydantic
- SQL injection protection (parameterized queries)

### Performance
- Connection pooling for PostgreSQL
- Async/await throughout the stack
- Efficient database queries with indexes
- Memory-efficient streaming responses

### Scalability
- Horizontal scaling with load balancer
- PostgreSQL supports unlimited concurrent jobs
- Configurable resource limits per job
- Background job processing

## 📝 Example Scenarios

### Basic Email Extraction
```python
import requests

response = requests.post("http://localhost:8035/crawl", json={
    "url": "https://company.com",
    "max_pages_per_domain": 30
})

job_id = response.json()["job_id"]
print(f"Job started: {job_id}")
```

### High-Performance Crawling
```python
response = requests.post("http://localhost:8035/crawl", json={
    "url": "https://company.com",
    "max_concurrent_requests": 20,
    "max_pages_per_domain": 100,
    "rate_limit_per_second": 10.0,
    "max_depth": 3
})
```

### Specific Page Targeting
```python
response = requests.post("http://localhost:8035/crawl", json={
    "url": "https://company.com",
    "specific_pages": [
        "https://company.com/contact",
        "https://company.com/about",
        "https://company.com/team"
    ]
})
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

### Development Setup
```bash
# Clone repository
git clone <repository-url>
cd emailcrawler

# Install development dependencies
uv install --dev

# Run tests
pytest

# Format code
black emailcrawler/
flake8 emailcrawler/
```

## 📚 Documentation

- [Installation Guide](docs/installation.md) - Detailed setup instructions
- [Configuration Reference](docs/configuration.md) - All configuration options
- [API Documentation](docs/api/reference.md) - Complete API reference
- [Architecture Overview](docs/architecture/flow-diagrams.md) - System design
- [Development Guide](docs/development/guide.md) - Contributing guidelines

## 📋 Requirements

- **Python**: 3.8+ (3.12+ recommended)
- **Memory**: 512MB+ RAM
- **Disk**: 100MB+ for SQLite, 1GB+ for PostgreSQL
- **CPU**: Multi-core recommended for concurrent processing
- **PostgreSQL**: 12+ (if using PostgreSQL backend)

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- Built with [FastAPI](https://fastapi.tiangolo.com/) for high-performance APIs
- Uses [aiohttp](https://aiohttp.readthedocs.io/) for async HTTP requests
- Database support via [asyncpg](https://github.com/MagicStack/asyncpg) (PostgreSQL) and [aiosqlite](https://github.com/omnilib/aiosqlite) (SQLite)
- Web scraping powered by [BeautifulSoup](https://www.crummy.com/software/BeautifulSoup/)
- Container support with [Docker](https://www.docker.com/)

---

**⚡ Start crawling emails faster with dual storage support!** 