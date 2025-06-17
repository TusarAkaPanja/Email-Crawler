# Developer Guide 💻

Complete guide for contributors and developers working with EmailCrawler.

## Getting Started

### Prerequisites

- Python 3.12 or higher
- Git
- `uv` (recommended) or `pip`
- Basic knowledge of asyncio and FastAPI

### Development Setup

1. **Clone the repository:**
```bash
git clone https://github.com/yourusername/emailcrawler.git
cd emailcrawler
```

2. **Create development environment:**
```bash
# Using uv (recommended)
uv sync --dev

# Or using pip
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

3. **Verify installation:**
```bash
# Test CLI
python -m emailcrawler --help

# Test API
python run_api.py &
curl http://localhost:8035/
```

## Project Structure

```
EmailCrawler/
├── emailcrawler/              # Main package
│   ├── __init__.py           # Package initialization
│   ├── __main__.py           # Module entry point
│   ├── crawler.py            # Core crawling logic
│   ├── main.py               # CLI interface
│   └── api.py                # FastAPI application
├── docs/                     # Documentation
│   ├── api/                  # API documentation
│   ├── architecture/         # Architecture docs
│   ├── development/          # Development guides
│   ├── tutorials/            # Tutorials
│   └── reference/            # Reference materials
├── tests/                    # Test suite
│   ├── unit/                 # Unit tests
│   ├── integration/          # Integration tests
│   └── fixtures/             # Test fixtures
├── examples/                 # Example scripts
├── scripts/                  # Development scripts
├── main.py                   # Alternative entry point
├── run_api.py               # API server launcher
├── test_api.py              # API test script
├── pyproject.toml           # Project configuration
├── README.md                # Main documentation
└── .gitignore              # Git ignore rules
```

## Core Components

### EmailCrawler Class

The main crawler implementation in `emailcrawler/crawler.py`:

```python
class EmailCrawler:
    """Fast and optimized email crawler using async/await"""
    
    def __init__(self, max_concurrent_requests=10, ...):
        # Initialize configuration
        
    async def crawl_website(self, start_url, specific_pages=None, max_depth=2):
        # Main crawling logic
        
    async def _fetch_page(self, session, url):
        # Fetch individual page
        
    def _extract_emails_from_text(self, text):
        # Extract emails using regex
