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
  "rate_limit_per_second": 5.0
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

### GET /crawl/{job_id}/stream

Stream real-time progress updates using Server-Sent Events (SSE).

**Request:**
```http
GET /crawl/{job_id}/stream
Accept: text/event-stream
```

**Response (200 OK):**
```
Content-Type: text/event-stream

data: {"job_id":"...","status":"initializing","progress_percentage":0.0,"timestamp":"2024-01-15T10:30:00Z"}

data: {"job_id":"...","status":"crawling","progress_percentage":40.0,"emails_found":5,"timestamp":"2024-01-15T10:30:15Z"}

data: {"job_id":"...","status":"completed","total_emails_found":12,"emails":["info@example.com"],"timestamp":"2024-01-15T10:31:00Z"}
```

### GET /crawl/{job_id}

Get the final result of a crawling job.

**Response (200 OK):**
```json
{
  "job_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
  "status": "completed",
  "start_url": "https://example.com",
  "total_urls_crawled": 25,
  "total_emails_found": 12,
  "emails": ["info@example.com", "contact@example.com"],
  "crawled_urls": ["https://example.com", "https://example.com/contact"],
  "settings": {"max_concurrent_requests": 10}
}
```

### GET /jobs

List all crawling jobs with their current status.

**Response (200 OK):**
```json
{
  "jobs": [
    {
      "job_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
      "status": "completed",
      "url": "https://example.com",
      "progress": 100.0
    }
  ]
}
```

### GET /

Get API information and available endpoints.

**Response (200 OK):**
```json
{
  "name": "Email Crawler API",
  "version": "1.0.0",
  "description": "Fast email crawler with real-time streaming progress"
}
```

## Status Codes

| Code | Description |
|------|-------------|
| `200` | Success |
| `404` | Job not found |
| `422` | Validation error |
| `500` | Internal server error |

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

### 2. Error Handling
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

---

**Ready to integrate? Check out our [API Examples](examples.md) for practical implementation guides! 🚀** 