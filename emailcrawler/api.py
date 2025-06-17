"""
FastAPI Email Crawler API with Streaming Response
Provides real-time progress tracking for email crawling operations
"""

import asyncio
import json
import logging
import os
import uuid
from datetime import datetime
from typing import Dict, List, Optional, Set, Any
from dataclasses import dataclass, asdict

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.responses import StreamingResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, validator
import validators
import aiohttp
from bs4 import BeautifulSoup

from .crawler import EmailCrawler, CrawlResult
from .postgres_storage import PostgreSQLJobManager, get_postgres_config
from .models import CrawlSettings, CrawlProgress, CrawlResultModel



class StreamingEmailCrawler(EmailCrawler):
    """Extended EmailCrawler with streaming capabilities"""
    
    def __init__(self, job_manager, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.job_manager = job_manager
        self.current_job_id = None
    
    def set_job_id(self, job_id: str):
        """Set the current job ID for progress tracking"""
        self.current_job_id = job_id
    
    async def _update_progress(self, status: str, message: str, **kwargs):
        """Update job progress"""
        if self.current_job_id and self.job_manager:
            await self.job_manager.update_job_progress(
                self.current_job_id, status, message, **kwargs
            )
    
    async def crawl_website_with_progress(
        self, 
        start_url: str, 
        specific_pages: Optional[List[str]] = None,
        max_depth: int = 2
    ) -> Dict[str, Any]:
        """Crawl website with progress updates"""
        
        await self._update_progress("initializing", "Starting crawl operation")
        
        start_url = self._normalize_url(start_url)
        
        if not self._is_valid_url(start_url):
            await self._update_progress("failed", "Invalid URL provided")
            return {"error": "Invalid URL provided"}
        
        all_emails = set()
        crawled_urls = set()
        failed_urls = []
        
        # Determine URLs to crawl
        await self._update_progress("discovering", "Discovering URLs to crawl")
        
        if specific_pages:
            urls_to_crawl = [self._normalize_url(url) for url in specific_pages]
        else:
            urls_to_crawl = await self._discover_urls_with_progress(start_url, max_depth)
        
        # Update discovered URLs count
        await self._update_progress(
            "discovering", 
            f"Discovered {len(urls_to_crawl)} URLs", 
            urls_discovered=len(urls_to_crawl)
        )
        
        # Limit the number of pages per domain
        if len(urls_to_crawl) > self.max_pages_per_domain:
            urls_to_crawl = self._prioritize_urls(set(urls_to_crawl))[:self.max_pages_per_domain]
            await self._update_progress(
                "discovering", 
                f"Limited to {len(urls_to_crawl)} URLs (max per domain: {self.max_pages_per_domain})",
                urls_discovered=len(urls_to_crawl)
            )
        
        await self._update_progress("crawling", f"Starting to crawl {len(urls_to_crawl)} URLs")
        
        # Create semaphore to limit concurrent requests
        semaphore = asyncio.Semaphore(self.max_concurrent_requests)
        completed_count = 0
        total_urls = len(urls_to_crawl)
        
        async def crawl_with_semaphore_and_progress(session, url: str) -> CrawlResult:
            nonlocal completed_count, total_urls
            
            async with semaphore:
                # Update current URL being processed
                await self._update_progress(
                    "crawling", 
                    f"Crawling: {url}",
                    current_url=url
                )
                
                result = await self._fetch_page(session, url)
                
                completed_count += 1
                progress = (completed_count / total_urls) * 100
                
                # Update progress with detailed info
                await self._update_progress(
                    "crawling",
                    f"Crawled {completed_count}/{total_urls} URLs",
                    progress_percentage=progress,
                    urls_crawled=completed_count,
                    emails_found=len(all_emails) + len(result.emails if result.emails else [])
                )
                
                return result
        
        # Crawl all URLs concurrently
        async with aiohttp.ClientSession(**self.session_config) as session:
            tasks = [crawl_with_semaphore_and_progress(session, url) for url in urls_to_crawl]
            results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Process results
        for result in results:
            if isinstance(result, Exception):
                self.logger.error(f"Task failed with exception: {result}")
                continue
            
            if hasattr(result, 'url'):  # CrawlResult object
                crawled_urls.add(result.url)
                if result.emails:
                    all_emails.update(result.emails)
                
                if result.error:
                    failed_urls.append({"url": result.url, "error": result.error})
        
        # Final progress update
        await self._update_progress(
            "completed",
            f"Crawl completed! Found {len(all_emails)} emails from {len(crawled_urls)} pages",
            progress_percentage=100.0,
            urls_crawled=len(crawled_urls),
            emails_found=len(all_emails)
        )
        
        # Organize results
        crawl_summary = {
            "start_url": start_url,
            "total_urls_crawled": len(crawled_urls),
            "total_emails_found": len(all_emails),
            "emails": sorted(list(all_emails)),
            "crawled_urls": sorted(list(crawled_urls)),
            "failed_urls": failed_urls,
            "settings": {
                "max_concurrent_requests": self.max_concurrent_requests,
                "rate_limit_per_second": self.rate_limit_per_second,
                "max_pages_per_domain": self.max_pages_per_domain,
                "max_depth": max_depth
            }
        }
        
        return crawl_summary
    
    async def _discover_urls_with_progress(self, start_url: str, max_depth: int) -> List[str]:
        """Discover URLs with progress updates"""
        discovered_urls = {start_url}
        urls_to_crawl = [start_url]
        
        async with aiohttp.ClientSession(**self.session_config) as session:
            for depth in range(max_depth):
                if not urls_to_crawl:
                    break
                
                await self._update_progress(
                    "discovering",
                    f"Discovering URLs at depth {depth + 1}/{max_depth}",
                    urls_discovered=len(discovered_urls)
                )
                
                current_urls = urls_to_crawl.copy()
                urls_to_crawl = []
                
                # Rest of the discovery logic remains the same
                semaphore = asyncio.Semaphore(self.max_concurrent_requests)
                
                async def fetch_links(url: str) -> Set[str]:
                    async with semaphore:
                        try:
                            async with self.throttler:
                                async with session.get(url) as response:
                                    if response.status == 200:
                                        content = await response.text()
                                        soup = BeautifulSoup(content, 'lxml')
                                        return self._extract_links_from_soup(soup, url)
                        except Exception as e:
                            self.logger.warning(f"Failed to fetch links from {url}: {e}")
                    return set()
                
                tasks = [fetch_links(url) for url in current_urls]
                results = await asyncio.gather(*tasks, return_exceptions=True)
                
                for result in results:
                    if isinstance(result, set):
                        for url in result:
                            if url not in discovered_urls and len(discovered_urls) < self.max_pages_per_domain:
                                discovered_urls.add(url)
                                urls_to_crawl.append(url)
        
        return list(discovered_urls)


def create_job_manager():
    """Create appropriate job manager based on configuration"""
    logging.info("Using PostgreSQL storage")
    return PostgreSQLJobManager(**get_postgres_config())


# FastAPI Application
app = FastAPI(
    title="Email Crawler API",
    description="Fast and optimized email crawler with real-time streaming progress",
    version="1.0.0"
)

# Enable CORS for frontend
from fastapi.middleware.cors import CORSMiddleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify your domains
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global job manager (async initialization required)
job_manager = None

@app.on_event("startup")
async def startup_event():
    """Initialize job manager on startup"""
    global job_manager
    job_manager = create_job_manager()
    await job_manager.initialize()

@app.on_event("shutdown")
async def shutdown_event():
    """Clean up on shutdown"""
    global job_manager
    if job_manager:
        await job_manager.close()


@app.post("/crawl", response_model=Dict[str, str])
async def start_crawl(settings: CrawlSettings, background_tasks: BackgroundTasks):
    """Start a new email crawling job"""
    
    if not job_manager:
        raise HTTPException(status_code=503, detail="Service not ready")
    
    # Create new job
    job_id = await job_manager.create_job(settings)
    
    # Start crawling in background
    background_tasks.add_task(run_crawl_job, job_id, settings)
    
    return {
        "job_id": job_id,
        "status": "started",
        "message": "Crawling job started successfully",
        "stream_url": f"/crawl/{job_id}/stream"
    }


async def run_crawl_job(job_id: str, settings: CrawlSettings):
    """Run the actual crawling job"""
    try:
        # Create crawler with streaming capabilities
        crawler = StreamingEmailCrawler(
            job_manager=job_manager,
            max_concurrent_requests=settings.max_concurrent_requests,
            max_pages_per_domain=settings.max_pages_per_domain,
            rate_limit_per_second=settings.rate_limit_per_second,
            timeout=settings.timeout,
            user_agent=settings.user_agent
        )
        
        crawler.set_job_id(job_id)
        
        # Start crawling
        result = await crawler.crawl_website_with_progress(
            start_url=settings.url,
            specific_pages=settings.specific_pages,
            max_depth=settings.max_depth
        )
        
        # Store result
        await job_manager.set_job_result(job_id, result)
        
    except Exception as e:
        logging.error(f"Crawl job {job_id} failed: {e}")
        await job_manager.set_job_error(job_id, str(e))


@app.get("/crawl/{job_id}/stream")
async def stream_crawl_progress(job_id: str):
    """Stream real-time progress updates for a crawling job"""
    
    if not job_manager:
        raise HTTPException(status_code=503, detail="Service not ready")
    
    job = await job_manager.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    async def generate_progress_stream():
        """Generate Server-Sent Events stream"""
        
        try:
            # Send initial status
            progress_update = CrawlProgress(
                job_id=job_id,
                status=job.status,
                message="Job found, streaming progress...",
                progress_percentage=job.progress,
                urls_discovered=job.urls_discovered,
                urls_crawled=job.urls_crawled,
                emails_found=job.emails_found,
                current_url=job.current_url,
                timestamp=datetime.now()
            )
            
            yield f"data: {progress_update.model_dump_json()}\n\n"
            
            # Stream progress updates
            last_progress = job.progress
            last_status = job.status
            max_iterations = 600  # Max 5 minutes (600 * 0.5 seconds)
            iteration_count = 0
            
            while iteration_count < max_iterations:
                await asyncio.sleep(0.5)  # Check every 500ms
                iteration_count += 1
                
                try:
                    # Refresh job status from database
                    current_job = await job_manager.get_job(job_id)
                    if not current_job:
                        yield f"data: {{\"type\": \"error\", \"message\": \"Job not found\"}}\n\n"
                        break
                    
                    # Check if job is finished
                    if current_job.status in ["completed", "failed"]:
                        # Send final progress update
                        progress_update = CrawlProgress(
                            job_id=job_id,
                            status=current_job.status,
                            message=f"Job {current_job.status}",
                            progress_percentage=current_job.progress,
                            urls_discovered=current_job.urls_discovered,
                            urls_crawled=current_job.urls_crawled,
                            emails_found=current_job.emails_found,
                            current_url=current_job.current_url,
                            timestamp=datetime.now()
                        )
                        
                        yield f"data: {progress_update.model_dump_json()}\n\n"
                        
                        # Send final result if completed
                        if current_job.status == "completed" and current_job.result:
                            try:
                                final_result = CrawlResultModel(
                                    job_id=job_id,
                                    status="completed",
                                    start_url=current_job.result["start_url"],
                                    total_urls_crawled=current_job.result["total_urls_crawled"],
                                    total_emails_found=current_job.result["total_emails_found"],
                                    emails=current_job.result["emails"],
                                    crawled_urls=current_job.result["crawled_urls"],
                                    failed_urls=current_job.result["failed_urls"],
                                    settings=current_job.result["settings"],
                                    started_at=current_job.started_at,
                                    completed_at=current_job.completed_at
                                )
                                
                                yield f"data: {final_result.model_dump_json()}\n\n"
                            except Exception as e:
                                logging.error(f"Error creating final result: {e}")
                                yield f"data: {{\"type\": \"error\", \"message\": \"Error formatting final result\"}}\n\n"
                        
                        elif current_job.status == "failed":
                            try:
                                error_result = CrawlResultModel(
                                    job_id=job_id,
                                    status="failed",
                                    start_url=current_job.settings.url,
                                    total_urls_crawled=0,
                                    total_emails_found=0,
                                    emails=[],
                                    crawled_urls=[],
                                    failed_urls=[],
                                    settings={},
                                    started_at=current_job.started_at,
                                    completed_at=current_job.completed_at,
                                    error=current_job.error
                                )
                                
                                yield f"data: {error_result.model_dump_json()}\n\n"
                            except Exception as e:
                                logging.error(f"Error creating error result: {e}")
                                yield f"data: {{\"type\": \"error\", \"message\": \"Job failed\"}}\n\n"
                        
                        break
                    
                    # Check if progress changed
                    if current_job.progress != last_progress or current_job.status != last_status:
                        progress_update = CrawlProgress(
                            job_id=job_id,
                            status=current_job.status,
                            message=f"Progress: {current_job.progress:.1f}%",
                            progress_percentage=current_job.progress,
                            urls_discovered=current_job.urls_discovered,
                            urls_crawled=current_job.urls_crawled,
                            emails_found=current_job.emails_found,
                            current_url=current_job.current_url,
                            timestamp=datetime.now()
                        )
                        
                        yield f"data: {progress_update.model_dump_json()}\n\n"
                        
                        last_progress = current_job.progress
                        last_status = current_job.status
                    
                except Exception as e:
                    logging.error(f"Error in streaming loop: {e}")
                    yield f"data: {{\"type\": \"error\", \"message\": \"Error updating progress\"}}\n\n"
                    break
            
            # Signal end of stream
            yield f"data: {{\"type\": \"end\"}}\n\n"
            
        except Exception as e:
            logging.error(f"Error in progress stream: {e}")
            yield f"data: {{\"type\": \"error\", \"message\": \"Stream error: {str(e)}\"}}\n\n"
    
    return StreamingResponse(
        generate_progress_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Headers": "Cache-Control"
        }
    )


