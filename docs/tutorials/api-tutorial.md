# EmailCrawler API Tutorial 🌐

Learn how to build applications with the EmailCrawler streaming API through practical examples.

## Tutorial Overview

In this tutorial, you'll learn to:
1. Start and monitor crawling jobs
2. Stream real-time progress updates  
3. Handle API responses and errors
4. Build a complete web application
5. Integrate with different programming languages

## Prerequisites

- EmailCrawler installed and API server running
- Basic knowledge of HTTP APIs and JSON
- Familiarity with async programming (helpful but not required)

## Getting Started

### 1. Start the API Server

```bash
# Start the server
python run_api.py

# Verify it's running
curl http://localhost:8035/
```

Expected response:
```json
{
  "name": "Email Crawler API",
  "version": "1.0.0",
  "description": "Fast email crawler with real-time streaming progress"
}
```

### 2. Your First API Request

Let's start a simple crawling job:

```bash
curl -X POST "http://localhost:8035/crawl" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://httpbin.org/html",
    "max_pages_per_domain": 1
  }'
```

Response:
```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "started",
  "message": "Crawling job started successfully",
  "stream_url": "/crawl/550e8400-e29b-41d4-a716-446655440000/stream"
}
```

### 3. Stream Progress Updates

Use the `stream_url` to watch real-time progress:

```bash
curl -N "http://localhost:8035/crawl/550e8400-e29b-41d4-a716-446655440000/stream"
```

Live output:
```
data: {"job_id":"550e8400...","status":"initializing","message":"Starting crawl operation","progress_percentage":0.0,"timestamp":"2024-01-15T10:30:00Z"}

data: {"job_id":"550e8400...","status":"completed","total_emails_found":0,"emails":[],"timestamp":"2024-01-15T10:30:05Z"}
```

## Building Applications

### JavaScript/Web Application

Create a complete web application with real-time progress:

