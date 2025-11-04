"""
Congressional Trades Scraper
Scrapes congressional stock trading data from public sources
"""
import logging
from datetime import datetime
from typing import Optional
import pandas as pd
import requests
import sys
from pathlib import Path

# Add parent directory to path
parent_dir = Path(__file__).parent.parent
sys.path.insert(0, str(parent_dir))

from scrapers.base_scraper import BaseScraper
from data.political_database import PoliticalTradesDatabase
from config import QUIVERQUANT_API_KEY

logger = logging.getLogger(__name__)


class CongressScraper(BaseScraper):
    """Scraper for congressional trading data"""

    # Using House Clerk disclosures (official source)
    HOUSE_CLERK_URL = "https://disclosures-clerk.house.gov/public_disc/financial-pdfs"

    # QuiverQuant API (free tier available)
    QUIVER_API_URL = "https://api.quiverquant.com/beta/live/congresstrading"

    def __init__(self):
        super().__init__()

    def scrape_quiver_congress(self, limit: int = 100) -> Optional[pd.DataFrame]:
        """
        Scrape congressional trades from QuiverQuant API

        Args:
            limit: Number of recent trades to fetch

        Returns:
            DataFrame with congressional trade data
        """
        try:
            if not QUIVERQUANT_API_KEY:
                logger.error("QuiverQuant API key not configured")
                return None

            logger.info("Scraping congressional trades from QuiverQuant API...")

            headers = {
                'Authorization': f'Token {QUIVERQUANT_API_KEY}',
                'accept': 'application/json'
            }

            self._rate_limit()
            response = self.session.get(self.QUIVER_API_URL, headers=headers, timeout=30)

            if response.status_code != 200:
                logger.error(f"QuiverQuant API error: {response.status_code} - {response.text}")
                return None

            data = response.json()

            if not data:
                logger.warning("No congressional trade data returned from QuiverQuant")
                return None

            # Convert to DataFrame
            df = pd.DataFrame(data)

            # Standardize the data
            if not df.empty:
                df = self._standardize_quiver_data(df)
                logger.info(f"Successfully scraped {len(df)} congressional trades from QuiverQuant")
                return df.head(limit)

            return None

        except Exception as e:
            logger.error(f"Error scraping QuiverQuant congressional data: {e}")
            return None

    def scrape_senate_disclosures(self) -> Optional[pd.DataFrame]:
        """
        Scrape from Senate eFD (Electronic Financial Disclosure) system

        This is the official source but requires parsing PDF documents.
        For a production system, you'd parse these PDFs or use a service that aggregates them.
        """
        try:
            logger.info("Scraping Senate financial disclosures...")

            # Senate eFD system requires navigating through forms and PDFs
            # This is complex and would require PDF parsing libraries

            logger.warning("Senate eFD scraper not implemented - requires PDF parsing")
            logger.info("Consider using Capitol Trades or QuiverQuant for aggregated data")

            return pd.DataFrame()

        except Exception as e:
            logger.error(f"Error scraping Senate disclosures: {e}")
            return None

    def parse_congressional_trade_data(self, raw_data: dict) -> pd.DataFrame:
        """
        Parse raw congressional trade data into standardized format

        Args:
            raw_data: Raw trade data from API or scraper

        Returns:
            Standardized DataFrame
        """
        try:
            trades = []

            for trade in raw_data.get('trades', []):
                parsed_trade = {
                    'politician_name': trade.get('Representative', ''),
                    'office': trade.get('Office', 'House' if 'Representative' in trade else 'Senate'),
                    'party': trade.get('Party', ''),
                    'state': trade.get('State', ''),
                    'ticker': trade.get('Ticker', ''),
                    'company': trade.get('Company', ''),
                    'transaction_type': self._normalize_transaction_type(trade.get('Transaction', '')),
                    'transaction_date': self._parse_date(trade.get('TransactionDate', '')),
                    'filed_date': self._parse_date(trade.get('FiledDate', '')),
                    'amount_min': trade.get('AmountMin'),
                    'amount_max': trade.get('AmountMax'),
                    'amount_range': trade.get('Amount', ''),
                    'asset_type': trade.get('AssetType', 'Stock'),
                    'comment': trade.get('Comment', ''),
                    'source_url': trade.get('ReportURL', ''),
                    'scraped_at': datetime.now()
                }
                trades.append(parsed_trade)

            return pd.DataFrame(trades)

        except Exception as e:
            logger.error(f"Error parsing congressional trade data: {e}")
            return pd.DataFrame()

    def _normalize_transaction_type(self, transaction: str) -> str:
        """Normalize transaction type to standard format"""
        transaction = transaction.lower().strip()

        if 'purchase' in transaction or 'buy' in transaction:
            return 'purchase'
        elif 'sale' in transaction or 'sell' in transaction:
            return 'sale'
        elif 'exchange' in transaction:
            return 'exchange'
        else:
            return transaction

    def _parse_date(self, date_str: str) -> Optional[str]:
        """Parse date string to YYYY-MM-DD format"""
        try:
            if not date_str:
                return None

            # Try common date formats
            for fmt in ['%Y-%m-%d', '%m/%d/%Y', '%Y/%m/%d', '%d-%b-%Y']:
                try:
                    dt = datetime.strptime(date_str, fmt)
                    return dt.strftime('%Y-%m-%d')
                except ValueError:
                    continue

            return None

        except Exception as e:
            logger.debug(f"Error parsing date '{date_str}': {e}")
            return None

    def _standardize_quiver_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Standardize QuiverQuant data format to our database schema"""
        try:
            standardized = pd.DataFrame()

            # Map QuiverQuant fields to our schema
            field_mapping = {
                'Representative': 'politician_name',
                'Ticker': 'ticker',
                'Transaction': 'transaction_type',
                'TransactionDate': 'transaction_date',
                'ReportDate': 'filed_date',
                'Amount': 'amount_range',
                'Party': 'party',
                'House': 'office',
                'AssetDescription': 'company'
            }

            for quiver_field, our_field in field_mapping.items():
                if quiver_field in df.columns:
                    standardized[our_field] = df[quiver_field]

            # Normalize transaction type
            if 'transaction_type' in standardized.columns:
                standardized['transaction_type'] = standardized['transaction_type'].apply(
                    self._normalize_transaction_type
                )

            # Parse amounts from range strings like "$15,001 - $50,000"
            if 'amount_range' in standardized.columns:
                standardized[['amount_min', 'amount_max']] = standardized['amount_range'].apply(
                    self._parse_amount_range
                ).apply(pd.Series)

            # Set defaults
            if 'office' not in standardized.columns:
                standardized['office'] = 'House'  # QuiverQuant mostly covers House

            standardized['asset_type'] = 'Stock'
            standardized['comment'] = ''
            standardized['source_url'] = 'https://www.quiverquant.com/congresstrading/'
            standardized['scraped_at'] = datetime.now()
            standardized['state'] = ''  # QuiverQuant doesn't always include state

            return standardized

        except Exception as e:
            logger.error(f"Error standardizing QuiverQuant data: {e}")
            return df

    def _parse_amount_range(self, amount_str: str) -> tuple:
        """Parse amount range string like '$15,001 - $50,000' into min/max"""
        try:
            if pd.isna(amount_str) or not amount_str:
                return (None, None)

            # Remove $ and commas, split on dash
            cleaned = amount_str.replace('$', '').replace(',', '').strip()
            if ' - ' in cleaned:
                parts = cleaned.split(' - ')
                return (int(parts[0]), int(parts[1]))
            else:
                # Single value
                return (int(cleaned), int(cleaned))

        except Exception as e:
            logger.debug(f"Error parsing amount '{amount_str}': {e}")
            return (None, None)

    def get_mock_congressional_data(self, num_records: int = 20) -> pd.DataFrame:
        """
        Generate mock congressional trade data for testing

        In production, replace this with actual API calls or web scraping
        """
        import random

        politicians = [
            {'name': 'Nancy Pelosi', 'party': 'D', 'state': 'CA', 'office': 'House'},
            {'name': 'Josh Gottheimer', 'party': 'D', 'state': 'NJ', 'office': 'House'},
            {'name': 'Brian Higgins', 'party': 'D', 'state': 'NY', 'office': 'House'},
            {'name': 'Marjorie Taylor Greene', 'party': 'R', 'state': 'GA', 'office': 'House'},
            {'name': 'Tommy Tuberville', 'party': 'R', 'state': 'AL', 'office': 'Senate'},
            {'name': 'Dan Crenshaw', 'party': 'R', 'state': 'TX', 'office': 'House'},
        ]

        tickers = ['AAPL', 'MSFT', 'GOOGL', 'AMZN', 'TSLA', 'NVDA', 'META', 'AMD', 'V', 'JPM']
        companies = ['Apple Inc', 'Microsoft Corp', 'Alphabet Inc', 'Amazon.com Inc', 'Tesla Inc',
                    'NVIDIA Corp', 'Meta Platforms', 'Advanced Micro Devices', 'Visa Inc', 'JPMorgan Chase']
        transaction_types = ['purchase', 'sale']
        amount_ranges = ['$1,001 - $15,000', '$15,001 - $50,000', '$50,001 - $100,000',
                        '$100,001 - $250,000', '$250,001 - $500,000']

        trades = []
        base_date = datetime.now()

        for i in range(num_records):
            pol = random.choice(politicians)
            ticker_idx = random.randint(0, len(tickers)-1)

            trade = {
                'politician_name': pol['name'],
                'office': pol['office'],
                'party': pol['party'],
                'state': pol['state'],
                'ticker': tickers[ticker_idx],
                'company': companies[ticker_idx],
                'transaction_type': random.choice(transaction_types),
                'transaction_date': (base_date - pd.Timedelta(days=random.randint(1, 60))).strftime('%Y-%m-%d'),
                'filed_date': (base_date - pd.Timedelta(days=random.randint(0, 45))).strftime('%Y-%m-%d'),
                'amount_min': random.randint(1000, 250000),
                'amount_max': random.randint(15000, 500000),
                'amount_range': random.choice(amount_ranges),
                'asset_type': 'Stock',
                'comment': '',
                'source_url': 'https://disclosures-clerk.house.gov/example',
                'scraped_at': datetime.now()
            }
            trades.append(trade)

        logger.info(f"Generated {num_records} mock congressional trades")
        return pd.DataFrame(trades)


def main():
    """Test the congressional scraper and save to database"""
    scraper = CongressScraper()
    db = PoliticalTradesDatabase()

    print("\n" + "="*60)
    print("CONGRESSIONAL TRADES SCRAPER TEST")
    print("="*60 + "\n")

    if not QUIVERQUANT_API_KEY:
        print("⚠️  No QuiverQuant API key found in .env file")
        print("Falling back to mock data...\n")
        df = scraper.get_mock_congressional_data(50)
    else:
        print("✓ QuiverQuant API key found")
        print("Fetching REAL congressional trade data from QuiverQuant API...\n")
        df = scraper.scrape_quiver_congress(limit=100)

        if df is None or df.empty:
            print("⚠️  API returned no data, falling back to mock data...")
            df = scraper.get_mock_congressional_data(50)

    if df is not None and not df.empty:
        print(f"\n✓ Scraped {len(df)} congressional trades")
        print("\nSample trades:")
        display_cols = ['politician_name', 'party', 'ticker', 'transaction_type', 'transaction_date', 'amount_range']
        available_cols = [col for col in display_cols if col in df.columns]
        print(df[available_cols].head(10))

        # Save to database
        print("\nSaving to database...")
        count = db.insert_congressional_trades(df)
        print(f"✓ Successfully inserted {count} trades into database")

        # Show database stats
        stats = db.get_database_stats()
        print(f"\nDatabase Stats:")
        print(f"  Total Congressional Trades: {stats.get('total_congressional_trades', 0)}")
        print(f"  Unique Politicians: {stats.get('unique_politicians', 0)}")
    else:
        print("✗ Failed to scrape congressional trades")

    scraper.close()
    db.close()


if __name__ == '__main__':
    main()
