# EmailCrawler Flow Diagrams 📊

This document provides visual representations of EmailCrawler's architecture and workflows.

## System Architecture Overview

### High-Level System Architecture

The EmailCrawler system consists of multiple layers working together to provide both CLI and API interfaces for email extraction.

**Key Components:**
- **Client Layer**: Multiple interface options (CLI, Web, Mobile)
- **API Layer**: FastAPI server with streaming capabilities  
- **Business Logic**: Job management and crawling orchestration
- **Data Processing**: URL discovery and email extraction
- **Network Layer**: Async HTTP client with rate limiting
- **Storage**: Results persistence and logging

*Refer to the system architecture diagram above for visual representation.*

## API Request Flow

### Complete API Request Lifecycle

The API request flow shows how a client request flows through the system, from initial job creation to final result delivery via streaming.

**Flow Stages:**
1. **Request Validation**: Input parameters validated with Pydantic
2. **Job Creation**: Unique job ID generated and background task started
3. **Concurrent Processing**: URL discovery and crawling happen in parallel with streaming
4. **Progress Updates**: Real-time status updates streamed to client every 500ms
5. **Result Delivery**: Final email list and statistics delivered via SSE

*Refer to the API sequence diagram above for detailed interaction flow.*

## Email Extraction Process

### Detailed Crawling Workflow

The email extraction process diagram illustrates the complete workflow from URL validation to final result aggregation.

**Process Phases:**

#### 🔍 **Discovery Phase**
- URL validation and normalization
- Recursive link discovery with depth limits
- Priority-based URL sorting (contact pages first)

#### 🕷️ **Crawling Phase**  
- Concurrent page fetching with rate limiting
- HTML content parsing and text extraction
- Real-time progress tracking and updates

#### 📧 **Extraction Phase**
- Multi-pattern email regex matching
- Email validation and filtering
- Duplicate removal and result aggregation

#### 📊 **Completion Phase**
- Statistics calculation
- Result formatting and persistence
- Final delivery to client

*Refer to the email extraction flowchart above for step-by-step process details.*

## Data Flow Patterns

### Streaming Data Architecture

```
Input Settings → Validation → Job Creation → Background Processing
     ↓                                              ↓
Client Request → FastAPI → JobManager → StreamingCrawler
     ↓                          ↓              ↓
SSE Connection → Progress Updates ← Status Changes
     ↓                          ↓              ↓
Real-time UI ← Live Progress ← Email Discovery
     ↓                          ↓              ↓
Final Results ← Complete Data ← Crawl Completion
```

### Concurrent Processing Model

The system uses asyncio for concurrent operations:

1. **URL Discovery**: Parallel link extraction from multiple pages
2. **Page Crawling**: Concurrent HTTP requests with semaphore limiting  
3. **Email Extraction**: Parallel regex processing across page content
4. **Progress Streaming**: Non-blocking real-time updates to clients

## Error Handling Flows

### Graceful Failure Management

```
Error Occurrence → Classification → Logging → Recovery Action
     ↓                    ↓            ↓          ↓
Network Timeout → Retry Logic → Error Log → Continue Crawling
     ↓                    ↓            ↓          ↓  
Invalid URL → Skip Page → Warning Log → Process Next URL
     ↓                    ↓            ↓          ↓
Rate Limited → Backoff → Rate Log → Adjust Throttling
```

## Performance Optimization

### Concurrent Execution Strategy

- **Semaphore Control**: Limits concurrent requests to prevent overwhelming
- **Rate Limiting**: Throttling with configurable requests per second
- **Connection Pooling**: Reuses HTTP connections for efficiency
- **Memory Management**: Streaming results to prevent memory buildup

### URL Prioritization Logic

1. **Contact Keywords**: Pages with 'contact', 'about', 'team' prioritized
2. **Domain Relevance**: Internal links preferred over external
3. **Depth Scoring**: Shallower pages processed first
4. **Load Balancing**: Even distribution across concurrent workers

## Integration Patterns

### API Integration Workflows

```mermaid
graph LR
    A[Web App] --> B[POST /crawl]
    B --> C[Job ID]
    C --> D[SSE Stream]
    D --> E[Live Updates]
    E --> F[Email Results]
    
    G[Mobile App] --> H[HTTP Client]
    H --> I[JSON API]
    I --> J[Progress Data]
    J --> K[UI Updates]
    
    L[Automation] --> M[Batch Jobs]
    M --> N[Scheduled Crawls]
    N --> O[Result Storage]
```

This comprehensive flow documentation provides developers with a clear understanding of EmailCrawler's internal workings and integration possibilities. 