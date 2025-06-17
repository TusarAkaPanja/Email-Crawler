# EmailCrawler API Reference 📚

Complete technical reference for the EmailCrawler FastAPI endpoints.

## Base Information

- **Base URL**: `http://localhost:8035` (development)
- **API Version**: `1.0.0`
- **Content Type**: `application/json`
- **Authentication**: None (currently)

## Data Models

### CrawlSettings

Request model for starting a crawl job.

```typescript
interface CrawlSettings {
  url: string;                          // Website URL to crawl (required)
  specific_pages?: string[];            // Specific pages to crawl (optional)
  max_concurrent_requests?: number;     // Concurrent requests (1-50, default: 10)
  max_pages_per_domain?: number;        // Max pages per domain (1-500, default: 50)
  rate_limit_per_second?: number;       // Rate limit req/sec (0.1-20.0, default: 5.0)
  max_depth?: number;                   // Max crawl depth (1-5, default: 2)
  timeout?: number;                     // Request timeout seconds (5-120, default: 30)
  user_agent?: string;                  // Custom User-Agent (default: "EmailCrawler-API/1.0")
}
```

### CrawlProgress

Real-time progress update model (SSE).

```typescript
interface CrawlProgress {
  job_id: string;                       // Unique job identifier
  status: string;                       // Job status: "initializing" | "discovering" | "crawling" | "completed" | "failed"
  message: string;                      // Human-readable status message
  progress_percentage: number;          // Progress 0-100%
  urls_discovered: number;              // Total URLs found
  urls_crawled: number;                 // URLs processed so far
  emails_found: number;                 // Emails discovered so far
  current_url?: string;                 // Currently processing URL
  timestamp: string;                    // ISO 8601 timestamp
}
```

### CrawlResult

Final crawl result model.

```typescript
interface CrawlResult {
  job_id: string;                       // Unique job identifier
  status: string;                       // Final status: "completed" | "failed"
  start_url: string;                    // Original crawl URL
  total_urls_crawled: number;           // Total pages processed
  total_emails_found: number;           // Total unique emails found
  emails: string[];                     // Array of discovered emails
  crawled_urls: string[];               // Array of successfully crawled URLs
  failed_urls: FailedUrl[];             // Array of failed URLs with errors
  settings: object;                     // Original crawl settings
  started_at: string;                   // Job start timestamp (ISO 8601)
  completed_at?: string;                // Job completion timestamp (ISO 8601)
  error?: string;                       // Error message if failed
}
```

### FailedUrl

Failed URL information.

```typescript
interface FailedUrl {
  url: string;                          // The URL that failed
  error: string;                        // Error description
}
```

## API Endpoints

### POST /crawl

Start a new email crawling job.

**Request:**
```http
POST /crawl
Content-Type: application/json

{
  "url": "https://example.com",
  "max_concurrent_requests": 10,
  "rate_limit_per_second": 5.0,
  "max_pages_per_domain": 50,
  "max_depth": 2,
  "timeout": 30,
  "user_agent": "EmailCrawler-API/1.0"
}
```

**Response (200 OK):**
```json
{
  "job_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
  "status": "started",
  "message": "Crawling job started successfully",
  "stream_url": "/crawl/a1b2c3d4-e5f6-7890-abcd-ef1234567890/stream"
}
```

**Response (422 Validation Error):**
```json
{
  "detail": [
    {
      "loc": ["body", "url"],
      "msg": "Invalid URL format",
      "type": "value_error"
    }
  ]
}
```

**cURL Example:**
```bash
curl -X POST "http://localhost:8035/crawl" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://example.com",
    "max_concurrent_requests": 15,
    "rate_limit_per_second": 3.0
  }'
```

### GET /crawl/{job_id}/stream

Stream real-time progress updates using Server-Sent Events (SSE).

**Request:**
```http
GET /crawl/a1b2c3d4-e5f6-7890-abcd-ef1234567890/stream
Accept: text/event-stream
```

**Response (200 OK):**
```
Content-Type: text/event-stream
Cache-Control: no-cache
Connection: keep-alive

data: {"job_id":"a1b2c3d4...","status":"initializing","message":"Starting crawl operation","progress_percentage":0.0,"urls_discovered":0,"urls_crawled":0,"emails_found":0,"timestamp":"2024-01-15T10:30:00Z"}

data: {"job_id":"a1b2c3d4...","status":"discovering","message":"Discovered 25 URLs","progress_percentage":0.0,"urls_discovered":25,"urls_crawled":0,"emails_found":0,"timestamp":"2024-01-15T10:30:05Z"}

data: {"job_id":"a1b2c3d4...","status":"crawling","message":"Crawled 10/25 URLs","progress_percentage":40.0,"urls_discovered":25,"urls_crawled":10,"emails_found":5,"current_url":"https://example.com/contact","timestamp":"2024-01-15T10:30:15Z"}

data: {"job_id":"a1b2c3d4...","status":"completed","start_url":"https://example.com","total_urls_crawled":25,"total_emails_found":12,"emails":["info@example.com","contact@example.com"],"crawled_urls":["https://example.com","https://example.com/contact"],"failed_urls":[],"settings":{"max_concurrent_requests":10},"started_at":"2024-01-15T10:30:00Z","completed_at":"2024-01-15T10:31:00Z"}

data: {"type": "end"}
```

**Response (404 Not Found):**
```json
{
  "detail": "Job not found"
}
```

**cURL Example:**
```bash
curl -N "http://localhost:8035/crawl/a1b2c3d4-e5f6-7890-abcd-ef1234567890/stream"
```

