"""
QuiverQuant API Scraper
Comprehensive scraper for all Tier 1 QuiverQuant endpoints
"""
import logging
from datetime import datetime
from typing import Optional, Dict
import pandas as pd
import sys
from pathlib import Path

# Add parent directory to path
parent_dir = Path(__file__).parent.parent
sys.path.insert(0, str(parent_dir))

from scrapers.base_scraper import BaseScraper
from data.political_database import PoliticalTradesDatabase
from config import QUIVERQUANT_API_KEY

logger = logging.getLogger(__name__)


class QuiverQuantScraper(BaseScraper):
    """Comprehensive QuiverQuant API scraper for all Tier 1 endpoints"""

    BASE_URL = "https://api.quiverquant.com/beta"

    # All Tier 1 endpoints (free tier)
    ENDPOINTS = {
        # Live endpoints
        'congress': '/live/congresstrading',
        'senate': '/live/senatetrading',
        'house': '/live/housetrading',
        'lobbying': '/live/lobbying',
        'contracts': '/live/govcontracts',
        'wikipedia': '/live/wikipedia',
        'offexchange': '/live/offexchange',

        # Historical endpoints
        'historical_congress': '/historical/congresstrading',
        'historical_lobbying': '/historical/lobbying',
        'historical_contracts': '/historical/govcontracts'
    }

    # Tier 2+ endpoints (requires paid subscription)
    TIER2_ENDPOINTS = {
        'insider': '/live/insiders',
        '13f': '/live/sec13f'
    }

    def __init__(self):
        super().__init__()
        if not QUIVERQUANT_API_KEY:
            logger.error("QuiverQuant API key not configured")
            raise ValueError("QuiverQuant API key required")

        self.headers = {
            'Authorization': f'Token {QUIVERQUANT_API_KEY}',
            'accept': 'application/json'
        }

    def _fetch_endpoint(self, endpoint: str, params: Dict = None) -> Optional[pd.DataFrame]:
        """Generic method to fetch any QuiverQuant endpoint"""
        try:
            url = f"{self.BASE_URL}{endpoint}"
            logger.info(f"Fetching QuiverQuant endpoint: {endpoint}")

            self._rate_limit()
            response = self.session.get(url, headers=self.headers, params=params, timeout=30)

            if response.status_code != 200:
                logger.error(f"API error for {endpoint}: {response.status_code} - {response.text}")
                return None

            data = response.json()

            if not data:
                logger.warning(f"No data returned from {endpoint}")
                return None

            df = pd.DataFrame(data)
            logger.info(f"Successfully fetched {len(df)} records from {endpoint}")
            return df

        except Exception as e:
            logger.error(f"Error fetching {endpoint}: {e}")
            return None

    def scrape_congressional_trading(self, limit: int = None) -> Optional[pd.DataFrame]:
        """Scrape congressional trading (combined House + Senate)"""
        df = self._fetch_endpoint(self.ENDPOINTS['congress'])
        if df is not None and not df.empty:
            df = self._standardize_congressional_data(df)
            if limit:
                return df.head(limit)
            return df
        return None

    def scrape_senate_trading(self, limit: int = None) -> Optional[pd.DataFrame]:
        """Scrape Senate trading specifically (up to 5000 records)"""
        df = self._fetch_endpoint(self.ENDPOINTS['senate'])
        if df is not None and not df.empty:
            df = self._standardize_congressional_data(df)
            df['office'] = 'Senate'
            if limit:
                return df.head(limit)
            return df
        return None

    def scrape_house_trading(self, limit: int = None) -> Optional[pd.DataFrame]:
        """Scrape House trading specifically (up to 5000 records)"""
        df = self._fetch_endpoint(self.ENDPOINTS['house'])
        if df is not None and not df.empty:
            df = self._standardize_congressional_data(df)
            df['office'] = 'Representatives'
            if limit:
                return df.head(limit)
            return df
        return None

    def scrape_lobbying(self, ticker: str = None) -> Optional[pd.DataFrame]:
        """
        Scrape lobbying data
        Args:
            ticker: Optional ticker to filter (e.g., 'AAPL')
        """
        params = {'ticker': ticker} if ticker else None
        df = self._fetch_endpoint(self.ENDPOINTS['lobbying'], params=params)
        if df is not None and not df.empty:
            df = self._standardize_lobbying_data(df)
            return df
        return None

    def scrape_gov_contracts(self, ticker: str = None) -> Optional[pd.DataFrame]:
        """
        Scrape government contracts
        Args:
            ticker: Optional ticker to filter
        """
        params = {'ticker': ticker} if ticker else None
        df = self._fetch_endpoint(self.ENDPOINTS['contracts'], params=params)
        if df is not None and not df.empty:
            df = self._standardize_contracts_data(df)
            return df
        return None

    def scrape_insider_trading(self, limit: int = 500) -> Optional[pd.DataFrame]:
        """Scrape corporate insider trading (requires Tier 2+ subscription)"""
        df = self._fetch_endpoint(self.TIER2_ENDPOINTS['insider'])
        if df is not None and not df.empty:
            df = self._standardize_insider_data(df)
            return df.head(limit)
        return None

    def scrape_wikipedia_views(self) -> Optional[pd.DataFrame]:
        """Scrape Wikipedia page views (sentiment indicator)"""
        df = self._fetch_endpoint(self.ENDPOINTS['wikipedia'])
        if df is not None and not df.empty:
            df['scraped_at'] = datetime.now()
            return df
        return None

    def scrape_13f_filings(self, ticker: str = None) -> Optional[pd.DataFrame]:
        """
        Scrape 13F institutional holdings (requires Tier 2+ subscription)
        Args:
            ticker: Optional ticker to filter (e.g., 'AAPL')
        """
        params = {'ticker': ticker} if ticker else None
        df = self._fetch_endpoint(self.TIER2_ENDPOINTS['13f'], params=params)
        if df is not None and not df.empty:
            df = self._standardize_13f_data(df)
            return df
        return None

    def scrape_off_exchange(self, ticker: str = None) -> Optional[pd.DataFrame]:
        """
        Scrape off-exchange (dark pool) trading data
        Args:
            ticker: Optional ticker to filter
        """
        params = {'ticker': ticker} if ticker else None
        df = self._fetch_endpoint(self.ENDPOINTS['offexchange'], params=params)
        if df is not None and not df.empty:
            df['scraped_at'] = datetime.now()
            return df
        return None

    def scrape_historical_congressional_trading(self, ticker: str) -> Optional[pd.DataFrame]:
        """
        Scrape historical congressional trading data (time series)
        Args:
            ticker: Ticker symbol (required for historical endpoints)
        """
        if not ticker:
            logger.error("Ticker required for historical congressional trading endpoint")
            return None

        # Historical endpoints require ticker in path: /historical/congresstrading/{ticker}
        endpoint = f"{self.ENDPOINTS['historical_congress']}/{ticker}"
        df = self._fetch_endpoint(endpoint)
        if df is not None and not df.empty:
            df = self._standardize_congressional_data(df)
            return df
        return None

    def scrape_historical_lobbying(self, ticker: str) -> Optional[pd.DataFrame]:
        """
        Scrape historical lobbying data (time series)
        Args:
            ticker: Ticker symbol (required for historical endpoints)
        """
        if not ticker:
            logger.error("Ticker required for historical lobbying endpoint")
            return None

        # Historical endpoints require ticker in path: /historical/lobbying/{ticker}
        endpoint = f"{self.ENDPOINTS['historical_lobbying']}/{ticker}"
        df = self._fetch_endpoint(endpoint)
        if df is not None and not df.empty:
            df = self._standardize_lobbying_data(df)
            return df
        return None

    def scrape_historical_gov_contracts(self, ticker: str) -> Optional[pd.DataFrame]:
        """
        Scrape historical government contracts data (time series)
        Args:
            ticker: Ticker symbol (required for historical endpoints)
        """
        if not ticker:
            logger.error("Ticker required for historical government contracts endpoint")
            return None

        # Historical endpoints require ticker in path: /historical/govcontracts/{ticker}
        endpoint = f"{self.ENDPOINTS['historical_contracts']}/{ticker}"
        df = self._fetch_endpoint(endpoint)
        if df is not None and not df.empty:
            df = self._standardize_contracts_data(df)
            return df
        return None

    def _standardize_congressional_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Standardize congressional trading data"""
        try:
            standardized = pd.DataFrame()

            field_mapping = {
                'Representative': 'politician_name',
                'Senator': 'politician_name',
                'Ticker': 'ticker',
                'Transaction': 'transaction_type',
                'Date': 'transaction_date',  # Senate/House endpoints use 'Date'
                'TransactionDate': 'transaction_date',  # Combined endpoint uses 'TransactionDate'
                'ReportDate': 'filed_date',
                'Range': 'amount_range',  # Senate/House endpoints use 'Range'
                'Amount': 'amount_range',  # Combined endpoint uses 'Amount'
                'Party': 'party',
                'House': 'office',
                'AssetDescription': 'company'
            }

            for quiver_field, our_field in field_mapping.items():
                if quiver_field in df.columns:
                    standardized[our_field] = df[quiver_field]

            # Normalize transaction type
            if 'transaction_type' in standardized.columns:
                standardized['transaction_type'] = standardized['transaction_type'].str.lower().str.replace('sale_full', 'sale').str.replace('sale_partial', 'sale')

            # Parse amount range
            if 'amount_range' in standardized.columns:
                standardized[['amount_min', 'amount_max']] = standardized['amount_range'].apply(
                    self._parse_amount_range
                ).apply(pd.Series)

            # Set defaults
            if 'office' not in standardized.columns:
                standardized['office'] = 'Unknown'

            standardized['asset_type'] = 'Stock'
            standardized['comment'] = ''
            standardized['source_url'] = 'https://www.quiverquant.com/congresstrading/'
            standardized['scraped_at'] = datetime.now()
            standardized['state'] = ''

            return standardized

        except Exception as e:
            logger.error(f"Error standardizing congressional data: {e}")
            return df

    def _standardize_lobbying_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Standardize lobbying data"""
        try:
            if 'Date' in df.columns:
                df['report_year'] = pd.to_datetime(df['Date']).dt.year
                df['report_quarter'] = 'Q' + pd.to_datetime(df['Date']).dt.quarter.astype(str)

            df['scraped_at'] = datetime.now()

            field_mapping = {
                'Ticker': 'ticker',
                'Client': 'client',
                'Amount': 'amount',
                'Issue': 'issue_description',
                'Lobbyist': 'lobbyist'
            }

            for old_col, new_col in field_mapping.items():
                if old_col in df.columns:
                    df.rename(columns={old_col: new_col}, inplace=True)

            return df

        except Exception as e:
            logger.error(f"Error standardizing lobbying data: {e}")
            return df

    def _standardize_contracts_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Standardize government contracts data"""
        try:
            field_mapping = {
                'Ticker': 'ticker',
                'Name': 'company_name',
                'Company': 'company_name',
                'Agency': 'agency',
                'Amount': 'contract_value',
                'Qtr': 'quarter',
                'Year': 'year',
                'Date': 'award_date',
                'Description': 'description',
                'Type': 'contract_type'
            }

            for old_col, new_col in field_mapping.items():
                if old_col in df.columns:
                    df.rename(columns={old_col: new_col}, inplace=True)

            # If no company_name, use ticker as placeholder
            if 'company_name' not in df.columns:
                df['company_name'] = df.get('ticker', 'Unknown')

            df['scraped_at'] = datetime.now()
            return df

        except Exception as e:
            logger.error(f"Error standardizing contracts data: {e}")
            return df

    def _standardize_insider_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Standardize insider trading data"""
        try:
            field_mapping = {
                'Insider': 'insider_name',
                'Title': 'insider_title',
                'Company': 'company_name',
                'Ticker': 'ticker',
                'Date': 'transaction_date',
                'FiledDate': 'filed_date',
                'Transaction': 'transaction_type',
                'Shares': 'shares',
                'Price': 'price_per_share',
                'Value': 'total_value',
                'SharesOwned': 'shares_owned_after'
            }

            for old_col, new_col in field_mapping.items():
                if old_col in df.columns:
                    df.rename(columns={old_col: new_col}, inplace=True)

            df['is_direct'] = True
            df['sec_filing_url'] = ''
            df['scraped_at'] = datetime.now()

            return df

        except Exception as e:
            logger.error(f"Error standardizing insider data: {e}")
            return df

    def _standardize_13f_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Standardize 13F institutional holdings data"""
        try:
            field_mapping = {
                'Filer': 'filer_name',
                'ReportDate': 'period_of_report',
                'Ticker': 'ticker',
                'Company': 'company_name',
                'Shares': 'shares',
                'Value': 'value_usd',
                'PercentPortfolio': 'percent_of_portfolio',
                'Ownership': 'percent_outstanding',
                'ChangeShares': 'change_in_shares',
                'ChangeValue': 'change_in_value'
            }

            for old_col, new_col in field_mapping.items():
                if old_col in df.columns:
                    df.rename(columns={old_col: new_col}, inplace=True)

            # Ensure we have required fields
            if 'filer_name' not in df.columns and 'Filer' in df.columns:
                df['filer_name'] = df['Filer']
            if 'ticker' not in df.columns and 'Ticker' in df.columns:
                df['ticker'] = df['Ticker']

            df['scraped_at'] = datetime.now()
            return df

        except Exception as e:
            logger.error(f"Error standardizing 13F data: {e}")
            return df

    def _parse_amount_range(self, amount_str: str) -> tuple:
        """Parse amount range string like '$15,001 - $50,000' into min/max"""
        try:
            if pd.isna(amount_str) or not amount_str:
                return (None, None)

            # Handle numeric values directly
            if isinstance(amount_str, (int, float)):
                return (amount_str, amount_str)

            # Remove $ and commas, split on dash
            cleaned = str(amount_str).replace('$', '').replace(',', '').strip()
            if ' - ' in cleaned:
                parts = cleaned.split(' - ')
                return (float(parts[0]), float(parts[1]))
            else:
                # Single value
                return (float(cleaned), float(cleaned))

        except Exception as e:
            logger.debug(f"Error parsing amount '{amount_str}': {e}")
            return (None, None)

    def scrape_all(self) -> Dict[str, pd.DataFrame]:
        """
        Scrape ALL Tier 1 endpoints and return organized results

        Returns:
            Dictionary with keys: congressional, lobbying, contracts, insider
        """
        results = {}

        print("\n" + "="*70)
        print("QUIVERQUANT COMPREHENSIVE DATA SCRAPE")
        print("="*70 + "\n")

        # Congressional trading - use separate endpoints for maximum data!
        # Senate and House endpoints each return 5000 records (vs 1000 combined)
        print("📊 Fetching Congressional trading data...")
        print("  (Using separate House & Senate endpoints for maximum data)")

        all_trades = []

        # Fetch Senate trades (5000 records)
        print("\n  Fetching Senate trades...")
        df_senate = self.scrape_senate_trading(limit=None)
        if df_senate is not None and not df_senate.empty:
            all_trades.append(df_senate)
            print(f"    ✓ Senate: {len(df_senate)} trades")

        # Fetch House trades (5000 records)
        print("  Fetching House trades...")
        df_house = self.scrape_house_trading(limit=None)
        if df_house is not None and not df_house.empty:
            all_trades.append(df_house)
            print(f"    ✓ House: {len(df_house)} trades")

        # Combine and deduplicate
        if all_trades:
            import pandas as pd
            df_congress = pd.concat(all_trades, ignore_index=True)
            # Remove duplicates based on key fields (already standardized by scrape functions)
            if all(['politician_name' in df.columns for df in all_trades]):
                df_congress = df_congress.drop_duplicates(
                    subset=['politician_name', 'ticker', 'transaction_date', 'transaction_type'],
                    keep='first'
                )
                print(f"\n  ✓ Total unique trades: {len(df_congress)} (after deduplication)")
            else:
                print(f"\n  ✓ Total trades: {len(df_congress)}")
            results['congressional'] = df_congress

        # Lobbying
        print("\n🏛️  Fetching Lobbying data...")
        df_lobby = self.scrape_lobbying()
        if df_lobby is not None and not df_lobby.empty:
            results['lobbying'] = df_lobby
            print(f"  ✓ Scraped {len(df_lobby)} lobbying records")

        # Government contracts
        print("\n💼 Fetching Government contracts...")
        df_contracts = self.scrape_gov_contracts()
        if df_contracts is not None and not df_contracts.empty:
            results['contracts'] = df_contracts
            print(f"  ✓ Scraped {len(df_contracts)} government contracts")

        # Insider trading
        print("\n📈 Fetching Insider trading data...")
        df_insider = self.scrape_insider_trading(limit=500)
        if df_insider is not None and not df_insider.empty:
            results['insider'] = df_insider
            print(f"  ✓ Scraped {len(df_insider)} insider trades")

        # 13F institutional holdings
        print("\n🏦 Fetching 13F institutional holdings...")
        df_13f = self.scrape_13f_filings()
        if df_13f is not None and not df_13f.empty:
            results['13f'] = df_13f
            print(f"  ✓ Scraped {len(df_13f)} 13F holdings")

        print("\n" + "="*70)
        print(f"TOTAL: Scraped {sum(len(df) for df in results.values())} total records")
        print("="*70 + "\n")

        return results


def main():
    """Test the comprehensive QuiverQuant scraper"""
    scraper = QuiverQuantScraper()
    db = PoliticalTradesDatabase()

    # Scrape all data
    results = scraper.scrape_all()

    # Save to database
    print("\n💾 Saving to database...")
    print("="*70)

    if 'congressional' in results:
        count = db.insert_congressional_trades(results['congressional'])
        print(f"  ✓ Inserted {count} congressional trades")

    if 'lobbying' in results:
        count = db.insert_lobbying_data(results['lobbying'])
        print(f"  ✓ Inserted {count} lobbying records")

    if 'contracts' in results:
        count = db.insert_gov_contracts(results['contracts'])
        print(f"  ✓ Inserted {count} government contracts")

    if 'insider' in results:
        count = db.insert_insider_trades(results['insider'])
        print(f"  ✓ Inserted {count} insider trades")

    if '13f' in results:
        count = db.insert_13f_holdings(results['13f'])
        print(f"  ✓ Inserted {count} 13F holdings")

    # Show final stats
    stats = db.get_database_stats()
    print("\n📊 DATABASE STATS:")
    print("="*70)
    print(f"  Congressional Trades: {stats.get('total_congressional_trades', 0)}")
    print(f"  Unique Politicians: {stats.get('unique_politicians', 0)}")
    print(f"  13F Holdings: {stats.get('total_13f_holdings', 0)}")
    print(f"  Database Size: {stats.get('database_size_mb', 0):.2f} MB")
    print("="*70)

    scraper.close()
    db.close()


if __name__ == '__main__':
    main()
