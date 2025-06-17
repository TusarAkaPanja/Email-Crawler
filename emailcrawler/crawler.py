"""
Email Crawler - Core functionality for extracting emails from websites
"""

import asyncio
import re
import logging
from typing import Set, List, Optional, Dict, Any
from urllib.parse import urljoin, urlparse, urlunparse
from dataclasses import dataclass, field

import aiohttp
from bs4 import BeautifulSoup
import validators
from asyncio_throttle import Throttler
from aiofiles import open as aio_open


@dataclass
class CrawlResult:
    """Result of crawling a website"""
    url: str
    emails: Set[str] = field(default_factory=set)
    links: Set[str] = field(default_factory=set)
    error: Optional[str] = None
    status_code: Optional[int] = None


class EmailCrawler:
    """Fast and optimized email crawler using async/await"""
    
    # Email patterns to look for
    EMAIL_PATTERNS = [
        r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',
        r'\b(?:info|contact|career|careers|support|help|sales|admin|hello|hi)@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
    ]
    
    # Common contact-related keywords to prioritize
    CONTACT_KEYWORDS = [
        'contact', 'about', 'team', 'career', 'careers', 'job', 'jobs', 
        'support', 'help', 'info', 'company', 'staff', 'people', 'directory'
    ]
    
    def __init__(
        self,
        max_concurrent_requests: int = 10,
        max_pages_per_domain: int = 50,
        rate_limit_per_second: float = 5.0,
        timeout: int = 30,
        user_agent: str = "EmailCrawler/1.0 (+https://github.com/emailcrawler)"
    ):
        self.max_concurrent_requests = max_concurrent_requests
        self.max_pages_per_domain = max_pages_per_domain
        self.rate_limit_per_second = rate_limit_per_second
        self.timeout = timeout
        self.user_agent = user_agent
        
        # Initialize throttler for rate limiting
        self.throttler = Throttler(rate_limit_per_second)
        
        # Session configuration
        self.session_config = {
            'timeout': aiohttp.ClientTimeout(total=timeout),
            'headers': {
                'User-Agent': user_agent,
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                'Accept-Language': 'en-US,en;q=0.5',
                'Accept-Encoding': 'gzip, deflate',
                'Connection': 'keep-alive',
                'Upgrade-Insecure-Requests': '1',
            }
        }
        
        # Compiled regex patterns for better performance
        self.email_regexes = [re.compile(pattern, re.IGNORECASE) for pattern in self.EMAIL_PATTERNS]
        
        # Logger setup
        self.logger = self._setup_logger()
        
    def _setup_logger(self) -> logging.Logger:
        """Setup logger for the crawler"""
        logger = logging.getLogger(__name__)
        logger.setLevel(logging.INFO)
        
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
            
        return logger
    
    def _normalize_url(self, url: str) -> str:
        """Normalize URL to ensure consistency"""
        if not url.startswith(('http://', 'https://')):
            url = 'https://' + url
        
        # Parse and rebuild URL to normalize
        parsed = urlparse(url)
        return urlunparse(parsed)
    
    def _is_valid_url(self, url: str) -> bool:
        """Check if URL is valid"""
        return validators.url(url) is True
    
    def _extract_emails_from_text(self, text: str) -> Set[str]:
        """Extract emails from text using regex patterns"""
        emails = set()
        
        for regex in self.email_regexes:
            matches = regex.findall(text)
            emails.update(matches)
        
        # Filter out common false positives
        filtered_emails = set()
        for email in emails:
            email = email.lower().strip()
            if self._is_valid_email(email):
                filtered_emails.add(email)
        
        return filtered_emails
    
    def _is_valid_email(self, email: str) -> bool:
        """Validate email format and filter out common false positives"""
        # Basic validation
        if not re.match(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', email):
            return False
        
        # Filter out common false positives
        false_positives = [
            'example.com', 'test.com', 'domain.com', 'company.com',
            'your-email@', 'youremail@', 'email@domain', 'name@domain'
        ]
        
        return not any(fp in email for fp in false_positives)
    
    def _extract_links_from_soup(self, soup: BeautifulSoup, base_url: str) -> Set[str]:
        """Extract internal links from HTML soup"""
        links = set()
        base_domain = urlparse(base_url).netloc
        
        for link in soup.find_all('a', href=True):
            href = link['href']
            full_url = urljoin(base_url, href)
            
            # Only include links from the same domain
            if urlparse(full_url).netloc == base_domain:
                links.add(full_url)
        
        return links
    
    def _prioritize_urls(self, urls: Set[str]) -> List[str]:
        """Prioritize URLs that are more likely to contain contact information"""
        priority_urls = []
        regular_urls = []
        
        for url in urls:
            url_lower = url.lower()
            if any(keyword in url_lower for keyword in self.CONTACT_KEYWORDS):
                priority_urls.append(url)
            else:
                regular_urls.append(url)
        
        # Return prioritized URLs first, then regular ones
        return priority_urls + regular_urls
    
    async def _fetch_page(self, session: aiohttp.ClientSession, url: str) -> CrawlResult:
        """Fetch a single page and extract emails"""
        result = CrawlResult(url=url)
        
        try:
            async with self.throttler:
                async with session.get(url) as response:
                    result.status_code = response.status
                    
                    if response.status == 200:
                        content = await response.text()
                        soup = BeautifulSoup(content, 'lxml')
                        
                        # Extract emails from the page
                        result.emails = self._extract_emails_from_text(content)
                        
                        # Extract internal links
                        result.links = self._extract_links_from_soup(soup, url)
                        
                        self.logger.info(f"Crawled {url} - Found {len(result.emails)} emails")
                    else:
                        result.error = f"HTTP {response.status}"
                        self.logger.warning(f"Failed to fetch {url}: HTTP {response.status}")
                        
        except asyncio.TimeoutError:
            result.error = "Timeout"
            self.logger.warning(f"Timeout fetching {url}")
        except Exception as e:
            result.error = str(e)
            self.logger.error(f"Error fetching {url}: {e}")
        
        return result
    
    async def crawl_website(
        self, 
        start_url: str, 
        specific_pages: Optional[List[str]] = None,
        max_depth: int = 2
    ) -> Dict[str, Any]:
        """
        Crawl a website and extract emails
        
        Args:
            start_url: The starting URL to crawl
            specific_pages: List of specific pages to crawl (optional)
            max_depth: Maximum depth to crawl (default: 2)
        
        Returns:
            Dictionary containing crawl results
        """
        start_url = self._normalize_url(start_url)
        
        if not self._is_valid_url(start_url):
            return {"error": "Invalid URL provided"}
        
        all_emails = set()
        crawled_urls = set()
        failed_urls = []
        
        # Determine URLs to crawl
        if specific_pages:
            urls_to_crawl = [self._normalize_url(url) for url in specific_pages]
        else:
            urls_to_crawl = await self._discover_urls(start_url, max_depth)
        
        # Limit the number of pages per domain
        if len(urls_to_crawl) > self.max_pages_per_domain:
            urls_to_crawl = self._prioritize_urls(set(urls_to_crawl))[:self.max_pages_per_domain]
        
        self.logger.info(f"Starting crawl of {len(urls_to_crawl)} URLs")
        
        # Create semaphore to limit concurrent requests
        semaphore = asyncio.Semaphore(self.max_concurrent_requests)
        
        async def crawl_with_semaphore(session: aiohttp.ClientSession, url: str) -> CrawlResult:
            async with semaphore:
                return await self._fetch_page(session, url)
        
        # Crawl all URLs concurrently
        async with aiohttp.ClientSession(**self.session_config) as session:
            tasks = [crawl_with_semaphore(session, url) for url in urls_to_crawl]
            results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Process results
        for result in results:
            if isinstance(result, Exception):
                self.logger.error(f"Task failed with exception: {result}")
                continue
            
            if isinstance(result, CrawlResult):
                crawled_urls.add(result.url)
                all_emails.update(result.emails)
                
                if result.error:
                    failed_urls.append({"url": result.url, "error": result.error})
        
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
        
        self.logger.info(f"Crawl completed. Found {len(all_emails)} unique emails from {len(crawled_urls)} pages")
        return crawl_summary
    
    async def _discover_urls(self, start_url: str, max_depth: int) -> List[str]:
        """Discover URLs by crawling the website"""
        discovered_urls = {start_url}
        urls_to_crawl = [start_url]
        
        async with aiohttp.ClientSession(**self.session_config) as session:
            for depth in range(max_depth):
                if not urls_to_crawl:
                    break
                
                current_urls = urls_to_crawl.copy()
                urls_to_crawl = []
                
                # Crawl current level URLs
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
                
                # Get links from all current URLs
                tasks = [fetch_links(url) for url in current_urls]
                results = await asyncio.gather(*tasks, return_exceptions=True)
                
                # Process results and add new URLs
                for result in results:
                    if isinstance(result, set):
                        for url in result:
                            if url not in discovered_urls and len(discovered_urls) < self.max_pages_per_domain:
                                discovered_urls.add(url)
                                urls_to_crawl.append(url)
        
        return list(discovered_urls)
    
    async def save_results(self, results: Dict[str, Any], filename: str) -> None:
        """Save crawl results to a JSON file"""
        import json
        
        async with aio_open(filename, 'w') as f:
            await f.write(json.dumps(results, indent=2, ensure_ascii=False))
        
        self.logger.info(f"Results saved to {filename}") 