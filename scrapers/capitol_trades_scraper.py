"""
Capitol Trades Scraper
Free, comprehensive congressional trading data from capitoltrades.com
No API key required - completely free access
"""
import logging
import requests
from datetime import datetime, timedelta
from typing import Optional, List, Dict
import pandas as pd
import sys
from pathlib import Path
import time

# Add parent directory to path
parent_dir = Path(__file__).parent.parent
sys.path.insert(0, str(parent_dir))

from scrapers.base_scraper import BaseScraper
from data.political_database import PoliticalTradesDatabase

logger = logging.getLogger(__name__)


class CapitolTradesScraper(BaseScraper):
    """
    Scraper for Capitol Trades - comprehensive free congressional trading data

    Capitol Trades aggregates data from official House and Senate disclosures
    and provides it via a free, public API with no authentication required.
    """

    BASE_URL = "https://api.capitoltrades.com"

    def __init__(self):
        super().__init__()
        # No API key needed - Capitol Trades is completely free
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Accept': 'application/json'
        })

    def scrape_trades(self, days_back: int = 365, politician: str = None) -> Optional[pd.DataFrame]:
        """
        Scrape congressional trades

        Args:
            days_back: Number of days to look back (default: 1 year)
            politician: Optional filter by politician name

        Returns:
            DataFrame with trade data
        """
        try:
            # Capitol Trades uses a different endpoint structure
            # We'll fetch from their trades endpoint
            url = f"{self.BASE_URL}/trades"

            # Build parameters
            params = {
                'page': 1,
                'pageSize': 1000,  # Get max records per page
            }

            if politician:
                params['politician'] = politician

            all_trades = []
            page = 1
            max_pages = 50  # Safety limit

            print(f"\n🏛️  Scraping Capitol Trades congressional data...")

            while page <= max_pages:
                params['page'] = page

                self._rate_limit()
                response = self.session.get(url, params=params, timeout=30)

                if response.status_code != 200:
                    if page == 1:
                        logger.error(f"Capitol Trades API error: {response.status_code}")
                        return None
                    else:
                        break  # No more pages

                data = response.json()

                # Check if we got results
                if not data or not isinstance(data, list) or len(data) == 0:
                    break

                all_trades.extend(data)
                print(f"  ✓ Fetched page {page}: {len(data)} trades")

                # If we got less than pageSize, we've reached the end
                if len(data) < params['pageSize']:
                    break

                page += 1
                time.sleep(0.5)  # Be nice to their free API

            if not all_trades:
                logger.warning("No trades returned from Capitol Trades")
                return None

            print(f"  ✓ Total trades scraped: {len(all_trades)}")

            # Convert to DataFrame and standardize
            df = pd.DataFrame(all_trades)
            df = self._standardize_data(df)

            # Filter by date if specified
            if days_back and 'transaction_date' in df.columns:
                cutoff_date = datetime.now() - timedelta(days=days_back)
                df = df[pd.to_datetime(df['transaction_date']) >= cutoff_date]
                print(f"  ✓ Filtered to last {days_back} days: {len(df)} trades")

            return df

        except Exception as e:
            logger.error(f"Error scraping Capitol Trades: {e}")
            return None

    def _standardize_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Standardize Capitol Trades data to match our database schema

        Capitol Trades field names → Our database fields
        """
        try:
            if df.empty:
                return df

            standardized = pd.DataFrame()

            # Map Capitol Trades fields to our schema
            field_mapping = {
                'politician': 'politician_name',
                'representative': 'politician_name',
                'senator': 'politician_name',
                'ticker': 'ticker',
                'asset': 'ticker',
                'symbol': 'ticker',
                'transaction_type': 'transaction_type',
                'type': 'transaction_type',
                'transaction_date': 'transaction_date',
                'disclosed_date': 'filed_date',
                'filed_date': 'filed_date',
                'report_date': 'filed_date',
                'amount': 'amount_range',
                'size': 'amount_range',
                'party': 'party',
                'chamber': 'office',
                'house': 'office',
                'description': 'company',
                'asset_description': 'company',
            }

            for capitol_field, our_field in field_mapping.items():
                if capitol_field in df.columns:
                    standardized[our_field] = df[capitol_field]

            # Normalize transaction types
            if 'transaction_type' in standardized.columns:
                standardized['transaction_type'] = standardized['transaction_type'].str.lower()
                standardized['transaction_type'] = standardized['transaction_type'].replace({
                    'buy': 'purchase',
                    'bought': 'purchase',
                    'sold': 'sale',
                    'sell': 'sale',
                    'sale_full': 'sale',
                    'sale_partial': 'sale',
                })

            # Parse amount ranges if needed
            if 'amount_range' in standardized.columns:
                # Capitol Trades might provide structured amount data
                standardized[['amount_min', 'amount_max']] = standardized['amount_range'].apply(
                    self._parse_amount
                ).apply(pd.Series)

            # Add metadata
            standardized['asset_type'] = 'Stock'
            standardized['comment'] = ''
            standardized['source_url'] = 'https://www.capitoltrades.com'
            standardized['scraped_at'] = datetime.now()
            standardized['state'] = ''

            # Ensure required fields exist
            required_fields = ['politician_name', 'ticker', 'transaction_type', 'transaction_date']
            for field in required_fields:
                if field not in standardized.columns:
                    logger.warning(f"Missing required field: {field}")
                    standardized[field] = ''

            return standardized

        except Exception as e:
            logger.error(f"Error standardizing Capitol Trades data: {e}")
            return df

    def _parse_amount(self, amount_str) -> tuple:
        """Parse amount range from Capitol Trades format"""
        try:
            if pd.isna(amount_str):
                return (None, None)

            # Handle numeric values
            if isinstance(amount_str, (int, float)):
                return (float(amount_str), float(amount_str))

            # Handle string ranges like "$1,001 - $15,000"
            amount_str = str(amount_str).replace('$', '').replace(',', '').strip()

            if ' - ' in amount_str or ' to ' in amount_str:
                separator = ' - ' if ' - ' in amount_str else ' to '
                parts = amount_str.split(separator)
                return (float(parts[0]), float(parts[1]))

            # Single value
            return (float(amount_str), float(amount_str))

        except Exception as e:
            logger.debug(f"Error parsing amount '{amount_str}': {e}")
            return (None, None)


def main():
    """Test the Capitol Trades scraper"""
    print("="*70)
    print("CAPITOL TRADES COMPREHENSIVE SCRAPER")
    print("="*70)
    print("\nFetching ALL congressional trades (this may take a minute)...\n")

    scraper = CapitolTradesScraper()
    db = PoliticalTradesDatabase()

    try:
        # Scrape trades from the last 2 years
        df = scraper.scrape_trades(days_back=730)

        if df is not None and not df.empty:
            print(f"\n📊 RESULTS:")
            print("="*70)
            print(f"  Total trades fetched: {len(df)}")
            print(f"  Unique politicians: {df['politician_name'].nunique()}")
            print(f"  Date range: {df['transaction_date'].min()} to {df['transaction_date'].max()}")

            # Save to database
            print("\n💾 Saving to database...")
            count = db.insert_congressional_trades(df)
            print(f"  ✓ Inserted {count} new trades")

            # Show updated stats
            stats = db.get_database_stats()
            print("\n📈 DATABASE STATS:")
            print("="*70)
            print(f"  Total Congressional Trades: {stats.get('total_congressional_trades', 0)}")
            print(f"  Unique Politicians: {stats.get('unique_politicians', 0)}")
            print("="*70)
        else:
            print("\n⚠️  No data returned from Capitol Trades")

    except Exception as e:
        print(f"\n❌ Error: {e}")
        logger.error(f"Error in main: {e}", exc_info=True)

    finally:
        scraper.close()
        db.close()


if __name__ == '__main__':
    main()
