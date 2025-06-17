# Quick Start Guide 🚀

Get up and running with EmailCrawler in just a few minutes!

## Prerequisites

- Python 3.12 or higher
- Git (for cloning the repository)

## Installation

### Option 1: Using uv (Recommended)

```bash
# Clone the repository
git clone https://github.com/yourusername/emailcrawler.git
cd emailcrawler

# Install dependencies
uv sync
```

### Option 2: Using pip

```bash
# Clone the repository
git clone https://github.com/yourusername/emailcrawler.git
cd emailcrawler

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -e .
```

## Your First Crawl

### Using CLI

```bash
# Basic crawl
python -m emailcrawler https://example.com

# With custom settings
python -m emailcrawler https://example.com \
  --max-concurrent 15 \
  --rate-limit 3.0 \
  --max-pages 100 \
  --verbose
```

Expected output:
```
🚀 Starting EmailCrawler for: https://example.com
⚙️  Settings: 15 concurrent, 3.0 req/sec, max 100 pages

============================================================
📧 EMAIL CRAWLER RESULTS
============================================================
🌐 Website: https://example.com
📄 Pages crawled: 25
📧 Emails found: 8

📧 EMAILS FOUND:
----------------------------------------
✨ info@example.com
✨ contact@example.com
   support@example.com
   hello@example.com
   ...

============================================================
💾 Detailed results saved to: results_example_com.json
```

### Using API

1. **Start the API server:**
```bash
python run_api.py
```

2. **Start a crawl job:**
```bash
curl -X POST "http://localhost:8035/crawl" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://example.com",
    "max_concurrent_requests": 10,
    "rate_limit_per_second": 5.0
  }'
```

3. **Stream the progress:**
```bash
# Replace {job_id} with the actual job ID from step 2
curl -N "http://localhost:8035/crawl/{job_id}/stream"
```

## API Quick Test

Use our test script to verify everything works:

```bash
# Make sure API server is running first
python run_api.py

# In another terminal, run the test
python test_api.py
```

## Configuration Examples

### High Performance Setup
```bash
python -m emailcrawler https://large-website.com \
  --max-concurrent 25 \
  --rate-limit 10.0 \
  --max-pages 500 \
  --max-depth 3
```

### Gentle Crawling (Respectful)
```bash
python -m emailcrawler https://small-website.com \
  --max-concurrent 3 \
  --rate-limit 1.0 \
  --max-pages 20 \
  --timeout 45
```

### Target Specific Pages
```bash
python -m emailcrawler https://company.com \
  --pages https://company.com/contact \
          https://company.com/about \
          https://company.com/team
```

## What's Next?

- 📖 [CLI Tutorial](tutorials/cli-tutorial.md) - Comprehensive CLI guide
- 🌐 [API Tutorial](tutorials/api-tutorial.md) - Build apps with the API
- ⚙️ [Configuration](configuration.md) - All configuration options
- 🏗️ [Architecture](architecture/overview.md) - How it works under the hood

## Common Issues

### Issue: "No emails found"
**Solution:** Try increasing `--max-depth` or specify pages manually with `--pages`

### Issue: "Connection timeout"
**Solution:** Increase `--timeout` value or reduce `--rate-limit`

### Issue: "Rate limited"
**Solution:** Decrease `--rate-limit` and `--max-concurrent` values

## Support

- 📚 [Full Documentation](README.md)
- 🐛 [Report Issues](https://github.com/yourusername/emailcrawler/issues)
- 💬 [Get Help](mailto:support@emailcrawler.dev)

---

**Ready to crawl? Let's find those emails! 📧🚀** 