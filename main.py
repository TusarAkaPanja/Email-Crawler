"""
EmailCrawler - Fast and optimized email extraction from websites
"""

from emailcrawler.main import cli_main


def main():
    """Main entry point"""
    print("🚀 EmailCrawler - Fast Email Extraction Tool")
    print("=" * 50)
    print("Usage: python -m emailcrawler <url> [options]")
    print("For help: python -m emailcrawler --help")
    print("=" * 50)
    
    # Run the CLI
    cli_main()


if __name__ == "__main__":
    main()
