"""
Automated Scheduler for Finviz Tracker
Runs scrapers at specified intervals during market hours
"""
import schedule
import time
import logging
from datetime import datetime, time as dt_time
from scrapers.sector_scraper import SectorScraper
from scrapers.movers_scraper import MoversScraper
from data.database import FinvizDatabase
from config import (
    SCRAPE_INTERVAL_MINUTES,
    MARKET_OPEN_HOUR,
    MARKET_CLOSE_HOUR,
    LOG_LEVEL,
    LOG_FILE
)

# Set up logging
logging.basicConfig(
    level=getattr(logging, LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(LOG_FILE),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class FinvizScheduler:
    """Scheduler for automated data collection"""

    def __init__(self):
        self.db = FinvizDatabase()
        self.sector_scraper = None
        self.movers_scraper = None
        self.last_scrape_time = None

    def is_market_hours(self) -> bool:
        """
        Check if current time is during market hours

        Returns:
            True if during market hours, False otherwise
        """
        now = datetime.now()
        current_hour = now.hour

        # Simple check: between market open and close hours
        # Note: This doesn't account for weekends or holidays
        is_weekday = now.weekday() < 5  # Monday = 0, Friday = 4
        is_market_time = MARKET_OPEN_HOUR <= current_hour < MARKET_CLOSE_HOUR

        return is_weekday and is_market_time

    def scrape_all_data(self):
        """Run all scrapers and store data"""
        try:
            logger.info("=" * 60)
            logger.info("Starting scheduled scrape")
            logger.info("=" * 60)

            # Initialize scrapers
            self.sector_scraper = SectorScraper()
            self.movers_scraper = MoversScraper()

            # Scrape sector data
            logger.info("Scraping sector performance...")
            sector_data = self.sector_scraper.scrape_sector_performance()

            if sector_data is not None and not sector_data.empty:
                count = self.db.insert_sector_data(sector_data)
                logger.info(f"✓ Stored {count} sector snapshots")
            else:
                logger.warning("✗ No sector data to store")

            # Scrape all mover types
            mover_types = ['gainers', 'losers', 'active', 'unusual']

            for mover_type in mover_types:
                logger.info(f"Scraping {mover_type}...")
                movers_data = self.movers_scraper.scrape_movers(mover_type, limit=50)

                if movers_data is not None and not movers_data.empty:
                    count = self.db.insert_stock_data(movers_data, mover_type)
                    logger.info(f"✓ Stored {count} {mover_type} snapshots")
                else:
                    logger.warning(f"✗ No {mover_type} data to store")

            # Update last scrape time
            self.last_scrape_time = datetime.now()

            # Get database stats
            stats = self.db.get_database_stats()
            logger.info("\nDatabase Statistics:")
            logger.info(f"  Total sector snapshots: {stats.get('total_sector_snapshots', 0)}")
            logger.info(f"  Total stock snapshots: {stats.get('total_stock_snapshots', 0)}")
            logger.info(f"  Database size: {stats.get('database_size_mb', 0):.2f} MB")

            logger.info("=" * 60)
            logger.info("Scheduled scrape completed successfully")
            logger.info("=" * 60 + "\n")

        except Exception as e:
            logger.error(f"Error during scheduled scrape: {e}")

        finally:
            # Clean up scrapers
            if self.sector_scraper:
                self.sector_scraper.close()
            if self.movers_scraper:
                self.movers_scraper.close()

    def scrape_if_market_hours(self):
        """Scrape data only during market hours"""
        if self.is_market_hours():
            logger.info("Market is open - running scraper")
            self.scrape_all_data()
        else:
            logger.info("Market is closed - skipping scrape")

    def run_once(self):
        """Run scraper once immediately"""
        logger.info("Running one-time scrape...")
        self.scrape_all_data()

    def run_continuous(self, respect_market_hours: bool = True):
        """
        Run scheduler continuously

        Args:
            respect_market_hours: If True, only scrape during market hours
        """
        logger.info("Starting Finviz Tracker Scheduler")
        logger.info(f"Scrape interval: Every {SCRAPE_INTERVAL_MINUTES} minutes")
        logger.info(f"Market hours: {MARKET_OPEN_HOUR}:00 - {MARKET_CLOSE_HOUR}:00")
        logger.info(f"Respect market hours: {respect_market_hours}")
        logger.info("=" * 60 + "\n")

        # Run immediately on start
        if respect_market_hours:
            self.scrape_if_market_hours()
        else:
            self.scrape_all_data()

        # Schedule periodic scraping
        if respect_market_hours:
            schedule.every(SCRAPE_INTERVAL_MINUTES).minutes.do(self.scrape_if_market_hours)
        else:
            schedule.every(SCRAPE_INTERVAL_MINUTES).minutes.do(self.scrape_all_data)

        # Run scheduler loop
        try:
            while True:
                schedule.run_pending()
                time.sleep(1)

        except KeyboardInterrupt:
            logger.info("\nScheduler stopped by user")
            self.cleanup()

        except Exception as e:
            logger.error(f"Scheduler error: {e}")
            self.cleanup()

    def cleanup(self):
        """Clean up resources"""
        logger.info("Cleaning up...")
        if self.db:
            self.db.close()
        logger.info("Cleanup complete")


def main():
    """Main scheduler entry point"""
    import argparse

    parser = argparse.ArgumentParser(description='Finviz Tracker Scheduler')
    parser.add_argument(
        '--mode',
        choices=['once', 'continuous'],
        default='continuous',
        help='Run mode: once (single scrape) or continuous (scheduled)'
    )
    parser.add_argument(
        '--ignore-market-hours',
        action='store_true',
        help='Scrape even outside market hours'
    )
    parser.add_argument(
        '--interval',
        type=int,
        default=SCRAPE_INTERVAL_MINUTES,
        help=f'Scrape interval in minutes (default: {SCRAPE_INTERVAL_MINUTES})'
    )

    args = parser.parse_args()

    # Update interval if specified
    if args.interval != SCRAPE_INTERVAL_MINUTES:
        import config
        config.SCRAPE_INTERVAL_MINUTES = args.interval
        logger.info(f"Using custom interval: {args.interval} minutes")

    scheduler = FinvizScheduler()

    if args.mode == 'once':
        scheduler.run_once()
    else:
        respect_market_hours = not args.ignore_market_hours
        scheduler.run_continuous(respect_market_hours)


if __name__ == '__main__':
    main()
