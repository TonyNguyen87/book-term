"""
main_refactored.py
Refactored main entry point for the betting odds scraper.
"""

import sys
import argparse
from typing import Optional

from scraper_manager import ScraperManager
from utils.logger import get_logger


def main():
    """Main entry point for the scraper."""
    parser = argparse.ArgumentParser(description="Betting odds scraper")
    parser.add_argument("--site", help="Scrape specific site only")
    parser.add_argument("--stats", action="store_true", help="Show statistics")
    parser.add_argument("--clear-sessions", action="store_true", help="Clear saved sessions")
    parser.add_argument("--clear-old-data", type=int, metavar="DAYS", 
                       help="Clear data older than DAYS")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose logging")
    
    args = parser.parse_args()
    
    # Set up logging
    log_level = "DEBUG" if args.verbose else "INFO"
    logger = get_logger("main")
    
    try:
        # Initialize scraper manager
        manager = ScraperManager()
        
        # Handle different commands
        if args.stats:
            # Show statistics
            stats = manager.get_stats()
            logger.info("=== Data Statistics ===")
            logger.info(f"Total records: {stats.get('total_records', 0)}")
            logger.info(f"Sources: {stats.get('sources', {})}")
            logger.info(f"Latest update: {stats.get('latest_update', 'N/A')}")
            logger.info(f"Oldest update: {stats.get('oldest_update', 'N/A')}")
            return
        
        if args.clear_sessions:
            # Clear sessions
            site_name = args.site if args.site else None
            success = manager.clear_sessions(site_name)
            if success:
                logger.info("Sessions cleared successfully")
            else:
                logger.error("Failed to clear sessions")
            return
        
        if args.clear_old_data:
            # Clear old data
            deleted_count = manager.clear_old_data(args.clear_old_data)
            logger.info(f"Deleted {deleted_count} old records")
            return
        
        # Run scraping
        if args.site:
            # Scrape specific site
            logger.info(f"Scraping site: {args.site}")
            odds_data = manager.scrape_site(args.site)
            if odds_data:
                success = manager.data_store.upsert_odds(odds_data)
                if success:
                    logger.info(f"Successfully saved {len(odds_data)} records from {args.site}")
                else:
                    logger.error("Failed to save data")
            else:
                logger.warning(f"No data scraped from {args.site}")
        else:
            # Scrape all sites
            logger.info("Scraping all enabled sites")
            success = manager.run_scraping_job()
            if success:
                logger.info("Scraping job completed successfully")
            else:
                logger.error("Scraping job failed")
                sys.exit(1)
                
    except KeyboardInterrupt:
        logger.info("Scraping interrupted by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main() 