@app.get("/crawl/{job_id}", response_model=CrawlResultModel)
async def get_crawl_result(job_id: str):
    """Get the final result of a crawling job"""
    
    if not job_manager:
        raise HTTPException(status_code=503, detail="Service not ready")
    
    job = await job_manager.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    if job.status == "completed" and job.result:
        return CrawlResultModel(
            job_id=job_id,
            status="completed",
            start_url=job.result["start_url"],
            total_urls_crawled=job.result["total_urls_crawled"],
            total_emails_found=job.result["total_emails_found"],
            emails=job.result["emails"],
            crawled_urls=job.result["crawled_urls"],
            failed_urls=job.result["failed_urls"],
            settings=job.result["settings"],
            started_at=job.started_at,
            completed_at=job.completed_at
        )
    elif job.status == "failed":
        return CrawlResultModel(
            job_id=job_id,
            status="failed",
            start_url=job.settings.url,
            total_urls_crawled=0,
            total_emails_found=0,
            emails=[],
            crawled_urls=[],
            failed_urls=[],
            settings={},
            started_at=job.started_at,
            completed_at=job.completed_at,
            error=job.error
        )
    else:
        return CrawlResultModel(
            job_id=job_id,
            status=job.status,
            start_url=job.settings.url,
            total_urls_crawled=job.urls_crawled,
            total_emails_found=job.emails_found,
            emails=[],
            crawled_urls=[],
            failed_urls=[],
            settings={},
            started_at=job.started_at
        )