```html
<!DOCTYPE html>
<html>
<head>
    <title>Email Crawler Dashboard</title>
    <style>
        body { font-family: Arial, sans-serif; max-width: 800px; margin: 0 auto; padding: 20px; }
        .progress-bar { width: 100%; height: 20px; background: #f0f0f0; border-radius: 10px; overflow: hidden; }
        .progress-fill { height: 100%; background: #4CAF50; transition: width 0.3s ease; }
        .email-list { list-style: none; padding: 0; }
        .email-item { background: #f8f9fa; margin: 5px 0; padding: 10px; border-radius: 5px; }
        .status { padding: 5px 10px; border-radius: 3px; color: white; }
        .status.initializing { background: #007bff; }
        .status.discovering { background: #ffc107; color: black; }
        .status.crawling { background: #17a2b8; }
        .status.completed { background: #28a745; }
        .status.failed { background: #dc3545; }
    </style>
</head>
<body>
    <h1>📧 Email Crawler Dashboard</h1>
    
    <div id="crawl-form">
        <h2>Start New Crawl</h2>
        <input type="url" id="url-input" placeholder="https://example.com" style="width: 300px; padding: 8px;">
        <button onclick="startCrawl()" style="padding: 8px 16px;">Start Crawling</button>
    </div>

    <div id="progress-section" style="display: none;">
        <h2>Crawl Progress</h2>
        <div id="status-badge" class="status">Initializing</div>
        <p id="progress-message">Starting crawl operation...</p>
        
        <div class="progress-bar">
            <div id="progress-fill" class="progress-fill" style="width: 0%"></div>
        </div>
        <p id="progress-text">0% complete</p>
        
        <div id="stats">
            <p>📄 URLs Discovered: <span id="urls-discovered">0</span></p>
            <p>🕷️ URLs Crawled: <span id="urls-crawled">0</span></p>
            <p>📧 Emails Found: <span id="emails-found">0</span></p>
        </div>
    </div>

    <div id="results-section" style="display: none;">
        <h2>📧 Emails Found</h2>
        <ul id="email-list" class="email-list"></ul>
    </div>

    <script>
        let eventSource = null;
        let currentJobId = null;

        async function startCrawl() {
            const url = document.getElementById('url-input').value;
            if (!url) {
                alert('Please enter a valid URL');
                return;
            }

            try {
                const response = await fetch('/crawl', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify({
                        url: url,
                        max_concurrent_requests: 10,
                        rate_limit_per_second: 5.0,
                        max_pages_per_domain: 50
                    })
                });

                if (!response.ok) {
                    const error = await response.json();
                    alert('Error: ' + (error.detail || 'Unknown error'));
                    return;
                }

                const data = await response.json();
                currentJobId = data.job_id;
                
                // Show progress section
                document.getElementById('progress-section').style.display = 'block';
                document.getElementById('results-section').style.display = 'none';
                
                // Start streaming progress
                streamProgress(currentJobId);

            } catch (error) {
                alert('Network error: ' + error.message);
            }
        }

        function streamProgress(jobId) {
            if (eventSource) {
                eventSource.close();
            }

            eventSource = new EventSource(`/crawl/${jobId}/stream`);
            
            eventSource.onmessage = function(event) {
                const data = JSON.parse(event.data);
                
                if (data.type === 'end') {
                    eventSource.close();
                    return;
                }

                updateProgress(data);
                
                if (data.status === 'completed' || data.status === 'failed') {
                    eventSource.close();
                    if (data.status === 'completed') {
                        showResults(data);
                    }
                }
            };

            eventSource.onerror = function(event) {
                console.error('EventSource failed:', event);
                eventSource.close();
            };
        }

        function updateProgress(data) {
            // Update status badge
            const statusBadge = document.getElementById('status-badge');
            statusBadge.textContent = data.status.charAt(0).toUpperCase() + data.status.slice(1);
            statusBadge.className = `status ${data.status}`;

            // Update progress message
            document.getElementById('progress-message').textContent = data.message || '';

            // Update progress bar
            const progressPercent = data.progress_percentage || 0;
            document.getElementById('progress-fill').style.width = progressPercent + '%';
            document.getElementById('progress-text').textContent = `${progressPercent.toFixed(1)}% complete`;

            // Update stats
            document.getElementById('urls-discovered').textContent = data.urls_discovered || 0;
            document.getElementById('urls-crawled').textContent = data.urls_crawled || 0;
            document.getElementById('emails-found').textContent = data.emails_found || 0;
        }

        function showResults(data) {
            if (data.emails && data.emails.length > 0) {
                const emailList = document.getElementById('email-list');
                emailList.innerHTML = '';
                
                data.emails.forEach(email => {
                    const li = document.createElement('li');
                    li.className = 'email-item';
                    li.textContent = email;
                    emailList.appendChild(li);
                });
                
                document.getElementById('results-section').style.display = 'block';
            }
        }

        // Cleanup on page unload
        window.addEventListener('beforeunload', function() {
            if (eventSource) {
                eventSource.close();
            }
        });
    </script>
</body>
</html>
```

### Python Client Application

Build a Python client to interact with the API:

