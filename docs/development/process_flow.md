sequenceDiagram
    participant Client
    participant FastAPI
    participant JobManager
    participant StreamingCrawler
    participant EmailCrawler
    participant Website
    
    Client->>FastAPI: POST /crawl (settings)
    FastAPI->>FastAPI: Validate input
    FastAPI->>JobManager: Create job
    JobManager->>JobManager: Generate job ID
    JobManager-->>FastAPI: job_id
    FastAPI->>JobManager: Start background task
    FastAPI-->>Client: {"job_id": "uuid", "stream_url": "/stream"}
    
    par Background Crawling
        JobManager->>StreamingCrawler: Start crawl with progress
        StreamingCrawler->>EmailCrawler: Initialize crawler
        StreamingCrawler->>JobManager: Update: "initializing"
        
        StreamingCrawler->>EmailCrawler: Discover URLs
        EmailCrawler->>Website: GET / (discover links)
        Website-->>EmailCrawler: HTML content
        StreamingCrawler->>JobManager: Update: "discovering, 25 URLs found"
        
        loop For each URL
            StreamingCrawler->>EmailCrawler: Crawl page
            EmailCrawler->>Website: GET /page
            Website-->>EmailCrawler: HTML content + emails
            EmailCrawler->>EmailCrawler: Extract emails with regex
            StreamingCrawler->>JobManager: Update: "crawling, 40% complete"
        end
        
        StreamingCrawler->>JobManager: Update: "completed"
        StreamingCrawler->>JobManager: Store final results
    and Client Streaming
        Client->>FastAPI: GET /crawl/{job_id}/stream (SSE)
        FastAPI->>JobManager: Get job status
        
        loop Every 500ms while job active
            JobManager-->>FastAPI: Job progress data
            FastAPI-->>Client: data: {"progress": 40%, "status": "crawling"}
        end
        
        JobManager-->>FastAPI: Final results
        FastAPI-->>Client: data: {"status": "completed", "emails": [...]}
        FastAPI-->>Client: data: {"type": "end"}
    end