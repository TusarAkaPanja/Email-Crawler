-- EmailCrawler PostgreSQL Database Initialization
-- This file is automatically executed when PostgreSQL container starts

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Create crawl_jobs table (will be created by app, but this ensures proper permissions)
-- The application will handle table creation automatically

-- Create indexes for better performance (optional, app creates these too)
-- CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_crawl_jobs_status ON crawl_jobs(status);
-- CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_crawl_jobs_created_at ON crawl_jobs(created_at);

-- Grant permissions to postgres user
GRANT ALL PRIVILEGES ON DATABASE emailcrawler TO postgres; 