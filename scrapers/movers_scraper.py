"""
Top Movers Scraper for Finviz
Scrapes top gainers, losers, most active stocks, and unusual volume
"""
import logging
from datetime import datetime as dt
from typing import List, Dict, Optional
import pandas as pd
import sys
sys.path.append('..')
from scrapers.base_scraper import BaseScraper
from config import FINVIZ_SCREENER_URL

logger = logging.getLogger(__name__)


class MoversScraper(BaseScraper):
    """Scraper for Finviz top movers data"""

    MOVER_TYPES = {
        'gainers': 'ta_topgainers',
        'losers': 'ta_toplosers',
        'active': 'ta_mostactive',
        'unusual': 'ta_unusualvolume'
    }

    # Direct URLs for groups pages (more reliable)
    GROUPS_URLS = {
        'gainers': 'https://finviz.com/screener.ashx?v=111&s=ta_topgainers',
        'losers': 'https://finviz.com/screener.ashx?v=111&s=ta_toplosers',
        'active': 'https://finviz.com/screener.ashx?v=111&s=ta_mostactive',
        'unusual': 'https://finviz.com/screener.ashx?v=111&s=ta_unusualvolume'
    }

    def __init__(self):
        super().__init__()

    def scrape_movers(self, mover_type: str = 'gainers', limit: int = 50) -> Optional[pd.DataFrame]:
        """
        Scrape top movers from Finviz

        Args:
            mover_type: Type of movers ('gainers', 'losers', 'active', 'unusual')
            limit: Maximum number of stocks to return

        Returns:
            DataFrame with stock data or None if failed
        """
        if mover_type not in self.MOVER_TYPES:
            logger.error(f"Invalid mover type: {mover_type}")
            return None

        try:
            # Use manual scraping (more reliable than library)
            logger.info(f"Scraping {mover_type} from Finviz")
            return self._scrape_manual(mover_type, limit)

        except Exception as e:
            logger.error(f"Error scraping {mover_type}: {e}")
            return None

    def _scrape_with_library(self, mover_type: str) -> Optional[pd.DataFrame]:
        """Use finvizfinance library to scrape movers"""
        try:
            from finvizfinance.quote import finvizfinance

            # Use the groups functionality instead
            if mover_type == 'gainers':
                from finvizfinance.group.performance import Performance
                perf = Performance()
                df = perf.screener_view(group='Top Gainers')
            elif mover_type == 'losers':
                from finvizfinance.group.performance import Performance
                perf = Performance()
                df = perf.screener_view(group='Top Losers')
            elif mover_type == 'active':
                from finvizfinance.group.valuation import Valuation
                val = Valuation()
                df = val.screener_view(group='Most Active')
            elif mover_type == 'unusual':
                from finvizfinance.group.valuation import Valuation
                val = Valuation()
                df = val.screener_view(group='Unusual Volume')
            else:
                return None

            if df is not None and not df.empty:
                # Add metadata
                df['mover_type'] = mover_type
                df['timestamp'] = dt.now()
                logger.info(f"Successfully scraped {len(df)} stocks using library")
                return df

            return None

        except ImportError:
            logger.warning("finvizfinance library not available")
            return None
        except Exception as e:
            logger.error(f"Error using finvizfinance library: {e}")
            return None

    def _scrape_manual(self, mover_type: str, limit: int) -> Optional[pd.DataFrame]:
        """Manually scrape movers using BeautifulSoup"""
        try:
            # Use direct URL
            url = self.GROUPS_URLS.get(mover_type)
            if not url:
                logger.error(f"No URL configured for {mover_type}")
                return None

            soup = self.fetch_page(url)
            if soup is None:
                logger.error(f"Failed to fetch page for {mover_type}")
                return None

            # Capture timestamp once for all stocks in this batch
            scrape_timestamp = dt.now()
            stocks_data = []

            # Find the screener_table (Finviz's standard table class)
            table = soup.find('table', class_='screener_table')

            if not table:
                # Fallback: try other possible table classes
                table = (soup.find('table', class_='styled-table-new') or
                        soup.find('table', class_='fv-container'))

            if table:
                rows = table.find_all('tr')

                # Skip header row (first row)
                data_rows = rows[1:] if len(rows) > 1 else []

                for row in data_rows[:limit]:
                    cols = row.find_all('td')

                    # Expected columns: No, Ticker, Company, Sector, Industry, Country, Market Cap, P/E, Price, Change, Volume
                    if len(cols) >= 11:
                        try:
                            stock_data = {
                                'Ticker': self.safe_extract(cols[1]),
                                'Company': self.safe_extract(cols[2]),
                                'Sector': self.safe_extract(cols[3]),
                                'Industry': self.safe_extract(cols[4]),
                                'Country': self.safe_extract(cols[5]),
                                'Market Cap': self.safe_extract(cols[6]),
                                'P/E': self.safe_extract(cols[7]),
                                'Price': self.parse_price(self.safe_extract(cols[8])),
                                'Change': self.parse_percentage(self.safe_extract(cols[9])),
                                'Volume': self.parse_volume(self.safe_extract(cols[10])),
                                'mover_type': mover_type,
                                'timestamp': scrape_timestamp
                            }

                            # Only add if we got a valid ticker
                            if stock_data['Ticker']:
                                stocks_data.append(stock_data)

                        except Exception as e:
                            logger.debug(f"Skipping row: {e}")
                            continue

            if stocks_data:
                df = pd.DataFrame(stocks_data)
                logger.info(f"Successfully scraped {len(df)} {mover_type}")
                return df

            logger.warning(f"No {mover_type} data found")
            return None

        except Exception as e:
            logger.error(f"Error in manual {mover_type} scraping: {e}")
            return None

    def scrape_all_movers(self, limit_per_type: int = 20) -> Dict[str, pd.DataFrame]:
        """
        Scrape all types of movers

        Args:
            limit_per_type: Number of stocks per mover type

        Returns:
            Dictionary with DataFrames for each mover type
        """
        results = {}

        for mover_type in self.MOVER_TYPES.keys():
            logger.info(f"Scraping {mover_type}...")
            df = self.scrape_movers(mover_type, limit_per_type)

            if df is not None:
                results[mover_type] = df
                logger.info(f"Successfully scraped {len(df)} {mover_type}")
            else:
                logger.warning(f"Failed to scrape {mover_type}")

        return results

    def get_sector_movers(self, sector: str, mover_type: str = 'gainers') -> Optional[pd.DataFrame]:
        """
        Get top movers filtered by sector

        Args:
            sector: Sector name to filter
            mover_type: Type of movers

        Returns:
            DataFrame filtered by sector or None
        """
        df = self.scrape_movers(mover_type)

        if df is None or df.empty:
            return None

        try:
            # Filter by sector (case-insensitive partial match)
            sector_col = 'Sector' if 'Sector' in df.columns else 'sector'
            if sector_col in df.columns:
                mask = df[sector_col].str.contains(sector, case=False, na=False)
                return df[mask]

            return None

        except Exception as e:
            logger.error(f"Error filtering by sector: {e}")
            return None

    def analyze_unusual_activity(self) -> Dict[str, any]:
        """
        Analyze unusual market activity across all movers

        Returns:
            Dictionary with analysis results
        """
        all_movers = self.scrape_all_movers()

        if not all_movers:
            return {}

        try:
            analysis = {
                'timestamp': dt.now(),
                'total_stocks_tracked': 0,
                'sectors_with_most_gainers': [],
                'sectors_with_most_losers': [],
                'highest_volume_sector': None,
                'most_active_sectors': []
            }

            # Combine all data
            all_data = []
            for df in all_movers.values():
                if df is not None:
                    all_data.append(df)

            if not all_data:
                return analysis

            combined = pd.concat(all_data, ignore_index=True)
            analysis['total_stocks_tracked'] = len(combined)

            # Analyze by sector
            if 'Sector' in combined.columns or 'sector' in combined.columns:
                sector_col = 'Sector' if 'Sector' in combined.columns else 'sector'

                # Top sectors in gainers
                if 'gainers' in all_movers and all_movers['gainers'] is not None:
                    gainers_sectors = all_movers['gainers'][sector_col].value_counts().head(3)
                    analysis['sectors_with_most_gainers'] = gainers_sectors.to_dict()

                # Top sectors in losers
                if 'losers' in all_movers and all_movers['losers'] is not None:
                    losers_sectors = all_movers['losers'][sector_col].value_counts().head(3)
                    analysis['sectors_with_most_losers'] = losers_sectors.to_dict()

                # Analyze volume by sector
                if 'Volume' in combined.columns:
                    sector_volume = combined.groupby(sector_col)['Volume'].sum().sort_values(ascending=False)
                    if len(sector_volume) > 0:
                        analysis['highest_volume_sector'] = {
                            'sector': sector_volume.index[0],
                            'total_volume': int(sector_volume.iloc[0])
                        }
                    analysis['most_active_sectors'] = sector_volume.head(5).to_dict()

            return analysis

        except Exception as e:
            logger.error(f"Error analyzing unusual activity: {e}")
            return {}


def main():
    """Test the movers scraper"""
    scraper = MoversScraper()

    print("\n" + "="*60)
    print("FINVIZ TOP MOVERS SCRAPER TEST")
    print("="*60 + "\n")

    # Test scraping each mover type
    for mover_type in ['gainers', 'losers', 'active', 'unusual']:
        print(f"\nFetching top {mover_type}...")
        df = scraper.scrape_movers(mover_type, limit=10)

        if df is not None:
            print(f"\nTop 10 {mover_type.upper()}:")
            print(df[['Ticker', 'Company', 'Sector', 'Price', 'Change', 'Volume']].to_string() if 'Ticker' in df.columns else df.to_string())
        else:
            print(f"Failed to scrape {mover_type}")

        print("\n" + "-"*60)

    # Test unusual activity analysis
    print("\n" + "="*60)
    print("UNUSUAL ACTIVITY ANALYSIS")
    print("="*60)
    analysis = scraper.analyze_unusual_activity()
    for key, value in analysis.items():
        print(f"\n{key}:")
        print(f"  {value}")

    scraper.close()


if __name__ == '__main__':
    main()
