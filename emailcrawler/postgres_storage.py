"""
PostgreSQL storage for EmailCrawler API jobs
Provides async PostgreSQL support with connection pooling and advanced features
"""

import asyncio
import asyncpg
import json
import logging
import os
from datetime import datetime, timezone
from typing import Dict, List, Optional, Any, Union
from dataclasses import asdict
import uuid
from dotenv import load_dotenv

load_dotenv()

from .models import CrawlJob, CrawlSettings


class PostgreSQLJobStorage:
    """Async PostgreSQL storage for crawl jobs with connection pooling"""
    
    def __init__(
        self, 
        connection_url: Optional[str] = None,
        host: str = os.getenv("POSTGRES_HOST", "localhost"),
        port: int = int(os.getenv("POSTGRES_PORT", "5432")),
        database: str = os.getenv("POSTGRES_DB", "emailcrawler"),
        username: str = os.getenv("POSTGRES_USER", "postgres"),
        password: str = os.getenv("POSTGRES_PASSWORD", "password"),
        min_connections: int = 5,
        max_connections: int = 20
    ):
        """
        Initialize PostgreSQL storage
        
        Args:
            connection_url: Full PostgreSQL URL (e.g., postgresql://user:pass@host:port/db)
            host: Database host
            port: Database port
            database: Database name
            username: Database username
            password: Database password
            min_connections: Minimum connections in pool
            max_connections: Maximum connections in pool
        """
        self.logger = logging.getLogger(__name__)
        
        # Use connection URL if provided, otherwise build from components
        if connection_url:
            self.connection_url = connection_url
        else:
            # Try environment variables first
            self.connection_url = (
                os.getenv("DATABASE_URL") or
                os.getenv("POSTGRES_URL") or
                f"postgresql://{username}:{password}@{host}:{port}/{database}"
            )
        
        self.min_connections = min_connections
        self.max_connections = max_connections
        self.pool: Optional[asyncpg.Pool] = None
        self._initialized = False
    
    async def initialize(self):
        """Initialize connection pool and create tables"""
        try:
            self.logger.info(f"Connecting to PostgreSQL: {self._masked_url()}")
            
            # Create connection pool
            self.pool = await asyncpg.create_pool(
                self.connection_url,
                min_size=self.min_connections,
                max_size=self.max_connections,
                server_settings={
                    'jit': 'off'  # Disable JIT for better performance on small queries
                }
            )
            
            # Create tables
            await self._create_tables()
            
            self._initialized = True
            self.logger.info("PostgreSQL storage initialized successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to initialize PostgreSQL storage: {e}")
            raise
    
    def _masked_url(self) -> str:
        """Return connection URL with masked password for logging"""
        if "://" in self.connection_url:
            parts = self.connection_url.split("://")
            if "@" in parts[1]:
                auth, host = parts[1].split("@", 1)
                if ":" in auth:
                    user, _ = auth.split(":", 1)
                    return f"{parts[0]}://{user}:***@{host}"
        return self.connection_url
    
    async def _create_tables(self):
        """Create database tables if they don't exist"""
        # Enable pg_trgm extension for trigram searches (optional)
        enable_extensions = """
        CREATE EXTENSION IF NOT EXISTS pg_trgm;
        """
        
        create_jobs_table = """
        CREATE TABLE IF NOT EXISTS crawl_jobs (
            job_id UUID PRIMARY KEY,
            settings JSONB NOT NULL,
            status VARCHAR(50) NOT NULL DEFAULT 'pending',
            progress DECIMAL(5,2) DEFAULT 0.0,
            urls_discovered INTEGER DEFAULT 0,
            urls_crawled INTEGER DEFAULT 0,
            emails_found INTEGER DEFAULT 0,
            current_url TEXT,
            result JSONB,
            error TEXT,
            started_at TIMESTAMPTZ,
            completed_at TIMESTAMPTZ,
            created_at TIMESTAMPTZ DEFAULT NOW(),
            updated_at TIMESTAMPTZ DEFAULT NOW()
        );
        """
        
        create_indexes = [
            "CREATE INDEX IF NOT EXISTS idx_crawl_jobs_status ON crawl_jobs(status);",
            "CREATE INDEX IF NOT EXISTS idx_crawl_jobs_created_at ON crawl_jobs(created_at);",
            "CREATE INDEX IF NOT EXISTS idx_crawl_jobs_started_at ON crawl_jobs(started_at);",
            "CREATE INDEX IF NOT EXISTS idx_crawl_jobs_url ON crawl_jobs USING BTREE ((settings->>'url'));",
            "CREATE INDEX IF NOT EXISTS idx_crawl_jobs_emails_found ON crawl_jobs(emails_found) WHERE status = 'completed';"
        ]
        
        # Create trigger for updated_at
        create_trigger = """
        CREATE OR REPLACE FUNCTION update_updated_at_column()
        RETURNS TRIGGER AS $$
        BEGIN
            NEW.updated_at = NOW();
            RETURN NEW;
        END;
        $$ language 'plpgsql';
        
        DROP TRIGGER IF EXISTS update_crawl_jobs_updated_at ON crawl_jobs;
        CREATE TRIGGER update_crawl_jobs_updated_at
            BEFORE UPDATE ON crawl_jobs
            FOR EACH ROW
            EXECUTE FUNCTION update_updated_at_column();
        """
        
        async with self.pool.acquire() as conn:
            # Try to enable extensions (may fail if user doesn't have permissions)
            try:
                await conn.execute(enable_extensions)
                self.logger.info("PostgreSQL extensions enabled")
            except Exception as e:
                self.logger.warning(f"Could not enable PostgreSQL extensions: {e}")
            
            await conn.execute(create_jobs_table)
            
            for index_sql in create_indexes:
                try:
                    await conn.execute(index_sql)
                except Exception as e:
                    self.logger.warning(f"Could not create index: {index_sql} - {e}")
            
            await conn.execute(create_trigger)
            
            self.logger.info("Database tables and indexes created/verified")
    
    async def save_job(self, job: CrawlJob) -> bool:
        """Save or update a job in PostgreSQL"""
        if not self._initialized:
            await self.initialize()
        
        try:
            async with self.pool.acquire() as conn:
                # Convert settings to dict for JSON storage
                settings_dict = (
                    job.settings.model_dump() 
                    if hasattr(job.settings, 'model_dump') 
                    else asdict(job.settings)
                )
                
                await conn.execute("""
                    INSERT INTO crawl_jobs (
                        job_id, settings, status, progress, urls_discovered,
                        urls_crawled, emails_found, current_url, result,
                        error, started_at, completed_at
                    ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12)
                    ON CONFLICT (job_id) DO UPDATE SET
                        status = EXCLUDED.status,
                        progress = EXCLUDED.progress,
                        urls_discovered = EXCLUDED.urls_discovered,
                        urls_crawled = EXCLUDED.urls_crawled,
                        emails_found = EXCLUDED.emails_found,
                        current_url = EXCLUDED.current_url,
                        result = EXCLUDED.result,
                        error = EXCLUDED.error,
                        completed_at = EXCLUDED.completed_at,
                        updated_at = NOW()
                """, 
                    uuid.UUID(job.job_id),
                    json.dumps(settings_dict),
                    job.status,
                    float(job.progress),
                    job.urls_discovered,
                    job.urls_crawled,
                    job.emails_found,
                    job.current_url,
                    json.dumps(job.result) if job.result else None,
                    job.error,
                    job.started_at,
                    job.completed_at
                )
                
                return True
                
        except Exception as e:
            self.logger.error(f"Failed to save job {job.job_id}: {e}")
            return False
    
    async def load_job(self, job_id: str) -> Optional[CrawlJob]:
        """Load a job from PostgreSQL"""
        if not self._initialized:
            await self.initialize()
        
        try:
            async with self.pool.acquire() as conn:
                row = await conn.fetchrow(
                    "SELECT * FROM crawl_jobs WHERE job_id = $1",
                    uuid.UUID(job_id)
                )
                
                if not row:
                    return None
                
                return self._row_to_job(row)
                
        except Exception as e:
            self.logger.error(f"Failed to load job {job_id}: {e}")
            return None
    
    async def load_jobs(
        self, 
        limit: int = 100, 
        offset: int = 0,
        status_filter: Optional[str] = None,
        url_filter: Optional[str] = None
    ) -> List[CrawlJob]:
        """Load jobs with pagination and filtering"""
        if not self._initialized:
            await self.initialize()
        
        try:
            query = "SELECT * FROM crawl_jobs"
            params = []
            conditions = []
            param_count = 0
            
            if status_filter:
                param_count += 1
                conditions.append(f"status = ${param_count}")
                params.append(status_filter)
            
            if url_filter:
                param_count += 1
                conditions.append(f"settings->>'url' ILIKE ${param_count}")
                params.append(f"%{url_filter}%")
            
            if conditions:
                query += " WHERE " + " AND ".join(conditions)
            
            query += f" ORDER BY created_at DESC LIMIT ${param_count + 1} OFFSET ${param_count + 2}"
            params.extend([limit, offset])
            
            async with self.pool.acquire() as conn:
                rows = await conn.fetch(query, *params)
                return [self._row_to_job(row) for row in rows]
                
        except Exception as e:
            self.logger.error(f"Failed to load jobs: {e}")
            return []
    
    async def get_active_jobs(self) -> List[CrawlJob]:
        """Get all active (non-completed) jobs"""
        return await self.load_jobs(
            status_filter=None,  # We'll filter in the query
            limit=1000
        )
    
    async def delete_job(self, job_id: str) -> bool:
        """Delete a job from PostgreSQL"""
        if not self._initialized:
            await self.initialize()
        
        try:
            async with self.pool.acquire() as conn:
                result = await conn.execute(
                    "DELETE FROM crawl_jobs WHERE job_id = $1",
                    uuid.UUID(job_id)
                )
                return result == "DELETE 1"
                
        except Exception as e:
            self.logger.error(f"Failed to delete job {job_id}: {e}")
            return False
    
    async def cleanup_old_jobs(self, days: int = 7) -> int:
        """Remove jobs older than specified days"""
        if not self._initialized:
            await self.initialize()
        
        try:
            async with self.pool.acquire() as conn:
                result = await conn.execute("""
                    DELETE FROM crawl_jobs 
                    WHERE created_at < NOW() - INTERVAL '%s days'
                    AND status IN ('completed', 'failed')
                """, days)
                
                # Extract count from result string like "DELETE 5"
                count = int(result.split()[-1]) if result.split()[-1].isdigit() else 0
                return count
                
        except Exception as e:
            self.logger.error(f"Failed to cleanup old jobs: {e}")
            return 0
    
    async def get_stats(self) -> Dict[str, Any]:
        """Get comprehensive job statistics"""
        if not self._initialized:
            await self.initialize()
        
        try:
            async with self.pool.acquire() as conn:
                stats = {}
                
                # Total jobs
                total = await conn.fetchval("SELECT COUNT(*) FROM crawl_jobs")
                stats['total_jobs'] = total
                
                # Jobs by status
                status_rows = await conn.fetch("""
                    SELECT status, COUNT(*) as count
                    FROM crawl_jobs 
                    GROUP BY status
                """)
                stats['by_status'] = {row['status']: row['count'] for row in status_rows}
                
                # Recent jobs (last 24 hours)
                recent = await conn.fetchval("""
                    SELECT COUNT(*) 
                    FROM crawl_jobs 
                    WHERE created_at > NOW() - INTERVAL '1 day'
                """)
                stats['recent_jobs'] = recent
                
                # Total emails found
                total_emails = await conn.fetchval("""
                    SELECT COALESCE(SUM(emails_found), 0)
                    FROM crawl_jobs 
                    WHERE status = 'completed'
                """)
                stats['total_emails_found'] = total_emails
                
                # Average processing time for completed jobs
                avg_time = await conn.fetchval("""
                    SELECT AVG(EXTRACT(EPOCH FROM (completed_at - started_at)))
                    FROM crawl_jobs 
                    WHERE status = 'completed' 
                    AND started_at IS NOT NULL 
                    AND completed_at IS NOT NULL
                """)
                stats['avg_processing_time_seconds'] = float(avg_time) if avg_time else 0
                
                # Most crawled domains
                top_domains = await conn.fetch("""
                    SELECT 
                        settings->>'url' as url,
                        COUNT(*) as count
                    FROM crawl_jobs 
                    GROUP BY settings->>'url'
                    ORDER BY count DESC
                    LIMIT 10
                """)
                stats['top_domains'] = [
                    {'url': row['url'], 'count': row['count']} 
                    for row in top_domains
                ]
                
                return stats
                
        except Exception as e:
            self.logger.error(f"Failed to get stats: {e}")
            return {}
    
    async def get_job_history(self, url: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Get crawl history for a specific URL"""
        if not self._initialized:
            await self.initialize()
        
        try:
            async with self.pool.acquire() as conn:
                rows = await conn.fetch("""
                    SELECT 
                        job_id,
                        status,
                        emails_found,
                        started_at,
                        completed_at,
                        error
                    FROM crawl_jobs 
                    WHERE settings->>'url' = $1
                    ORDER BY created_at DESC
                    LIMIT $2
                """, url, limit)
                
                return [
                    {
                        'job_id': str(row['job_id']),
                        'status': row['status'],
                        'emails_found': row['emails_found'],
                        'started_at': row['started_at'],
                        'completed_at': row['completed_at'],
                        'error': row['error']
                    }
                    for row in rows
                ]
                
        except Exception as e:
            self.logger.error(f"Failed to get job history for {url}: {e}")
            return []
    
    def _row_to_job(self, row) -> CrawlJob:
        """Convert PostgreSQL row to CrawlJob object"""
        # Parse settings JSON
        settings_dict = row['settings']
        if isinstance(settings_dict, str):
            settings_dict = json.loads(settings_dict)
        settings = CrawlSettings(**settings_dict)
        
        # Parse result JSON if exists
        result = row['result']
        if result and isinstance(result, str):
            result = json.loads(result)
        
        return CrawlJob(
            job_id=str(row['job_id']),
            settings=settings,
            status=row['status'],
            progress=float(row['progress']),
            urls_discovered=row['urls_discovered'],
            urls_crawled=row['urls_crawled'],
            emails_found=row['emails_found'],
            current_url=row['current_url'],
            result=result,
            error=row['error'],
            started_at=row['started_at'],
            completed_at=row['completed_at']
        )
    
    async def close(self):
        """Close connection pool"""
        if self.pool:
            await self.pool.close()
            self.logger.info("PostgreSQL connection pool closed")


class PostgreSQLJobManager:
    """Enhanced JobManager with PostgreSQL persistence"""
    
    def __init__(self, **postgres_config):
        """
        Initialize with PostgreSQL configuration
        
        Args:
            **postgres_config: PostgreSQL connection parameters
        """
        self.storage = PostgreSQLJobStorage(**postgres_config)
        self.memory_jobs: Dict[str, CrawlJob] = {}  # Hot cache for active jobs
        self.logger = logging.getLogger(__name__)
        self._initialized = False
    
    async def initialize(self):
        """Initialize storage and load active jobs"""
        if not self._initialized:
            await self.storage.initialize()
            await self._load_active_jobs()
            self._initialized = True
    
    async def _load_active_jobs(self):
        """Load active jobs from PostgreSQL into memory"""
        try:
            # Load jobs that are not completed or failed
            all_jobs = await self.storage.load_jobs(limit=1000)
            active_jobs = [job for job in all_jobs if job.status not in ["completed", "failed"]]
            
            for job in active_jobs:
                self.memory_jobs[job.job_id] = job
            
            self.logger.info(f"Loaded {len(active_jobs)} active jobs from PostgreSQL")
            
        except Exception as e:
            self.logger.error(f"Failed to load active jobs: {e}")
    
    async def create_job(self, settings: CrawlSettings) -> str:
        """Create a new crawl job with PostgreSQL persistence"""
        if not self._initialized:
            await self.initialize()
        
        job_id = str(uuid.uuid4())
        job = CrawlJob(
            job_id=job_id,
            settings=settings,
            started_at=datetime.now(timezone.utc)
        )
        
        # Save to both memory and PostgreSQL
        self.memory_jobs[job_id] = job
        await self.storage.save_job(job)
        
        return job_id
    
    async def update_job_progress(self, job_id: str, status: str, message: str, **kwargs):
        """Update job progress with PostgreSQL persistence"""
        if job_id in self.memory_jobs:
            job = self.memory_jobs[job_id]
            job.status = status
            
            # Update progress fields
            if 'progress_percentage' in kwargs:
                job.progress = kwargs['progress_percentage']
            if 'urls_discovered' in kwargs:
                job.urls_discovered = kwargs['urls_discovered']
            if 'urls_crawled' in kwargs:
                job.urls_crawled = kwargs['urls_crawled']
            if 'emails_found' in kwargs:
                job.emails_found = kwargs['emails_found']
            if 'current_url' in kwargs:
                job.current_url = kwargs['current_url']
            
            if status in ["completed", "failed"]:
                job.completed_at = datetime.now(timezone.utc)
                # Keep completed jobs in memory briefly for final streaming
                # They'll be cleaned up later
            
            # Save to PostgreSQL
            await self.storage.save_job(job)
    
    async def get_job(self, job_id: str) -> Optional[CrawlJob]:
        """Get job from memory cache or PostgreSQL"""
        # Try memory first (active jobs)
        if job_id in self.memory_jobs:
            return self.memory_jobs[job_id]
        
        # Fall back to PostgreSQL (completed jobs)
        return await self.storage.load_job(job_id)
    
    async def set_job_result(self, job_id: str, result: Dict[str, Any]):
        """Set job final result with PostgreSQL persistence"""
        if job_id in self.memory_jobs:
            self.memory_jobs[job_id].result = result
            await self.storage.save_job(self.memory_jobs[job_id])
    
    async def set_job_error(self, job_id: str, error: str):
        """Set job error with PostgreSQL persistence"""
        if job_id in self.memory_jobs:
            job = self.memory_jobs[job_id]
            job.error = error
            job.status = "failed"
            job.completed_at = datetime.now(timezone.utc)
            await self.storage.save_job(job)
    
    async def list_jobs(self, limit: int = 50, offset: int = 0, **filters) -> List[Dict[str, Any]]:
        """List jobs with pagination and filtering"""
        if not self._initialized:
            await self.initialize()
        
        jobs = await self.storage.load_jobs(limit=limit, offset=offset, **filters)
        return [
            {
                "job_id": job.job_id,
                "status": job.status,
                "url": job.settings.url,
                "progress": job.progress,
                "started_at": job.started_at,
                "completed_at": job.completed_at,
                "emails_found": job.emails_found
            }
            for job in jobs
        ]
    
    async def get_stats(self) -> Dict[str, Any]:
        """Get comprehensive job statistics"""
        if not self._initialized:
            await self.initialize()
        
        db_stats = await self.storage.get_stats()
        memory_stats = {
            "active_in_memory": len(self.memory_jobs),
            "memory_job_statuses": {}
        }
        
        # Count memory job statuses
        for job in self.memory_jobs.values():
            status = job.status
            memory_stats["memory_job_statuses"][status] = memory_stats["memory_job_statuses"].get(status, 0) + 1
        
        return {**db_stats, **memory_stats}
    
    async def cleanup_old_jobs(self, days: int = 7) -> int:
        """Cleanup old completed jobs"""
        if not self._initialized:
            await self.initialize()
        
        return await self.storage.cleanup_old_jobs(days)
    
    async def get_job_history(self, url: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Get crawl history for a specific URL"""
        if not self._initialized:
            await self.initialize()
        
        return await self.storage.get_job_history(url, limit)
    
    async def close(self):
        """Close storage connections"""
        await self.storage.close()


# Environment-based configuration
def get_postgres_config() -> Dict[str, Any]:
    """Get PostgreSQL configuration from environment variables"""
    return {
        'connection_url': os.getenv('DATABASE_URL') or os.getenv('POSTGRES_URL'),
        'host': os.getenv('POSTGRES_HOST', 'localhost'),
        'port': int(os.getenv('POSTGRES_PORT', '5432')),
        'database': os.getenv('POSTGRES_DB', 'emailcrawler'),
        'username': os.getenv('POSTGRES_USER', 'postgres'),
        'password': os.getenv('POSTGRES_PASSWORD', 'password'),
        'min_connections': int(os.getenv('POSTGRES_MIN_CONNECTIONS', '5')),
        'max_connections': int(os.getenv('POSTGRES_MAX_CONNECTIONS', '20'))
    }