```python
import asyncio
import aiohttp
import json
from typing import Optional, AsyncGenerator

class EmailCrawlerClient:
    """Async client for EmailCrawler API"""
    
    def __init__(self, base_url: str = "http://localhost:8035"):
        self.base_url = base_url
        
    async def start_crawl(self, url: str, **settings) -> dict:
        """Start a new crawling job"""
        crawl_data = {"url": url, **settings}
        
        async with aiohttp.ClientSession() as session:
            async with session.post(f"{self.base_url}/crawl", json=crawl_data) as response:
                if response.status != 200:
                    error_text = await response.text()
                    raise Exception(f"API Error {response.status}: {error_text}")
                
                return await response.json()
    
    async def stream_progress(self, job_id: str) -> AsyncGenerator[dict, None]:
        """Stream real-time progress updates"""
        async with aiohttp.ClientSession() as session:
            async with session.get(f"{self.base_url}/crawl/{job_id}/stream") as response:
                if response.status != 200:
                    raise Exception(f"Stream Error {response.status}")
                
                async for line in response.content:
                    line = line.decode('utf-8').strip()
                    if line.startswith('data: '):
                        try:
                            data = json.loads(line[6:])  # Remove 'data: ' prefix
                            if data.get('type') == 'end':
                                break
                            yield data
                        except json.JSONDecodeError:
                            continue
    
    async def get_job_result(self, job_id: str) -> dict:
        """Get final job result"""
        async with aiohttp.ClientSession() as session:
            async with session.get(f"{self.base_url}/crawl/{job_id}") as response:
                if response.status == 404:
                    raise Exception("Job not found")
                elif response.status != 200:
                    raise Exception(f"API Error {response.status}")
                
                return await response.json()
    
    async def list_jobs(self) -> dict:
        """List all jobs"""
        async with aiohttp.ClientSession() as session:
            async with session.get(f"{self.base_url}/jobs") as response:
                return await response.json()

# Example usage
async def main():
    client = EmailCrawlerClient()
    
    # Start crawl
    print("🚀 Starting crawl job...")
    job = await client.start_crawl(
        url="https://httpbin.org/html",
        max_concurrent_requests=10,
        rate_limit_per_second=3.0,
        max_pages_per_domain=20
    )
    
    job_id = job["job_id"]
    print(f"✅ Job started: {job_id}")
    
    # Stream progress
    print("📡 Streaming progress...")
    async for progress in client.stream_progress(job_id):
        status = progress.get('status', 'unknown')
        progress_pct = progress.get('progress_percentage', 0)
        emails_found = progress.get('emails_found', 0)
        
        print(f"[{status.upper()}] {progress_pct:.1f}% - {emails_found} emails found")
        
        if status in ['completed', 'failed']:
            break
    
    # Get final results
    print("📋 Getting final results...")
    result = await client.get_job_result(job_id)
    
    print(f"✅ Crawl completed!")
    print(f"📄 Pages crawled: {result['total_urls_crawled']}")
    print(f"📧 Emails found: {result['total_emails_found']}")
    
    if result['emails']:
        print("\n📧 Email addresses:")
        for email in result['emails']:
            print(f"  • {email}")

if __name__ == "__main__":
    asyncio.run(main())
```

### Node.js/Express Integration

Create a Node.js API that uses EmailCrawler as a service:

```javascript
const express = require('express');
const fetch = require('node-fetch');
const EventSource = require('eventsource');

const app = express();
app.use(express.json());

const EMAILCRAWLER_API = 'http://localhost:8035';

// Start crawl endpoint
app.post('/api/crawl', async (req, res) => {
    try {
        const response = await fetch(`${EMAILCRAWLER_API}/crawl`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(req.body)
        });
        
        if (!response.ok) {
            const error = await response.json();
            return res.status(response.status).json(error);
        }
        
        const data = await response.json();
        res.json(data);
        
    } catch (error) {
        res.status(500).json({ error: error.message });
    }
});

// Stream progress endpoint
app.get('/api/crawl/:jobId/stream', (req, res) => {
    const { jobId } = req.params;
    
    res.writeHead(200, {
        'Content-Type': 'text/event-stream',
        'Cache-Control': 'no-cache',
        'Connection': 'keep-alive',
        'Access-Control-Allow-Origin': '*'
    });
    
    const eventSource = new EventSource(`${EMAILCRAWLER_API}/crawl/${jobId}/stream`);
    
    eventSource.onmessage = (event) => {
        res.write(`data: ${event.data}\n\n`);
        
        try {
            const data = JSON.parse(event.data);
            if (data.type === 'end' || data.status === 'completed' || data.status === 'failed') {
                eventSource.close();
                res.end();
            }
        } catch (e) {
            // Continue streaming
        }
    };
    
    eventSource.onerror = (error) => {
        console.error('EventSource error:', error);
        eventSource.close();
        res.end();
    };
    
    req.on('close', () => {
        eventSource.close();
    });
});

// Get job result endpoint
app.get('/api/crawl/:jobId', async (req, res) => {
    try {
        const response = await fetch(`${EMAILCRAWLER_API}/crawl/${req.params.jobId}`);
        const data = await response.json();
        
        if (!response.ok) {
            return res.status(response.status).json(data);
        }
        
        res.json(data);
        
    } catch (error) {
        res.status(500).json({ error: error.message });
    }
});

app.listen(3000, () => {
    console.log('🚀 Node.js API proxy running on http://localhost:3000');
});
```

## Advanced Usage Patterns

### 1. Batch Processing

Process multiple URLs concurrently:

```python
async def batch_crawl(urls: list, max_concurrent: int = 5):
    """Crawl multiple URLs with limited concurrency"""
    client = EmailCrawlerClient()
    semaphore = asyncio.Semaphore(max_concurrent)
    
    async def crawl_single(url):
        async with semaphore:
            job = await client.start_crawl(url, max_pages_per_domain=10)
            job_id = job["job_id"]
            
            # Wait for completion
            async for progress in client.stream_progress(job_id):
                if progress.get('status') in ['completed', 'failed']:
                    break
            
            return await client.get_job_result(job_id)
    
    # Process all URLs
    tasks = [crawl_single(url) for url in urls]
    results = await asyncio.gather(*tasks, return_exceptions=True)
    
    return results

# Usage
urls = [
    "https://example1.com",
    "https://example2.com", 
    "https://example3.com"
]

results = await batch_crawl(urls)
```

### 2. Progress Monitoring Dashboard

Create a multi-job monitoring system:

```javascript
class CrawlMonitor {
    constructor() {
        this.activeJobs = new Map();
        this.completedJobs = [];
    }
    
    async startJob(url, settings = {}) {
        const response = await fetch('/crawl', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ url, ...settings })
        });
        
        const job = await response.json();
        this.activeJobs.set(job.job_id, {
            ...job,
            url,
            startTime: new Date(),
            progress: 0,
            status: 'started'
        });
        
        this.monitorJob(job.job_id);
        return job.job_id;
    }
    
    monitorJob(jobId) {
        const eventSource = new EventSource(`/crawl/${jobId}/stream`);
        
        eventSource.onmessage = (event) => {
            const data = JSON.parse(event.data);
            
            if (data.type === 'end') {
                eventSource.close();
                return;
            }
            
            // Update job status
            const job = this.activeJobs.get(jobId);
            if (job) {
                Object.assign(job, data);
                this.updateUI(jobId, data);
            }
            
            if (data.status === 'completed' || data.status === 'failed') {
                this.completeJob(jobId, data);
                eventSource.close();
            }
        };
    }
    
    completeJob(jobId, finalData) {
        const job = this.activeJobs.get(jobId);
        if (job) {
            job.completedAt = new Date();
            job.finalData = finalData;
            this.completedJobs.push(job);
            this.activeJobs.delete(jobId);
        }
    }
    
    updateUI(jobId, data) {
        // Update progress bars, status indicators, etc.
        const progressBar = document.getElementById(`progress-${jobId}`);
        if (progressBar) {
            progressBar.style.width = `${data.progress_percentage}%`;
        }
    }
    
    getStats() {
        return {
            active: this.activeJobs.size,
            completed: this.completedJobs.length,
            totalEmails: this.completedJobs.reduce((sum, job) => 
                sum + (job.finalData?.total_emails_found || 0), 0)
        };
    }
}

// Usage
const monitor = new CrawlMonitor();

// Start multiple jobs
const jobIds = await Promise.all([
    monitor.startJob('https://example1.com'),
    monitor.startJob('https://example2.com'),
    monitor.startJob('https://example3.com')
]);
```

### 3. Error Handling and Retry Logic

Robust error handling with automatic retries:

```python
import asyncio
import logging
from typing import Optional

class RobustCrawlerClient(EmailCrawlerClient):
    """Enhanced client with error handling and retries"""
    
    def __init__(self, base_url: str = "http://localhost:8035", max_retries: int = 3):
        super().__init__(base_url)
        self.max_retries = max_retries
        self.logger = logging.getLogger(__name__)
    
    async def start_crawl_with_retry(self, url: str, **settings) -> Optional[dict]:
        """Start crawl with automatic retry on failure"""
        for attempt in range(self.max_retries):
            try:
                return await self.start_crawl(url, **settings)
            except Exception as e:
                self.logger.warning(f"Crawl attempt {attempt + 1} failed: {e}")
                if attempt < self.max_retries - 1:
                    await asyncio.sleep(2 ** attempt)  # Exponential backoff
                else:
                    self.logger.error(f"Failed to start crawl after {self.max_retries} attempts")
                    raise
    
    async def robust_crawl(self, url: str, **settings) -> dict:
        """Complete crawl with error handling"""
        try:
            # Start job
            job = await self.start_crawl_with_retry(url, **settings)
            job_id = job["job_id"]
            
            # Monitor progress with timeout
            timeout = settings.get('timeout', 300)  # 5 minute default
            
            try:
                result = await asyncio.wait_for(
                    self._wait_for_completion(job_id),
                    timeout=timeout
                )
                return result
                
            except asyncio.TimeoutError:
                self.logger.error(f"Job {job_id} timed out after {timeout} seconds")
                raise Exception(f"Crawl timed out")
                
        except Exception as e:
            self.logger.error(f"Robust crawl failed for {url}: {e}")
            return {
                "error": str(e),
                "url": url,
                "status": "failed"
            }
    
    async def _wait_for_completion(self, job_id: str) -> dict:
        """Wait for job completion and return final result"""
        async for progress in self.stream_progress(job_id):
            status = progress.get('status')
            
            if status == 'completed':
                return await self.get_job_result(job_id)
            elif status == 'failed':
                error = progress.get('error', 'Unknown error')
                raise Exception(f"Crawl failed: {error}")
        
        raise Exception("Stream ended unexpectedly")

# Usage with error handling
client = RobustCrawlerClient()

result = await client.robust_crawl(
    "https://example.com",
    max_concurrent_requests=10,
    timeout=180  # 3 minutes
)

if "error" in result:
    print(f"❌ Crawl failed: {result['error']}")
else:
    print(f"✅ Found {result['total_emails_found']} emails")
```

