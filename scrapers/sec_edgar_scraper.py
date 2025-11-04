"""
SEC EDGAR Scraper for 13F Filings
Tracks institutional investor holdings (Warren Buffett, Cathie Wood, etc.)
"""
import logging
from datetime import datetime
from typing import Optional, List, Dict
import pandas as pd
import requests
import time
import sys
from pathlib import Path

# Add parent directory to path
parent_dir = Path(__file__).parent.parent
sys.path.insert(0, str(parent_dir))

from scrapers.base_scraper import BaseScraper
from data.political_database import PoliticalTradesDatabase

logger = logging.getLogger(__name__)


class SECEdgarScraper(BaseScraper):
    """Scraper for SEC EDGAR 13F filings"""

    SEC_API_BASE = "https://data.sec.gov"
    SEC_SEARCH_API = "https://efts.sec.gov/LATEST/search-index"

    # Famous investors to track (CIK = Central Index Key)
    FAMOUS_INVESTORS = {
        '0001067983': 'Berkshire Hathaway (Warren Buffett)',
        '0001649339': 'ARK Investment Management (Cathie Wood)',
        '0001350694': 'Bridgewater Associates (Ray Dalio)',
        '0001336528': 'Pershing Square (Bill Ackman)',
        '0001649339': 'ARK Invest',
        '0001649229': 'Scion Asset Management (Michael Burry)',
        '0001364742': 'Tiger Global Management',
        '0001582961': 'Third Point (Daniel Loeb)',
    }

    def __init__(self):
        super().__init__()
        # SEC requires a User-Agent with contact info
        self.session.headers.update({
            'User-Agent': 'FinancialTracker/1.0 (financetracking@example.com)',
            'Accept-Encoding': 'gzip, deflate',
            'Host': 'data.sec.gov'
        })

    def get_latest_13f_filings(self, cik: str, filer_name: str) -> Optional[pd.DataFrame]:
        """
        Get latest 13F filing for a specific investor

        Args:
            cik: Central Index Key (SEC identifier)
            filer_name: Name of the filer

        Returns:
            DataFrame with holdings data
        """
        try:
            logger.info(f"Fetching 13F for {filer_name} (CIK: {cik})")

            # Pad CIK to 10 digits
            cik_padded = cik.zfill(10)

            # Get submissions for this CIK
            submissions_url = f"{self.SEC_API_BASE}/submissions/CIK{cik_padded}.json"

            self._rate_limit()
            response = self.session.get(submissions_url, timeout=30)

            if response.status_code != 200:
                logger.error(f"Error fetching submissions for {filer_name}: {response.status_code}")
                return None

            data = response.json()

            # Find most recent 13F-HR filing
            recent_filings = data.get('filings', {}).get('recent', {})

            if not recent_filings:
                logger.warning(f"No recent filings found for {filer_name}")
                return None

            # Look for 13F-HR forms
            forms = recent_filings.get('form', [])
            accession_numbers = recent_filings.get('accessionNumber', [])
            filing_dates = recent_filings.get('filingDate', [])
            report_dates = recent_filings.get('reportDate', [])

            thirteenf_idx = None
            for i, form in enumerate(forms):
                if form == '13F-HR':
                    thirteenf_idx = i
                    break

            if thirteenf_idx is None:
                logger.warning(f"No 13F-HR filings found for {filer_name}")
                return None

            accession_number = accession_numbers[thirteenf_idx].replace('-', '')
            filing_date = filing_dates[thirteenf_idx]
            report_date = report_dates[thirteenf_idx]

            logger.info(f"Found 13F-HR filing from {filing_date} for period {report_date}")

            # Get the actual 13F data
            # Note: Full 13F parsing requires downloading and parsing XML
            # For now, return basic info - in production you'd parse the XML holdings table

            holdings_data = {
                'filer_name': filer_name,
                'filer_cik': cik,
                'filing_date': filing_date,
                'period_of_report': report_date,
                'sec_filing_url': f"https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK={cik}&type=13F&dateb=&owner=exclude&count=100",
                'scraped_at': datetime.now()
            }

            logger.info(f"Successfully fetched 13F info for {filer_name}")
            return pd.DataFrame([holdings_data])

        except Exception as e:
            logger.error(f"Error fetching 13F for {filer_name}: {e}")
            return None

    def scrape_all_famous_investors(self) -> pd.DataFrame:
        """
        Scrape 13F filings for all famous investors

        Returns:
            DataFrame with all investor holdings
        """
        all_holdings = []

        for cik, name in self.FAMOUS_INVESTORS.items():
            logger.info(f"Scraping {name}...")

            holdings = self.get_latest_13f_filings(cik, name)

            if holdings is not None and not holdings.empty:
                all_holdings.append(holdings)

            # Be respectful to SEC servers
            time.sleep(0.5)

        if all_holdings:
            return pd.concat(all_holdings, ignore_index=True)
        else:
            return pd.DataFrame()

    def get_mock_13f_data(self, num_records: int = 50) -> pd.DataFrame:
        """
        Generate mock 13F data for testing

        In production, this would parse actual SEC XML filings
        """
        import random

        investors = list(self.FAMOUS_INVESTORS.values())
        tickers = ['AAPL', 'MSFT', 'GOOGL', 'AMZN', 'TSLA', 'NVDA', 'META', 'AMD', 'V', 'JPM',
                  'BAC', 'WMT', 'JNJ', 'PG', 'UNH', 'HD', 'DIS', 'NFLX', 'PYPL', 'INTC']
        companies = ['Apple Inc', 'Microsoft Corp', 'Alphabet Inc', 'Amazon.com Inc', 'Tesla Inc',
                    'NVIDIA Corp', 'Meta Platforms', 'Advanced Micro Devices', 'Visa Inc', 'JPMorgan Chase',
                    'Bank of America', 'Walmart Inc', 'Johnson & Johnson', 'Procter & Gamble', 'UnitedHealth Group',
                    'Home Depot', 'Walt Disney Co', 'Netflix Inc', 'PayPal Holdings', 'Intel Corp']

        holdings = []
        report_date = datetime.now().replace(day=1)  # Use first of current month
        filing_date = report_date + pd.Timedelta(days=45)  # Filed 45 days later

        for investor in investors:
            # Each investor holds different stocks
            num_holdings = random.randint(5, 15)

            for _ in range(num_holdings):
                ticker_idx = random.randint(0, len(tickers)-1)
                shares = random.randint(100000, 10000000)
                price = random.uniform(50, 500)
                value = int(shares * price)

                holding = {
                    'filer_name': investor,
                    'filer_cik': '0001234567',  # Mock CIK
                    'filing_date': filing_date.strftime('%Y-%m-%d'),
                    'period_of_report': report_date.strftime('%Y-%m-%d'),
                    'ticker': tickers[ticker_idx],
                    'company_name': companies[ticker_idx],
                    'shares': shares,
                    'value_usd': value,
                    'share_change': random.randint(-100000, 500000),
                    'percent_change': round(random.uniform(-20, 50), 2),
                    'percent_of_portfolio': round(random.uniform(0.5, 15), 2),
                    'sec_filing_url': 'https://www.sec.gov/example',
                    'scraped_at': datetime.now()
                }
                holdings.append(holding)

        df = pd.DataFrame(holdings)
        logger.info(f"Generated {len(df)} mock 13F holdings")
        return df


