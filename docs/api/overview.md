# EmailCrawler API Overview 🌐

The EmailCrawler FastAPI provides a powerful, streaming-enabled interface for email extraction with real-time progress tracking.

## Key Features 🚀

### ✅ **Streaming Progress Updates**
- **Server-Sent Events (SSE)** for real-time progress
- Live progress percentage tracking (0-100%)
- Current URL being processed
- Email discovery counter
- Status phase tracking

### ✅ **Complete Configuration Control**
All CLI settings available via HTTP API:
- Concurrent request limits (1-50)
- Rate limiting (0.1-20.0 req/sec)
- Page and depth limits
- Timeout configurations
- Custom User-Agent strings
- Specific page targeting

### ✅ **Job Management System**
- Unique job IDs for tracking
- Background task processing
- Multiple concurrent jobs
- Job status persistence
- Historical job data

### ✅ **Production Ready**
- Input validation with Pydantic
- Comprehensive error handling
- CORS support for web frontends
- Graceful failure recovery
- Memory-efficient streaming

## Architecture Overview

```
┌─────────────────┐    HTTP POST     ┌─────────────────┐
│   Client App    │─────────────────→│   FastAPI App   │
│                 │                  │                 │
│  - Web Frontend │    Job ID        │  - Route Handler│
│  - Mobile App   │←─────────────────│  - Validation   │
│  - CLI Tool     │                  │  - Job Manager  │
└─────────────────┘                  └─────────────────┘
         │                                       │
         │ SSE Stream                           │ Background Task
         │ (Real-time Updates)                  │
         ▼                                       ▼
┌─────────────────┐                  ┌─────────────────┐
│ Progress Stream │                  │ Email Crawler   │
│                 │                  │                 │
│ - Live Progress │                  │ - URL Discovery │
│ - Status Updates│                  │ - Concurrent    │
│ - Email Counter │                  │   Crawling      │
│ - Final Results │                  │ - Email Extract │
└─────────────────┘                  └─────────────────┘
```

## Workflow Process

1. **Job Initialization**
   - Client sends POST request with settings
   - API validates input parameters
   - Unique job ID generated
   - Background crawler task started

2. **Real-time Streaming**
   - Client connects to SSE stream endpoint
   - Server streams progress updates every 500ms
   - Live updates include progress %, current URL, emails found

3. **Email Extraction**
   - Concurrent webpage crawling
   - Smart email pattern recognition
   - Priority-based URL processing
   - Rate-limited respectful crawling

4. **Result Delivery**
   - Final results streamed to client
   - Complete email list with statistics
   - Failed URLs with error details
   - Execution timing and metadata

## Quick Start Example

### 1. Start the API Server
```bash
python run_api.py
# Server starts on http://localhost:8035
```

### 2. Submit Crawl Job
```bash
curl -X POST "http://localhost:8035/crawl" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://example.com",
    "max_concurrent_requests": 10,
    "rate_limit_per_second": 5.0,
    "max_pages_per_domain": 50
  }'
```

Response:
```json
{
  "job_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
  "status": "started",
  "message": "Crawling job started successfully", 
  "stream_url": "/crawl/a1b2c3d4-e5f6-7890-abcd-ef1234567890/stream"
}
```

### 3. Stream Progress
```bash
curl -N "http://localhost:8035/crawl/a1b2c3d4-e5f6-7890-abcd-ef1234567890/stream"
```

Real-time output:
```
data: {"job_id":"a1b2c3d4...","status":"initializing","message":"Starting crawl operation","progress_percentage":0.0,"urls_discovered":0,"urls_crawled":0,"emails_found":0,"timestamp":"2024-01-15T10:30:00"}

data: {"job_id":"a1b2c3d4...","status":"discovering","message":"Discovered 25 URLs","progress_percentage":0.0,"urls_discovered":25,"urls_crawled":0,"emails_found":0,"timestamp":"2024-01-15T10:30:05"}

data: {"job_id":"a1b2c3d4...","status":"crawling","message":"Crawled 10/25 URLs","progress_percentage":40.0,"urls_discovered":25,"urls_crawled":10,"emails_found":5,"current_url":"https://example.com/contact","timestamp":"2024-01-15T10:30:15"}

data: {"job_id":"a1b2c3d4...","status":"completed","total_emails_found":12,"emails":["info@example.com","contact@example.com"...],"timestamp":"2024-01-15T10:31:00"}
```

## Use Cases

### 🌐 **Web Applications**
Perfect for building email discovery dashboards, lead generation tools, or contact information aggregators with real-time progress visualization.

### 📱 **Mobile Applications**  
RESTful API enables mobile app integration with live progress updates and offline result storage capabilities.

### 🔧 **Automation Systems**
Integrate email crawling into larger automation workflows, data pipelines, or scheduled batch processing systems.

### 📊 **Analytics Platforms**
Combine with analytics systems to track website contact information changes over time or competitive analysis.

## Benefits Over CLI

| Feature | CLI | API |
|---------|-----|-----|
| **Progress Tracking** | ❌ Static | ✅ Real-time streaming |
| **Remote Access** | ❌ Local only | ✅ HTTP endpoints |
| **Multiple Jobs** | ❌ Sequential | ✅ Concurrent processing |
| **Integration** | ❌ Limited | ✅ Language agnostic |
| **Monitoring** | ❌ No visibility | ✅ Live status updates |
| **Scalability** | ❌ Single instance | ✅ Distributed ready |

## Next Steps

- 📖 [API Reference](reference.md) - Complete endpoint documentation
- 🔄 [Streaming Guide](streaming.md) - Deep dive into SSE implementation
- 💻 [Code Examples](examples.md) - Integration examples in multiple languages
- 🚀 [Deployment Guide](../development/deployment.md) - Production deployment

---

**Ready to integrate? Let's build something amazing! 🚀📧** 