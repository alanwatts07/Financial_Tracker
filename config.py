"""
Configuration settings for Finviz Financial Tracker
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Project paths
BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / 'data'
DB_PATH = DATA_DIR / 'finviz_tracker.db'

# Scraping settings
USER_AGENT = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
REQUEST_DELAY = 2  # Seconds between requests to be respectful
REQUEST_TIMEOUT = 30  # Seconds

# Finviz URLs
FINVIZ_BASE_URL = 'https://finviz.com'
FINVIZ_GROUPS_URL = f'{FINVIZ_BASE_URL}/groups.ashx'
FINVIZ_SCREENER_URL = f'{FINVIZ_BASE_URL}/screener.ashx'

# Sector tracking
SECTOR_ETFS = {
    'XLK': 'Technology',
    'XLF': 'Financials',
    'XLE': 'Energy',
    'XLV': 'Healthcare',
    'XLI': 'Industrials',
    'XLP': 'Consumer Staples',
    'XLY': 'Consumer Discretionary',
    'XLU': 'Utilities',
    'XLRE': 'Real Estate',
    'XLB': 'Materials',
    'XLC': 'Communication Services'
}

# Analysis thresholds
UNUSUAL_VOLUME_THRESHOLD = 2.0  # 2x average volume
SECTOR_MOVE_ALERT_THRESHOLD = 2.0  # 2% move triggers alert
MOMENTUM_PERIODS = [5, 10, 20]  # Days to calculate momentum

# Scheduling (in minutes)
SCRAPE_INTERVAL_MINUTES = 60  # Scrape every hour during market hours
MARKET_OPEN_HOUR = 9  # 9:30 AM ET (simplified to 9)
MARKET_CLOSE_HOUR = 16  # 4:00 PM ET

# Dashboard settings
DASHBOARD_TITLE = 'Finviz Financial Tracker - Money Flow Analysis'
DASHBOARD_PORT = 8501
CHART_THEME = 'plotly_dark'

# Logging
LOG_LEVEL = 'INFO'
LOG_FILE = BASE_DIR / 'tracker.log'

# API Keys
QUIVERQUANT_API_KEY = os.getenv('QQ_API_KEY', '')
