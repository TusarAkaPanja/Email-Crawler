# Configuration Guide ⚙️

Complete guide to configuring EmailCrawler for optimal performance and behavior.

## Configuration Overview

EmailCrawler can be configured through:
1. **CLI Arguments** - Command line options
2. **API Parameters** - HTTP request parameters  
3. **Environment Variables** - System environment settings
4. **Configuration Files** - JSON/YAML config files (future)

## Core Settings

### URL Configuration

#### Primary URL
- **CLI**: Positional argument
- **API**: `url` field
- **Type**: String (valid URL)
- **Required**: Yes

```bash
# CLI
python -m emailcrawler https://example.com

# API
{"url": "https://example.com"}
```

#### Specific Pages
- **CLI**: `--pages`
- **API**: `specific_pages`
- **Type**: Array of URLs
- **Default**: Auto-discovery

```bash
# CLI
python -m emailcrawler https://example.com \
  --pages https://example.com/contact \
          https://example.com/about

# API
{
  "url": "https://example.com",
  "specific_pages": [
    "https://example.com/contact",
    "https://example.com/about"
  ]
}
```

## Performance Settings

### Concurrency Control

#### Maximum Concurrent Requests
- **CLI**: `--max-concurrent`, `-c`
- **API**: `max_concurrent_requests`
- **Type**: Integer
- **Range**: 1-50
- **Default**: 10

Controls how many HTTP requests are made simultaneously.

```bash
# CLI
python -m emailcrawler https://example.com --max-concurrent 15

# API
{"max_concurrent_requests": 15}
```

**Performance Impact:**
- **Low (1-5)**: Slow but respectful to servers
- **Medium (6-15)**: Balanced performance
- **High (16-50)**: Fast but may overwhelm servers

#### Rate Limiting
- **CLI**: `--rate-limit`, `-r`
- **API**: `rate_limit_per_second`
- **Type**: Float
- **Range**: 0.1-20.0
- **Default**: 5.0
- **Unit**: Requests per second

```bash
# CLI
python -m emailcrawler https://example.com --rate-limit 2.5

# API
{"rate_limit_per_second": 2.5}
```

**Recommended Values:**
- **Conservative**: 1.0-2.0 req/sec
- **Moderate**: 3.0-7.0 req/sec  
- **Aggressive**: 8.0+ req/sec

### Crawling Limits

#### Maximum Pages Per Domain
- **CLI**: `--max-pages`, `-m`
- **API**: `max_pages_per_domain`
- **Type**: Integer
- **Range**: 1-500
- **Default**: 50

```bash
# CLI
python -m emailcrawler https://example.com --max-pages 100

# API
{"max_pages_per_domain": 100}
```

#### Maximum Crawl Depth
- **CLI**: `--max-depth`, `-d`
- **API**: `max_depth`
- **Type**: Integer
- **Range**: 1-5
- **Default**: 2

Controls how many levels deep to follow links.

```bash
# CLI
python -m emailcrawler https://example.com --max-depth 3

# API
{"max_depth": 3}
```

**Depth Examples:**
- **Depth 1**: Only the starting URL
- **Depth 2**: Starting URL + direct links
- **Depth 3**: Starting URL + direct links + their links

### Network Settings

#### Request Timeout
- **CLI**: `--timeout`, `-t`
- **API**: `timeout`
- **Type**: Integer
- **Range**: 5-120
- **Default**: 30
- **Unit**: Seconds

```bash
# CLI
python -m emailcrawler https://example.com --timeout 45

# API
{"timeout": 45}
```

#### User Agent
- **CLI**: `--user-agent`, `-u`
- **API**: `user_agent`
- **Type**: String
- **Default**: `"EmailCrawler/1.0 (+https://github.com/emailcrawler)"`

```bash
# CLI
python -m emailcrawler https://example.com \
  --user-agent "MyBot/1.0"

# API
{"user_agent": "MyBot/1.0"}
```

## Output Configuration

### Output File Location
- **CLI**: `--output`, `-o`
- **API**: Results via HTTP response
- **Type**: String (file path)
- **Default**: `results_<domain>.json`

```bash
# CLI
python -m emailcrawler https://example.com \
  --output custom_results.json
```

### Logging Level
- **CLI**: `--verbose`, `-v`
- **API**: Configured at server level
- **Type**: Boolean flag
- **Default**: False

```bash
# CLI - Enable verbose logging
python -m emailcrawler https://example.com --verbose
```

## Configuration Profiles

### Quick Start (Default)
Balanced settings for most use cases:

```bash
python -m emailcrawler https://example.com
```

```json
{
  "url": "https://example.com",
  "max_concurrent_requests": 10,
  "rate_limit_per_second": 5.0,
  "max_pages_per_domain": 50,
  "max_depth": 2,
  "timeout": 30
}
```

### High Performance
For large websites with robust servers:

```bash
python -m emailcrawler https://example.com \
  --max-concurrent 25 \
  --rate-limit 10.0 \
  --max-pages 200 \
  --max-depth 3
```

```json
{
  "url": "https://example.com",
  "max_concurrent_requests": 25,
  "rate_limit_per_second": 10.0,
  "max_pages_per_domain": 200,
  "max_depth": 3,
  "timeout": 30
}
```

