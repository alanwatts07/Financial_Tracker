"""
Sector Performance Scraper for Finviz
Scrapes sector and industry group performance data
"""
import logging
from datetime import datetime
from typing import List, Dict, Optional
import pandas as pd
import sys
sys.path.append('..')
from scrapers.base_scraper import BaseScraper
from config import FINVIZ_GROUPS_URL

logger = logging.getLogger(__name__)


class SectorScraper(BaseScraper):
    """Scraper for Finviz sector and industry performance data"""

    def __init__(self):
        super().__init__()

    def scrape_sector_performance(self) -> Optional[pd.DataFrame]:
        """
        Scrape current sector performance from Finviz

        Returns:
            DataFrame with sector performance data or None if failed
        """
        try:
            # Try using finvizfinance library first
            logger.info("Attempting to scrape sector performance using finvizfinance library")
            df = self._scrape_with_library()
            if df is not None:
                return df

            # Fallback to manual scraping
            logger.info("Falling back to manual scraping")
            return self._scrape_manual()

        except Exception as e:
            logger.error(f"Error scraping sector performance: {e}")
            return None

    def _scrape_with_library(self) -> Optional[pd.DataFrame]:
        """Use finvizfinance library to scrape sector data"""
        try:
            from finvizfinance.group.spectrum import Spectrum

            fspectrum = Spectrum()
            df = fspectrum.screener_view()

            if df is not None and not df.empty:
                # Add timestamp
                df['timestamp'] = datetime.now()
                logger.info(f"Successfully scraped {len(df)} sectors using library")
                return df

            return None

        except ImportError:
            logger.warning("finvizfinance library not available")
            return None
        except Exception as e:
            logger.error(f"Error using finvizfinance library: {e}")
            return None

    def _scrape_manual(self) -> Optional[pd.DataFrame]:
        """Manually scrape sector data using BeautifulSoup"""
        try:
            soup = self.fetch_page(FINVIZ_GROUPS_URL)
            if soup is None:
                return None

            sectors_data = []

            # Find all sector tables
            tables = soup.find_all('table', {'class': 'table-light'})

            for table in tables:
                rows = table.find_all('tr')

                for row in rows[1:]:  # Skip header row
                    cols = row.find_all('td')

                    if len(cols) >= 3:
                        # Extract sector/industry name
                        name_elem = cols[0].find('a')
                        if name_elem:
                            name = self.safe_extract(name_elem)

                            # Extract performance metrics
                            perf_data = {}
                            for idx, col in enumerate(cols[1:], 1):
                                value = self.safe_extract(col)
                                if '%' in value:
                                    perf_data[f'col_{idx}'] = self.parse_percentage(value)

                            if name and perf_data:
                                sector_entry = {
                                    'name': name,
                                    'timestamp': datetime.now()
                                }
                                sector_entry.update(perf_data)
                                sectors_data.append(sector_entry)

            if sectors_data:
                df = pd.DataFrame(sectors_data)
                logger.info(f"Successfully manually scraped {len(df)} sectors")
                return df

            logger.warning("No sector data found")
            return None

        except Exception as e:
            logger.error(f"Error in manual sector scraping: {e}")
            return None

    def get_top_sectors(self, n: int = 5, metric: str = 'day') -> Optional[pd.DataFrame]:
        """
        Get top performing sectors

        Args:
            n: Number of top sectors to return
            metric: Time period metric (default: 'day')

        Returns:
            DataFrame with top sectors or None
        """
        df = self.scrape_sector_performance()

        if df is None or df.empty:
            return None

        try:
            # Find the column with today's performance
            perf_col = None
            for col in df.columns:
                if 'day' in col.lower() or 'col_1' in col.lower():
                    perf_col = col
                    break

            if perf_col:
                df_sorted = df.sort_values(by=perf_col, ascending=False)
                return df_sorted.head(n)

            return df.head(n)

        except Exception as e:
            logger.error(f"Error getting top sectors: {e}")
            return None

    def get_sector_summary(self) -> Dict[str, any]:
        """
        Get a summary of sector performance

        Returns:
            Dictionary with sector performance statistics
        """
        df = self.scrape_sector_performance()

        if df is None or df.empty:
            return {}

        try:
            summary = {
                'timestamp': datetime.now(),
                'total_sectors': len(df),
                'sectors_up': 0,
                'sectors_down': 0,
                'strongest_sector': None,
                'weakest_sector': None,
                'avg_performance': 0.0
            }

            # Find performance column
            perf_col = None
            for col in df.columns:
                if df[col].dtype in ['float64', 'float32'] and col != 'timestamp':
                    perf_col = col
                    break

            if perf_col:
                summary['sectors_up'] = len(df[df[perf_col] > 0])
                summary['sectors_down'] = len(df[df[perf_col] < 0])
                summary['avg_performance'] = df[perf_col].mean()

                # Get strongest and weakest
                max_idx = df[perf_col].idxmax()
                min_idx = df[perf_col].idxmin()

                summary['strongest_sector'] = {
                    'name': df.loc[max_idx, 'name'] if 'name' in df.columns else 'Unknown',
                    'performance': df.loc[max_idx, perf_col]
                }
                summary['weakest_sector'] = {
                    'name': df.loc[min_idx, 'name'] if 'name' in df.columns else 'Unknown',
                    'performance': df.loc[min_idx, perf_col]
                }

            return summary

        except Exception as e:
            logger.error(f"Error generating sector summary: {e}")
            return {}


def main():
    """Test the sector scraper"""
    scraper = SectorScraper()

    print("\n" + "="*60)
    print("FINVIZ SECTOR PERFORMANCE SCRAPER TEST")
    print("="*60 + "\n")

    # Test sector scraping
    print("Fetching sector performance data...")
    df = scraper.scrape_sector_performance()

    if df is not None:
        print(f"\nSuccessfully scraped {len(df)} sectors")
        print("\nSector Performance Data:")
        print(df.to_string())

        # Get summary
        print("\n" + "-"*60)
        print("SECTOR SUMMARY")
        print("-"*60)
        summary = scraper.get_sector_summary()
        for key, value in summary.items():
            print(f"{key}: {value}")

        # Get top sectors
        print("\n" + "-"*60)
        print("TOP 5 PERFORMING SECTORS")
        print("-"*60)
        top_sectors = scraper.get_top_sectors(5)
        if top_sectors is not None:
            print(top_sectors.to_string())

    else:
        print("Failed to scrape sector data")

    scraper.close()


if __name__ == '__main__':
    main()