## Testing Your Integration

### Unit Tests

Test your API integration:

```python
import pytest
import asyncio
from unittest.mock import AsyncMock, patch

@pytest.mark.asyncio
async def test_start_crawl():
    client = EmailCrawlerClient()
    
    with patch('aiohttp.ClientSession.post') as mock_post:
        mock_response = AsyncMock()
        mock_response.status = 200
        mock_response.json.return_value = {
            "job_id": "test-job-id",
            "status": "started"
        }
        mock_post.return_value.__aenter__.return_value = mock_response
        
        result = await client.start_crawl("https://example.com")
        
        assert result["job_id"] == "test-job-id"
        assert result["status"] == "started"

@pytest.mark.asyncio
async def test_stream_progress():
    client = EmailCrawlerClient()
    
    # Test streaming functionality
    # Implementation depends on your testing setup
    pass
```

### Integration Tests

Test against running API server:

```python
@pytest.mark.integration
@pytest.mark.asyncio
async def test_full_crawl_workflow():
    """Test complete crawl workflow"""
    client = EmailCrawlerClient()
    
    # Start crawl
    job = await client.start_crawl(
        "https://httpbin.org/html",
        max_pages_per_domain=1
    )
    
    assert "job_id" in job
    job_id = job["job_id"]
    
    # Stream progress
    progress_updates = []
    async for progress in client.stream_progress(job_id):
        progress_updates.append(progress)
        if progress.get('status') in ['completed', 'failed']:
            break
    
    # Verify progress updates
    assert len(progress_updates) > 0
    assert progress_updates[-1]['status'] in ['completed', 'failed']
    
    # Get final result
    result = await client.get_job_result(job_id)
    assert result['job_id'] == job_id
    assert 'total_urls_crawled' in result
```

## Next Steps

Now that you've learned the basics:

1. 📚 Explore the [API Reference](../api/reference.md) for detailed endpoint documentation
2. 🏗️ Check out [Architecture Overview](../architecture/overview.md) to understand the system design
3. ⚙️ Read the [Configuration Guide](../configuration.md) for performance tuning
4. 🔧 See [Development Guide](../development/guide.md) if you want to contribute

## Troubleshooting

### Common Issues

#### Connection Refused
```bash
# Make sure API server is running
python run_api.py
```

#### CORS Issues
The API includes CORS headers, but if you encounter issues:
```python
# Check if API server has CORS enabled
curl -H "Origin: http://localhost:3000" \
     -H "Access-Control-Request-Method: POST" \
     -X OPTIONS http://localhost:8035/crawl
```

#### Streaming Connection Drops
```javascript
// Add reconnection logic
eventSource.addEventListener('error', function(e) {
    if (eventSource.readyState === EventSource.CLOSED) {
        console.log('Connection closed, attempting reconnect...');
        setTimeout(() => {
            streamProgress(jobId);  // Reconnect
        }, 5000);
    }
});
```

---

**Ready to build amazing applications with EmailCrawler? Start coding! 🚀📧** 