@app.get("/jobs")
async def list_jobs(limit: int = 50, offset: int = 0):
    """List all crawling jobs with pagination"""
    
    if not job_manager:
        raise HTTPException(status_code=503, detail="Service not ready")
    
    jobs = await job_manager.list_jobs(limit=limit, offset=offset)
    
    return {
        "jobs": jobs,
        "total_count": len(jobs),
        "limit": limit,
        "offset": offset
    }


@app.get("/")
async def root():
    """API information"""
    return {
        "name": "Email Crawler API",
        "version": "1.0.0",
        "description": "Fast email crawler with real-time streaming progress",
        "endpoints": {
            "POST /crawl": "Start a new crawling job",
            "GET /crawl/{job_id}/stream": "Stream real-time progress (SSE)",
            "GET /crawl/{job_id}": "Get job result",
            "GET /jobs": "List all jobs",
            "GET /ui": "Web interface",
            "GET /health": "Health check"
        }
    }


@app.get("/ui")
async def get_frontend():
    """Serve the web frontend"""
    import os
    frontend_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "client_example.html")
    if os.path.exists(frontend_path):
        return FileResponse(frontend_path, media_type="text/html")
    else:
        raise HTTPException(status_code=404, detail="Frontend not found")


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    
    if not job_manager:
        return {
            "status": "starting",
            "timestamp": datetime.now().isoformat(),
            "message": "Service initializing"
        }
    
    try:
        stats = await job_manager.get_stats()
        return {
            "status": "healthy",
            "timestamp": datetime.now().isoformat(),
            "stats": stats
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "timestamp": datetime.now().isoformat(),
            "error": str(e)
        }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8035, log_level="info") 