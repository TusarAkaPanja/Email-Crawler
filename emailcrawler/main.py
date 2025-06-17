"""
EmailCrawler - Command Line Interface
"""

import asyncio
import argparse
import json
import sys
from pathlib import Path
from typing import List, Optional

from .crawler import EmailCrawler


def parse_arguments() -> argparse.Namespace:
    """Parse command line arguments"""
    parser = argparse.ArgumentParser(
        description="EmailCrawler - Fast email extraction from websites",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Crawl a website and find all emails
  python -m emailcrawler https://example.com
  
  # Crawl specific pages only
  python -m emailcrawler https://example.com --pages https://example.com/contact https://example.com/about
  
  # Limit concurrent requests and set custom rate limit
  python -m emailcrawler https://example.com --max-concurrent 5 --rate-limit 2.0
  
  # Save results to a custom file
  python -m emailcrawler https://example.com --output results.json
        """
    )
    
    parser.add_argument(
        "url",
        help="The website URL to crawl for emails"
    )
    
    parser.add_argument(
        "--pages", "-p",
        nargs="*",
        help="Specific pages to crawl (optional). If not provided, the crawler will discover pages automatically."
    )
    
    parser.add_argument(
        "--max-concurrent", "-c",
        type=int,
        default=10,
        help="Maximum number of concurrent requests (default: 10)"
    )
    
    parser.add_argument(
        "--rate-limit", "-r",
        type=float,
        default=5.0,
        help="Rate limit in requests per second (default: 5.0)"
    )
    
    parser.add_argument(
        "--max-pages", "-m",
        type=int,
        default=50,
        help="Maximum number of pages to crawl per domain (default: 50)"
    )
    
    parser.add_argument(
        "--max-depth", "-d",
        type=int,
        default=2,
        help="Maximum crawl depth for automatic discovery (default: 2)"
    )
    
    parser.add_argument(
        "--timeout", "-t",
        type=int,
        default=30,
        help="Request timeout in seconds (default: 30)"
    )
    
    parser.add_argument(
        "--output", "-o",
        type=str,
        help="Output file to save results (default: results_<domain>.json)"
    )
    
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Enable verbose logging"
    )
    
    parser.add_argument(
        "--user-agent", "-u",
        type=str,
        default="EmailCrawler/1.0 (+https://github.com/emailcrawler)",
        help="Custom User-Agent string"
    )
    
    return parser.parse_args()


def setup_logging(verbose: bool) -> None:
    """Setup logging configuration"""
    import logging
    
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )


def get_output_filename(url: str, custom_filename: Optional[str] = None) -> str:
    """Generate output filename based on URL or use custom filename"""
    if custom_filename:
        return custom_filename
    
    from urllib.parse import urlparse
    domain = urlparse(url).netloc.replace('www.', '').replace('.', '_')
    return f"results_{domain}.json"


def print_results_summary(results: dict, show_details: bool = True) -> None:
    """Print a formatted summary of crawl results"""
    print("\n" + "="*60)
    print("📧 EMAIL CRAWLER RESULTS")
    print("="*60)
    
    print(f"🌐 Website: {results['start_url']}")
    print(f"📄 Pages crawled: {results['total_urls_crawled']}")
    print(f"📧 Emails found: {results['total_emails_found']}")
    
    if results['emails']:
        print("\n📧 EMAILS FOUND:")
        print("-" * 40)
        for email in results['emails']:
            # Highlight contact-related emails
            if any(keyword in email.lower() for keyword in ['info', 'contact', 'career', 'support', 'hello', 'hi']):
                print(f"✨ {email}")
            else:
                print(f"   {email}")
    else:
        print("\n❌ No emails found.")
    
    if show_details and results.get('failed_urls'):
        print(f"\n⚠️  Failed URLs ({len(results['failed_urls'])}):")
        print("-" * 40)
        for failed in results['failed_urls'][:5]:  # Show only first 5
            print(f"   {failed['url']} - {failed['error']}")
        if len(results['failed_urls']) > 5:
            print(f"   ... and {len(results['failed_urls']) - 5} more")
    
    print("\n" + "="*60)


async def main() -> None:
    """Main function"""
    args = parse_arguments()
    setup_logging(args.verbose)
    
    # Initialize crawler
    crawler = EmailCrawler(
        max_concurrent_requests=args.max_concurrent,
        max_pages_per_domain=args.max_pages,
        rate_limit_per_second=args.rate_limit,
        timeout=args.timeout,
        user_agent=args.user_agent
    )
    
    print(f"🚀 Starting EmailCrawler for: {args.url}")
    print(f"⚙️  Settings: {args.max_concurrent} concurrent, {args.rate_limit} req/sec, max {args.max_pages} pages")
    
    try:
        # Start crawling
        results = await crawler.crawl_website(
            start_url=args.url,
            specific_pages=args.pages,
            max_depth=args.max_depth
        )
        
        # Handle errors
        if "error" in results:
            print(f"❌ Error: {results['error']}")
            sys.exit(1)
        
        # Print results
        print_results_summary(results)
        
        # Save results
        output_file = get_output_filename(args.url, args.output)
        await crawler.save_results(results, output_file)
        print(f"💾 Detailed results saved to: {output_file}")
        
    except KeyboardInterrupt:
        print("\n🛑 Crawling interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)


def cli_main() -> None:
    """Entry point for CLI"""
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n🛑 Interrupted")
        sys.exit(1)


if __name__ == "__main__":
    cli_main() 