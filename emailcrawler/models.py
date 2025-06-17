from pydantic import BaseModel, Field, validator
from typing import List, Dict, Any, Optional
import validators
from datetime import datetime
from dataclasses import dataclass


# Pydantic Models for API
class CrawlSettings(BaseModel):
    """Settings for email crawling operation"""
    url: str = Field(..., description="The website URL to crawl for emails")
    specific_pages: Optional[List[str]] = Field(None, description="Specific pages to crawl (optional)")
    max_concurrent_requests: int = Field(10, ge=1, le=50, description="Maximum concurrent requests (1-50)")
    max_pages_per_domain: int = Field(50, ge=1, le=500, description="Maximum pages to crawl per domain (1-500)")
    rate_limit_per_second: float = Field(5.0, ge=0.1, le=20.0, description="Rate limit in requests per second (0.1-20.0)")
    max_depth: int = Field(2, ge=1, le=5, description="Maximum crawl depth (1-5)")
    timeout: int = Field(30, ge=5, le=120, description="Request timeout in seconds (5-120)")
    user_agent: str = Field("EmailCrawler-API/1.0", description="Custom User-Agent string")

    @validator('url')
    def validate_url(cls, v):
        if not validators.url(v):
            raise ValueError('Invalid URL format')
        return v

    @validator('specific_pages')
    def validate_specific_pages(cls, v):
        if v:
            for page in v:
                if not validators.url(page):
                    raise ValueError(f'Invalid URL format in specific_pages: {page}')
        return v


class CrawlProgress(BaseModel):
    """Progress update for crawling operation"""
    job_id: str
    status: str  # "initializing", "discovering", "crawling", "completed", "failed"
    message: str
    progress_percentage: float
    urls_discovered: int
    urls_crawled: int
    emails_found: int
    current_url: Optional[str] = None
    timestamp: datetime
    
    
class CrawlResultModel(BaseModel):
    """Final result of crawling operation"""
    job_id: str
    status: str
    start_url: str
    total_urls_crawled: int
    total_emails_found: int
    emails: List[str]
    crawled_urls: List[str]
    failed_urls: List[Dict[str, str]]
    settings: Dict[str, Any]
    started_at: datetime
    completed_at: Optional[datetime] = None
    error: Optional[str] = None


# Job Management
@dataclass
class CrawlJob:
    """Internal job tracking"""
    job_id: str
    settings: CrawlSettings
    status: str = "pending"
    progress: float = 0.0
    urls_discovered: int = 0
    urls_crawled: int = 0
    emails_found: int = 0
    current_url: Optional[str] = None
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    started_at: datetime = None
    completed_at: Optional[datetime] = None