```

### StreamingEmailCrawler Class

Extended crawler with progress tracking in `emailcrawler/api.py`:

```python
class StreamingEmailCrawler(EmailCrawler):
    """Extended EmailCrawler with streaming capabilities"""
    
    def __init__(self, job_manager, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.job_manager = job_manager
        
    async def _update_progress(self, status, message, **kwargs):
        # Update job progress for streaming
        
    async def crawl_website_with_progress(self, start_url, ...):
        # Crawling with progress updates
```

### JobManager Class

Manages concurrent crawling jobs:

```python
class JobManager:
    """Manages crawl jobs and their progress"""
    
    def create_job(self, settings):
        # Create new job with unique ID
        
    async def update_job_progress(self, job_id, status, message, **kwargs):
        # Update job progress state
        
    def get_job(self, job_id):
        # Retrieve job by ID
```

## Development Workflow

### 1. Feature Development

1. **Create feature branch:**
```bash
git checkout -b feature/your-feature-name
```

2. **Implement feature:**
```python
# Add new functionality to appropriate module
# Follow existing code patterns and conventions
```

3. **Add tests:**
```python
# tests/unit/test_your_feature.py
import pytest
from emailcrawler.crawler import EmailCrawler

def test_your_feature():
    crawler = EmailCrawler()
    result = crawler.your_method()
    assert result == expected_value
```

4. **Update documentation:**
```markdown
# Add documentation for new features
# Update API reference if needed
```

### 2. Testing

#### Run Unit Tests
```bash
pytest tests/unit/ -v
```

#### Run Integration Tests
```bash
pytest tests/integration/ -v
```

#### Run All Tests with Coverage
```bash
pytest --cov=emailcrawler --cov-report=html
```

#### Test API Manually
```bash
# Start API server
python run_api.py

# Run API tests
python test_api.py
```

### 3. Code Quality

#### Format Code
```bash
black emailcrawler/
black tests/
```

#### Lint Code
```bash
flake8 emailcrawler/
flake8 tests/
```

#### Type Checking
```bash
mypy emailcrawler/
```

#### Pre-commit Hooks
```bash
pre-commit install
pre-commit run --all-files
```

## Adding New Features

### 1. New Email Patterns

To add new email detection patterns:

```python
# In emailcrawler/crawler.py
class EmailCrawler:
    EMAIL_PATTERNS = [
        r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',
        r'\b(?:info|contact|career|careers|support|help|sales|admin|hello|hi)@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',
        # Add your new pattern here
        r'your_new_pattern_here'
    ]
```

### 2. New API Endpoints

To add new API endpoints:

```python
# In emailcrawler/api.py
@app.get("/your-new-endpoint")
async def your_new_endpoint():
    """Description of your endpoint"""
    return {"message": "Your response"}
```

### 3. New Configuration Options

To add new configuration parameters:

1. **Update CLI arguments:**
```python
# In emailcrawler/main.py
parser.add_argument(
    "--your-option",
    type=str,
    default="default_value",
    help="Description of your option"
)
```

2. **Update API models:**
```python
# In emailcrawler/api.py
class CrawlSettings(BaseModel):
    # ... existing fields ...
    your_option: Optional[str] = Field("default_value", description="Your option description")
```

3. **Update crawler implementation:**
```python
# In emailcrawler/crawler.py
def __init__(self, your_option="default_value", ...):
    self.your_option = your_option
```

## Testing Strategy

### Unit Tests

Test individual components in isolation:

```python
# tests/unit/test_crawler.py
import pytest
from unittest.mock import AsyncMock, patch
from emailcrawler.crawler import EmailCrawler

@pytest.mark.asyncio
async def test_fetch_page_success():
    crawler = EmailCrawler()
    
    with patch('aiohttp.ClientSession.get') as mock_get:
        mock_response = AsyncMock()
        mock_response.status = 200
        mock_response.text.return_value = "<html>test@example.com</html>"
        mock_get.return_value.__aenter__.return_value = mock_response
        
        # Test implementation
        result = await crawler._fetch_page(session, "http://example.com")
        
        assert result.status_code == 200
        assert "test@example.com" in result.emails
```

### Integration Tests

Test complete workflows:

```python
# tests/integration/test_api_integration.py
import pytest
from fastapi.testclient import TestClient
from emailcrawler.api import app

@pytest.fixture
def client():
    return TestClient(app)

def test_crawl_job_lifecycle(client):
    # Start crawl job
    response = client.post("/crawl", json={
        "url": "https://httpbin.org/html",
        "max_pages_per_domain": 1
    })
    assert response.status_code == 200
    job_id = response.json()["job_id"]
    
    # Check job status
    response = client.get(f"/crawl/{job_id}")
    assert response.status_code == 200
```

### Test Fixtures

Create reusable test data:

```python
# tests/fixtures/websites.py
import pytest

@pytest.fixture
def sample_html():
    return """
    <html>
        <body>
            <p>Contact us at info@example.com</p>
            <a href="/contact">Contact Page</a>
        </body>
    </html>
    """

@pytest.fixture
def crawl_settings():
    return {
        "url": "https://example.com",
        "max_concurrent_requests": 5,
        "rate_limit_per_second": 2.0,
        "max_pages_per_domain": 10
    }
```

## Performance Optimization

### 1. Async Best Practices

- Use `async`/`await` for I/O operations
- Avoid blocking operations in async functions
- Use `asyncio.gather()` for parallel operations

```python
# Good: Parallel processing
results = await asyncio.gather(*[
    self._fetch_page(session, url) 
    for url in urls
])

# Bad: Sequential processing
results = []
for url in urls:
    result = await self._fetch_page(session, url)
    results.append(result)
```

### 2. Memory Management

- Use generators for large data sets
- Clean up resources properly
- Monitor memory usage in long-running operations

```python
# Good: Generator for streaming
async def generate_results():
    for page in pages:
        result = await process_page(page)
        yield result
        # Memory is freed after each yield

# Bad: Loading everything into memory
results = []
for page in pages:
    result = await process_page(page)
    results.append(result)  # Accumulates memory
```

### 3. Rate Limiting

- Use `asyncio_throttle` for rate limiting
- Implement exponential backoff for errors
- Respect server rate limits

```python
async def fetch_with_backoff(session, url, max_retries=3):
    for attempt in range(max_retries):
        try:
            async with self.throttler:
                async with session.get(url) as response:
                    return await response.text()
        except Exception as e:
            if attempt < max_retries - 1:
                await asyncio.sleep(2 ** attempt)  # Exponential backoff
            else:
                raise e
```

## API Development

### Adding Streaming Endpoints

```python
@app.get("/your-stream")
async def your_streaming_endpoint():
    async def generate_data():
        for i in range(100):
            data = {"progress": i, "message": f"Processing {i}"}
            yield f"data: {json.dumps(data)}\n\n"
            await asyncio.sleep(0.1)
    
    return StreamingResponse(
        generate_data(),
        media_type="text/event-stream"
    )
```

### Request Validation

```python
class YourRequestModel(BaseModel):
    required_field: str = Field(..., description="This field is required")
    optional_field: Optional[int] = Field(None, ge=1, le=100, description="Between 1-100")
    
    @validator('required_field')
    def validate_required_field(cls, v):
        if not v.strip():
            raise ValueError('Field cannot be empty')
        return v
```

### Error Handling

```python
@app.exception_handler(ValueError)
async def value_error_handler(request: Request, exc: ValueError):
    return JSONResponse(
        status_code=400,
        content={"detail": str(exc)}
    )
```

## Debugging

### 1. Enable Debug Logging

```python
import logging

logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
```

### 2. Use Python Debugger

```python
import pdb

# Set breakpoint
pdb.set_trace()

# Or use pytest with pdb
pytest --pdb tests/unit/test_crawler.py::test_specific_function
```

### 3. API Debugging

```bash
# Enable FastAPI debug mode
uvicorn emailcrawler.api:app --reload --log-level debug

# Use curl for detailed requests
curl -v -X POST "http://localhost:8035/crawl" \
  -H "Content-Type: application/json" \
  -d '{"url": "https://httpbin.org/html"}'
```

## Contributing Guidelines

### 1. Code Style

- Follow PEP 8 style guidelines
- Use type hints for function parameters and return values
- Write descriptive docstrings
- Keep functions focused and single-purpose

```python
async def extract_emails_from_text(self, text: str) -> Set[str]:
    """
    Extract email addresses from HTML text using regex patterns.
    
    Args:
        text: The HTML text content to search
        
    Returns:
        Set of unique email addresses found
        
    Raises:
        ValueError: If text is empty or None
    """
    if not text:
        raise ValueError("Text content cannot be empty")
        
    emails = set()
    for regex in self.email_regexes:
        matches = regex.findall(text)
        emails.update(matches)
    
    return {email.lower().strip() for email in emails if self._is_valid_email(email)}
```

### 2. Commit Messages

Follow conventional commit format:

```
feat: add streaming progress updates to API
fix: resolve memory leak in concurrent crawling
docs: update API reference documentation
test: add integration tests for job management
refactor: simplify email extraction logic
```

### 3. Pull Request Process

1. Fork the repository
2. Create feature branch from `main`
3. Implement changes with tests
4. Update documentation
5. Ensure all tests pass
6. Submit pull request with description

### 4. Documentation

- Update relevant documentation for new features
- Add docstrings to all public functions
- Include usage examples
- Update API reference if needed

## Release Process

### 1. Version Management

Update version in `pyproject.toml`:

```toml
[project]
version = "1.1.0"
```

### 2. Changelog

Update `CHANGELOG.md` with new features, fixes, and breaking changes.

### 3. Testing

```bash
# Run full test suite
pytest

# Test package installation
pip install -e .
python -m emailcrawler --help
```

### 4. Release

```bash
# Tag release
git tag v1.1.0
git push origin v1.1.0

# Build package
python -m build

# Upload to PyPI
python -m twine upload dist/*
```

---

**Ready to contribute? Start with a simple feature and gradually work your way up to more complex changes! 🚀** 