def main():
    """Test the SEC EDGAR scraper and save to database"""
    scraper = SECEdgarScraper()
    db = PoliticalTradesDatabase()

    print("\n" + "="*60)
    print("SEC EDGAR 13F SCRAPER TEST")
    print("="*60 + "\n")

    # Generate mock data
    print("Generating mock 13F data...")
    df = scraper.get_mock_13f_data(100)

    if df is not None and not df.empty:
        print(f"\nGenerated {len(df)} holdings")
        print("\nSample holdings:")
        print(df[['filer_name', 'ticker', 'company_name', 'shares', 'value_usd', 'percent_of_portfolio']].head(15))

        # Save to database
        print("\nSaving to database...")
        count = db.insert_13f_holdings(df)
        print(f"Successfully inserted {count} holdings into database")

        # Show database stats
        stats = db.get_database_stats()
        print(f"\nDatabase Stats:")
        print(f"  Total 13F Holdings: {stats.get('total_13f_holdings', 0)}")
        print(f"  Unique Filers: {stats.get('unique_filers', 0)}")

        print("\nTop holdings by investor:")
        for investor in df['filer_name'].unique()[:3]:
            investor_holdings = df[df['filer_name'] == investor].nlargest(3, 'value_usd')
            print(f"\n{investor}:")
            for _, holding in investor_holdings.iterrows():
                print(f"  {holding['ticker']}: ${holding['value_usd']:,} ({holding['percent_of_portfolio']}% of portfolio)")
    else:
        print("Failed to generate holdings data")

    scraper.close()
    db.close()


if __name__ == '__main__':
    main()
