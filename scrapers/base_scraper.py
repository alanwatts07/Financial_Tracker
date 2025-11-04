"""
Base scraper class with shared utilities for all Finviz scrapers
"""
import time
import logging
import requests
from typing import Optional, Dict
from bs4 import BeautifulSoup
import sys
sys.path.append('..')
from config import USER_AGENT, REQUEST_DELAY, REQUEST_TIMEOUT

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class BaseScraper:
    """Base class for all Finviz scrapers with common functionality"""

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': USER_AGENT,
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate, br',
            'DNT': '1',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1'
        })
        self.last_request_time = 0

    def _rate_limit(self):
        """Implement rate limiting to be respectful to Finviz servers"""
        elapsed = time.time() - self.last_request_time
        if elapsed < REQUEST_DELAY:
            sleep_time = REQUEST_DELAY - elapsed
            logger.debug(f"Rate limiting: sleeping for {sleep_time:.2f} seconds")
            time.sleep(sleep_time)
        self.last_request_time = time.time()

    def fetch_page(self, url: str, params: Optional[Dict] = None) -> Optional[BeautifulSoup]:
        """
        Fetch a page from Finviz with error handling and rate limiting

        Args:
            url: The URL to fetch
            params: Optional query parameters

        Returns:
            BeautifulSoup object if successful, None otherwise
        """
        self._rate_limit()

        try:
            logger.info(f"Fetching: {url}")
            response = self.session.get(
                url,
                params=params,
                timeout=REQUEST_TIMEOUT
            )
            response.raise_for_status()

            soup = BeautifulSoup(response.content, 'lxml')
            logger.info(f"Successfully fetched {url}")
            return soup

        except requests.exceptions.HTTPError as e:
            logger.error(f"HTTP error fetching {url}: {e}")
            if e.response.status_code == 429:
                logger.warning("Rate limited by server. Waiting 60 seconds...")
                time.sleep(60)
            return None

        except requests.exceptions.Timeout:
            logger.error(f"Timeout fetching {url}")
            return None

        except requests.exceptions.RequestException as e:
            logger.error(f"Error fetching {url}: {e}")
            return None

    def safe_extract(self, element, attr: Optional[str] = None, default: str = '') -> str:
        """
        Safely extract text or attribute from a BeautifulSoup element

        Args:
            element: BeautifulSoup element
            attr: Optional attribute to extract (e.g., 'href')
            default: Default value if extraction fails

        Returns:
            Extracted text/attribute or default value
        """
        try:
            if element is None:
                return default
            if attr:
                return element.get(attr, default)
            return element.text.strip()
        except (AttributeError, TypeError):
            return default

    def parse_percentage(self, value: str) -> Optional[float]:
        """
        Parse a percentage string to float

        Args:
            value: String like "+5.23%" or "-2.45%"

        Returns:
            Float value or None if parsing fails
        """
        try:
            return float(value.replace('%', '').replace('+', ''))
        except (ValueError, AttributeError):
            return None

    def parse_volume(self, value: str) -> Optional[int]:
        """
        Parse volume string with K/M/B suffixes

        Args:
            value: String like "1.5M" or "500K"

        Returns:
            Integer value or None if parsing fails
        """
        try:
            value = value.upper().replace(',', '')
            multipliers = {'K': 1_000, 'M': 1_000_000, 'B': 1_000_000_000}

            for suffix, multiplier in multipliers.items():
                if suffix in value:
                    return int(float(value.replace(suffix, '')) * multiplier)

            return int(float(value))
        except (ValueError, AttributeError):
            return None

    def parse_price(self, value: str) -> Optional[float]:
        """
        Parse price string to float

        Args:
            value: String like "$123.45"

        Returns:
            Float value or None if parsing fails
        """
        try:
            return float(value.replace('$', '').replace(',', ''))
        except (ValueError, AttributeError):
            return None

    def close(self):
        """Close the requests session"""
        self.session.close()
        logger.info("Scraper session closed")
