graph TB
    subgraph "Client Layer"
        CLI["🖥️ CLI Interface"]
        WEB["🌐 Web Frontend"]
        API_CLIENT["📱 API Client"]
        MOBILE["📱 Mobile App"]
    end
    
    subgraph "API Layer"
        FASTAPI["⚡ FastAPI Server"]
        ROUTES["🛣️ Route Handlers"]
        VALIDATION["✅ Input Validation"]
        SSE["📡 SSE Streaming"]
    end
    
    subgraph "Business Logic"
        JOB_MGR["🎯 Job Manager"]
        CRAWLER["🕷️ Email Crawler"]
        STREAM_CRAWLER["📊 Streaming Crawler"]
        RATE_LIMITER["⏱️ Rate Limiter"]
    end
    
    subgraph "Data Processing"
        URL_DISCOVERY["🔍 URL Discovery"]
        EMAIL_EXTRACT["📧 Email Extraction"]
        REGEX_ENGINE["🔤 Regex Engine"]
        PRIORITIZER["⭐ URL Prioritizer"]
    end
    
    subgraph "Network Layer"
        AIOHTTP["🌐 aiohttp Client"]
        SESSION_POOL["🔗 Connection Pool"]
        THROTTLE["🚦 Throttling"]
    end
    
    subgraph "Storage"
        MEMORY["💾 In-Memory Jobs"]
        JSON_OUTPUT["📄 JSON Results"]
        LOG_FILES["📝 Log Files"]
    end
    
    CLI --> CRAWLER
    WEB --> FASTAPI
    API_CLIENT --> FASTAPI
    MOBILE --> FASTAPI
    
    FASTAPI --> ROUTES
    ROUTES --> VALIDATION
    ROUTES --> JOB_MGR
    ROUTES --> SSE
    
    JOB_MGR --> STREAM_CRAWLER
    STREAM_CRAWLER --> CRAWLER
    CRAWLER --> RATE_LIMITER
    
    CRAWLER --> URL_DISCOVERY
    CRAWLER --> EMAIL_EXTRACT
    EMAIL_EXTRACT --> REGEX_ENGINE
    URL_DISCOVERY --> PRIORITIZER
    
    CRAWLER --> AIOHTTP
    AIOHTTP --> SESSION_POOL
    AIOHTTP --> THROTTLE
    
    JOB_MGR --> MEMORY
    CRAWLER --> JSON_OUTPUT
    CRAWLER --> LOG_FILES
    
    style CLI fill:#e3f2fd
    style FASTAPI fill:#f3e5f5
    style CRAWLER fill:#e8f5e8
    style AIOHTTP fill:#fff3e0