### GET /crawl/{job_id}

Get the final result of a crawling job.

**Request:**
```http
GET /crawl/a1b2c3d4-e5f6-7890-abcd-ef1234567890
```

**Response (200 OK):**
```json
{
  "job_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
  "status": "completed",
  "start_url": "https://example.com",
  "total_urls_crawled": 25,
  "total_emails_found": 12,
  "emails": [
    "info@example.com",
    "contact@example.com",
    "support@example.com",
    "hello@example.com",
    "career@example.com",
    "sales@example.com"
  ],
  "crawled_urls": [
    "https://example.com",
    "https://example.com/contact",
    "https://example.com/about",
    "https://example.com/team"
  ],
  "failed_urls": [
    {
      "url": "https://example.com/broken-link",
      "error": "HTTP 404"
    }
  ],
  "settings": {
    "max_concurrent_requests": 10,
    "rate_limit_per_second": 5.0,
    "max_pages_per_domain": 50,
    "max_depth": 2
  },
  "started_at": "2024-01-15T10:30:00Z",
  "completed_at": "2024-01-15T10:31:00Z"
}
```

**Response (404 Not Found):**
```json
{
  "detail": "Job not found"
}
```

**cURL Example:**
```bash
curl "http://localhost:8035/crawl/a1b2c3d4-e5f6-7890-abcd-ef1234567890"
```

### GET /jobs

List all crawling jobs with their current status.

**Request:**
```http
GET /jobs
```

**Response (200 OK):**
```json
{
  "jobs": [
    {
      "job_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
      "status": "completed",
      "url": "https://example.com",
      "progress": 100.0,
      "started_at": "2024-01-15T10:30:00Z",
      "completed_at": "2024-01-15T10:31:00Z"
    },
    {
      "job_id": "b2c3d4e5-f6g7-8901-bcde-f23456789012",
      "status": "crawling",
      "url": "https://another-site.com",
      "progress": 65.0,
      "started_at": "2024-01-15T10:35:00Z",
      "completed_at": null
    }
  ]
}
```

**cURL Example:**
```bash
curl "http://localhost:8035/jobs"
```

### GET /

Get API information and available endpoints.

**Request:**
```http
GET /
```

**Response (200 OK):**
```json
{
  "name": "Email Crawler API",
  "version": "1.0.0",
  "description": "Fast email crawler with real-time streaming progress",
  "endpoints": {
    "POST /crawl": "Start a new crawling job",
    "GET /crawl/{job_id}/stream": "Stream real-time progress (SSE)",
    "GET /crawl/{job_id}": "Get job result",
    "GET /jobs": "List all jobs"
  }
}
```

## Status Codes

| Code | Description |
|------|-------------|
| `200` | Success |
| `404` | Job not found |
| `422` | Validation error |
| `500` | Internal server error |

## Job Status Values

| Status | Description |
|--------|-------------|
| `pending` | Job created but not started |
| `initializing` | Setting up crawler |
| `discovering` | Finding URLs to crawl |
| `crawling` | Actively crawling pages |
| `completed` | Successfully finished |
| `failed` | Job failed with error |

## Rate Limiting & Throttling

The API implements built-in rate limiting at the crawler level:

- **Concurrent Requests**: Configurable limit (1-50, default: 10)
- **Rate Limiting**: Requests per second (0.1-20.0, default: 5.0)
- **Timeout Protection**: Request timeout (5-120 seconds, default: 30)
- **Memory Management**: Efficient streaming to prevent memory issues

## Error Handling

### Validation Errors

Input validation follows FastAPI standards with detailed error messages:

```json
{
  "detail": [
    {
      "loc": ["body", "max_concurrent_requests"],
      "msg": "ensure this value is greater than or equal to 1",
      "type": "value_error.number.not_ge",
      "ctx": {"limit_value": 1}
    }
  ]
}
```

### Runtime Errors

Runtime errors are captured and returned with context:

```json
{
  "detail": "Failed to resolve domain: example-invalid-domain.com"
}
```

## Best Practices

### 1. Progress Monitoring
Always use the streaming endpoint for real-time progress:

```javascript
const eventSource = new EventSource('/crawl/job-id/stream');
eventSource.onmessage = (event) => {
    const data = JSON.parse(event.data);
    updateProgressBar(data.progress_percentage);
};
```

### 2. Reasonable Rate Limits
Start with conservative settings and increase gradually:

```json
{
  "max_concurrent_requests": 5,
  "rate_limit_per_second": 2.0,
  "max_pages_per_domain": 20
}
```

### 3. Error Handling
Always handle both validation and runtime errors:

```javascript
try {
    const response = await fetch('/crawl', {
        method: 'POST',
        body: JSON.stringify(settings)
    });
    
    if (!response.ok) {
        const error = await response.json();
        console.error('API Error:', error.detail);
    }
} catch (error) {
    console.error('Network Error:', error);
}
```

### 4. Resource Management
Close SSE connections when finished:

```javascript
eventSource.addEventListener('message', (event) => {
    const data = JSON.parse(event.data);
    if (data.type === 'end' || data.status === 'completed') {
        eventSource.close();
    }
});
```

## SDKs and Examples

- [JavaScript/Node.js Examples](examples.md#javascript)
- [Python Client Examples](examples.md#python)
- [cURL Examples](examples.md#curl)
- [Postman Collection](examples.md#postman)

---

**Ready to integrate? Check out our [API Examples](examples.md) for practical implementation guides! 🚀** 