### Gentle Crawling
Respectful settings for smaller websites:

```bash
python -m emailcrawler https://example.com \
  --max-concurrent 3 \
  --rate-limit 1.0 \
  --max-pages 20 \
  --timeout 45
```

```json
{
  "url": "https://example.com",
  "max_concurrent_requests": 3,
  "rate_limit_per_second": 1.0,
  "max_pages_per_domain": 20,
  "max_depth": 2,
  "timeout": 45
}
```

### Targeted Crawling
For specific pages only:

```bash
python -m emailcrawler https://example.com \
  --pages https://example.com/contact \
          https://example.com/about \
          https://example.com/team
```

```json
{
  "url": "https://example.com",
  "specific_pages": [
    "https://example.com/contact",
    "https://example.com/about", 
    "https://example.com/team"
  ],
  "max_concurrent_requests": 10,
  "rate_limit_per_second": 5.0
}
```

## Email Detection Configuration

### Built-in Email Patterns

EmailCrawler uses two regex patterns for email detection:

1. **General Pattern**: `\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b`
2. **Priority Pattern**: `\b(?:info|contact|career|careers|support|help|sales|admin|hello|hi)@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b`

### Contact Keywords

URLs containing these keywords are prioritized:
- `contact`, `about`, `team`, `career`, `careers`
- `job`, `jobs`, `support`, `help`, `info`
- `company`, `staff`, `people`, `directory`

## Environment Variables

### API Server Configuration

```bash
# Set API host and port
export EMAILCRAWLER_HOST=0.0.0.0
export EMAILCRAWLER_PORT=8035

# Set log level
export EMAILCRAWLER_LOG_LEVEL=INFO

# Start server
python run_api.py
```

### Default Rate Limits

```bash
# Override default rate limits
export EMAILCRAWLER_DEFAULT_RATE_LIMIT=3.0
export EMAILCRAWLER_DEFAULT_MAX_CONCURRENT=8
```

## Advanced Configuration

### Custom Headers

```python
# Programmatic configuration
crawler = EmailCrawler(
    max_concurrent_requests=15,
    rate_limit_per_second=3.0,
    user_agent="CustomBot/2.0"
)

# Add custom headers
crawler.session_config['headers'].update({
    'Accept-Language': 'en-US,en;q=0.9',
    'Referer': 'https://google.com'
})
```

### Proxy Configuration

```python
# Configure proxy (future feature)
crawler = EmailCrawler(
    proxy_url="http://proxy.example.com:8080",
    proxy_auth=("username", "password")
)
```

## Configuration Validation

### Input Validation Rules

| Parameter | Validation |
|-----------|------------|
| `url` | Must be valid HTTP/HTTPS URL |
| `specific_pages` | Each URL must be valid |
| `max_concurrent_requests` | 1 ≤ value ≤ 50 |
| `rate_limit_per_second` | 0.1 ≤ value ≤ 20.0 |
| `max_pages_per_domain` | 1 ≤ value ≤ 500 |
| `max_depth` | 1 ≤ value ≤ 5 |
| `timeout` | 5 ≤ value ≤ 120 |

### Error Examples

```bash
# Invalid URL
python -m emailcrawler invalid-url
# Error: Invalid URL provided

# Out of range concurrent requests
curl -X POST /crawl -d '{"url": "https://example.com", "max_concurrent_requests": 100}'
# Error: ensure this value is less than or equal to 50
```

## Performance Tuning

### Memory Optimization

- Use streaming responses for large result sets
- Limit `max_pages_per_domain` for memory-constrained environments
- Monitor memory usage with `--verbose` logging

### Network Optimization

- Adjust `timeout` based on target website responsiveness
- Use `rate_limit_per_second` to avoid being blocked
- Configure `max_concurrent_requests` based on server capacity

### Target Website Considerations

#### Small/Personal Websites
```json
{
  "max_concurrent_requests": 2,
  "rate_limit_per_second": 0.5,
  "max_pages_per_domain": 10,
  "timeout": 45
}
```

#### Corporate Websites
```json
{
  "max_concurrent_requests": 10,
  "rate_limit_per_second": 5.0,
  "max_pages_per_domain": 100,
  "timeout": 30
}
```

#### Large E-commerce Sites
```json
{
  "max_concurrent_requests": 20,
  "rate_limit_per_second": 8.0,
  "max_pages_per_domain": 300,
  "timeout": 25
}
```

## Troubleshooting Configuration

### Common Issues

#### "Too many requests" errors
**Solution**: Reduce `rate_limit_per_second` and `max_concurrent_requests`

#### "Connection timeout" errors
**Solution**: Increase `timeout` value

#### "No emails found"
**Solution**: Increase `max_depth` or use `specific_pages`

#### Memory usage too high
**Solution**: Reduce `max_pages_per_domain` and `max_concurrent_requests`

### Debug Configuration

Enable verbose logging to debug configuration issues:

```bash
# CLI
python -m emailcrawler https://example.com --verbose

# Check API server logs
python run_api.py  # Logs will show configuration details
```

---

**Optimal configuration depends on your specific use case and target websites. Start conservative and adjust based on performance! 🎯** 