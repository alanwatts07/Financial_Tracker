"""
Database operations for Political & Institutional Trades
Handles congressional trades, 13F filings, and insider transactions
"""
import sqlite3
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Optional
import pandas as pd
from pathlib import Path
import sys
sys.path.append('..')
from config import DATA_DIR

logger = logging.getLogger(__name__)

# Database path for political trades
POLITICAL_DB_PATH = DATA_DIR / 'political_trades.db'


class PoliticalTradesDatabase:
    """SQLite database manager for political and institutional trading data"""

    def __init__(self, db_path: str = None):
        """Initialize database connection"""
        self.db_path = db_path or POLITICAL_DB_PATH
        self.conn = None
        self._ensure_data_dir()
        self._connect()
        self._create_tables()

    def _ensure_data_dir(self):
        """Ensure data directory exists"""
        DATA_DIR.mkdir(parents=True, exist_ok=True)

    def _connect(self):
        """Connect to SQLite database"""
        try:
            # check_same_thread=False allows connection to be used across threads (safe for read operations)
            self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
            self.conn.row_factory = sqlite3.Row
            logger.info(f"Connected to political trades database: {self.db_path}")
        except sqlite3.Error as e:
            logger.error(f"Error connecting to database: {e}")
            raise

    def _create_tables(self):
        """Create database tables if they don't exist"""
        try:
            cursor = self.conn.cursor()

            # Congressional trades table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS congressional_trades (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    politician_name TEXT NOT NULL,
                    office TEXT,
                    party TEXT,
                    state TEXT,
                    ticker TEXT NOT NULL,
                    company TEXT,
                    transaction_type TEXT NOT NULL,
                    transaction_date DATE NOT NULL,
                    filed_date DATE,
                    amount_min REAL,
                    amount_max REAL,
                    amount_range TEXT,
                    asset_type TEXT,
                    comment TEXT,
                    source_url TEXT,
                    scraped_at TIMESTAMP NOT NULL,
                    UNIQUE(politician_name, ticker, transaction_date, transaction_type)
                )
            ''')

            # 13F institutional holdings table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS institutional_13f (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    filer_name TEXT NOT NULL,
                    filer_cik TEXT NOT NULL,
                    filing_date DATE NOT NULL,
                    period_of_report DATE NOT NULL,
                    ticker TEXT NOT NULL,
                    company_name TEXT,
                    shares BIGINT,
                    value_usd BIGINT,
                    share_change BIGINT,
                    percent_change REAL,
                    percent_of_portfolio REAL,
                    sec_filing_url TEXT,
                    scraped_at TIMESTAMP NOT NULL,
                    UNIQUE(filer_cik, ticker, period_of_report)
                )
            ''')

            # Insider Form 4 trades table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS insider_form4 (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    insider_name TEXT NOT NULL,
                    insider_title TEXT,
                    company_name TEXT NOT NULL,
                    ticker TEXT NOT NULL,
                    transaction_date DATE NOT NULL,
                    filed_date DATE,
                    transaction_type TEXT NOT NULL,
                    shares BIGINT,
                    price_per_share REAL,
                    total_value REAL,
                    shares_owned_after BIGINT,
                    is_direct BOOLEAN,
                    sec_filing_url TEXT,
                    scraped_at TIMESTAMP NOT NULL,
                    UNIQUE(insider_name, ticker, transaction_date, transaction_type, shares)
                )
            ''')

            # Lobbying data table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS lobbying (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ticker TEXT NOT NULL,
                    company_name TEXT,
                    client TEXT NOT NULL,
                    amount REAL,
                    report_year INTEGER,
                    report_quarter TEXT,
                    issue_description TEXT,
                    lobbyist TEXT,
                    scraped_at TIMESTAMP NOT NULL,
                    UNIQUE(ticker, client, report_year, report_quarter)
                )
            ''')

            # Government contracts table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS gov_contracts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ticker TEXT NOT NULL,
                    company_name TEXT,
                    agency TEXT,
                    contract_value REAL,
                    quarter INTEGER,
                    year INTEGER,
                    award_date DATE,
                    description TEXT,
                    contract_type TEXT,
                    scraped_at TIMESTAMP NOT NULL,
                    UNIQUE(ticker, contract_value, quarter, year)
                )
            ''')

            # Wikipedia page views (sentiment indicator)
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS wikipedia_views (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ticker TEXT NOT NULL,
                    date DATE NOT NULL,
                    views INTEGER,
                    rank INTEGER,
                    scraped_at TIMESTAMP NOT NULL,
                    UNIQUE(ticker, date)
                )
            ''')

            # Cached politician returns (to avoid recalculating every time)
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS politician_returns_cache (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    politician_name TEXT NOT NULL,
                    ticker TEXT NOT NULL,
                    party TEXT,
                    office TEXT,
                    buy_date DATE NOT NULL,
                    sell_date DATE NOT NULL,
                    buy_price REAL,
                    sell_price REAL,
                    return_pct REAL,
                    buy_amount_min REAL,
                    buy_amount_max REAL,
                    sell_amount_min REAL,
                    sell_amount_max REAL,
                    estimated_profit REAL,
                    buy_filing_delay INTEGER,
                    sell_filing_delay INTEGER,
                    holding_period_days INTEGER,
                    calculated_at TIMESTAMP NOT NULL,
                    UNIQUE(politician_name, ticker, buy_date, sell_date)
                )
            ''')

            # Cached open positions (current unrealized P&L)
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS open_positions_cache (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    politician_name TEXT NOT NULL,
                    ticker TEXT NOT NULL,
                    party TEXT,
                    office TEXT,
                    buy_date DATE NOT NULL,
                    buy_price REAL,
                    current_price REAL,
                    unrealized_return_pct REAL,
                    amount_min REAL,
                    amount_max REAL,
                    unrealized_profit REAL,
                    buy_filing_delay INTEGER,
                    days_held INTEGER,
                    last_updated TIMESTAMP NOT NULL,
                    UNIQUE(politician_name, ticker, buy_date)
                )
            ''')

            # Create indexes for faster queries
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_congress_politician ON congressional_trades(politician_name)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_congress_ticker ON congressional_trades(ticker)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_congress_date ON congressional_trades(transaction_date)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_congress_type ON congressional_trades(transaction_type)')

            cursor.execute('CREATE INDEX IF NOT EXISTS idx_13f_filer ON institutional_13f(filer_name)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_13f_ticker ON institutional_13f(ticker)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_13f_date ON institutional_13f(period_of_report)')

            cursor.execute('CREATE INDEX IF NOT EXISTS idx_insider_name ON insider_form4(insider_name)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_insider_ticker ON insider_form4(ticker)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_insider_date ON insider_form4(transaction_date)')

            cursor.execute('CREATE INDEX IF NOT EXISTS idx_lobbying_ticker ON lobbying(ticker)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_lobbying_client ON lobbying(client)')

            cursor.execute('CREATE INDEX IF NOT EXISTS idx_contracts_ticker ON gov_contracts(ticker)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_contracts_agency ON gov_contracts(agency)')

            cursor.execute('CREATE INDEX IF NOT EXISTS idx_wiki_ticker ON wikipedia_views(ticker)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_wiki_date ON wikipedia_views(date)')

            cursor.execute('CREATE INDEX IF NOT EXISTS idx_returns_politician ON politician_returns_cache(politician_name)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_returns_ticker ON politician_returns_cache(ticker)')

            cursor.execute('CREATE INDEX IF NOT EXISTS idx_open_positions_politician ON open_positions_cache(politician_name)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_open_positions_ticker ON open_positions_cache(ticker)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_open_positions_updated ON open_positions_cache(last_updated)')

            self.conn.commit()
            logger.info("Political trades database tables created successfully")

        except sqlite3.Error as e:
            logger.error(f"Error creating tables: {e}")
            raise

    def insert_congressional_trades(self, df: pd.DataFrame) -> int:
        """Insert congressional trade data"""
        try:
            cursor = self.conn.cursor()
            count = 0

            for _, row in df.iterrows():
                try:
                    # Get scraped_at and convert pandas Timestamp to datetime
                    scraped_at = row.get('scraped_at', datetime.now())
                    if hasattr(scraped_at, 'to_pydatetime'):
                        scraped_at = scraped_at.to_pydatetime()

                    cursor.execute('''
                        INSERT OR IGNORE INTO congressional_trades
                        (politician_name, office, party, state, ticker, company, transaction_type,
                         transaction_date, filed_date, amount_min, amount_max, amount_range,
                         asset_type, comment, source_url, scraped_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (
                        row.get('politician_name'),
                        row.get('office'),
                        row.get('party'),
                        row.get('state'),
                        row.get('ticker'),
                        row.get('company'),
                        row.get('transaction_type'),
                        row.get('transaction_date'),
                        row.get('filed_date'),
                        row.get('amount_min'),
                        row.get('amount_max'),
                        row.get('amount_range'),
                        row.get('asset_type'),
                        row.get('comment'),
                        row.get('source_url'),
                        scraped_at
                    ))
                    count += cursor.rowcount
                except sqlite3.Error as e:
                    logger.warning(f"Error inserting congressional trade: {e}")

            self.conn.commit()
            logger.info(f"Inserted {count} congressional trades")
            return count

        except Exception as e:
            logger.error(f"Error inserting congressional trade data: {e}")
            self.conn.rollback()
            return 0

    def insert_13f_holdings(self, df: pd.DataFrame) -> int:
        """Insert 13F institutional holdings data"""
        try:
            cursor = self.conn.cursor()
            count = 0

            for _, row in df.iterrows():
                try:
                    # Get scraped_at and convert pandas Timestamp to datetime
                    scraped_at = row.get('scraped_at', datetime.now())
                    if hasattr(scraped_at, 'to_pydatetime'):
                        scraped_at = scraped_at.to_pydatetime()

                    cursor.execute('''
                        INSERT OR IGNORE INTO institutional_13f
                        (filer_name, filer_cik, filing_date, period_of_report, ticker, company_name,
                         shares, value_usd, share_change, percent_change, percent_of_portfolio,
                         sec_filing_url, scraped_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (
                        row.get('filer_name'),
                        row.get('filer_cik'),
                        row.get('filing_date'),
                        row.get('period_of_report'),
                        row.get('ticker'),
                        row.get('company_name'),
                        row.get('shares'),
                        row.get('value_usd'),
                        row.get('share_change'),
                        row.get('percent_change'),
                        row.get('percent_of_portfolio'),
                        row.get('sec_filing_url'),
                        scraped_at
                    ))
                    count += cursor.rowcount
                except sqlite3.Error as e:
                    logger.warning(f"Error inserting 13F holding: {e}")

            self.conn.commit()
            logger.info(f"Inserted {count} 13F holdings")
            return count

        except Exception as e:
            logger.error(f"Error inserting 13F data: {e}")
            self.conn.rollback()
            return 0

    def insert_lobbying_data(self, df: pd.DataFrame) -> int:
        """Insert lobbying data"""
        try:
            cursor = self.conn.cursor()
            count = 0

            for _, row in df.iterrows():
                try:
                    scraped_at = row.get('scraped_at', datetime.now())
                    if hasattr(scraped_at, 'to_pydatetime'):
                        scraped_at = scraped_at.to_pydatetime()

                    cursor.execute('''
                        INSERT OR IGNORE INTO lobbying
                        (ticker, company_name, client, amount, report_year, report_quarter,
                         issue_description, lobbyist, scraped_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (
                        row.get('ticker'),
                        row.get('company_name'),
                        row.get('client'),
                        row.get('amount'),
                        row.get('report_year'),
                        row.get('report_quarter'),
                        row.get('issue_description'),
                        row.get('lobbyist'),
                        scraped_at
                    ))
                    count += cursor.rowcount
                except sqlite3.Error as e:
                    logger.warning(f"Error inserting lobbying data: {e}")

            self.conn.commit()
            logger.info(f"Inserted {count} lobbying records")
            return count

        except Exception as e:
            logger.error(f"Error inserting lobbying data: {e}")
            self.conn.rollback()
            return 0

    def insert_gov_contracts(self, df: pd.DataFrame) -> int:
        """Insert government contracts data"""
        try:
            cursor = self.conn.cursor()
            count = 0

            for _, row in df.iterrows():
                try:
                    scraped_at = row.get('scraped_at', datetime.now())
                    if hasattr(scraped_at, 'to_pydatetime'):
                        scraped_at = scraped_at.to_pydatetime()

                    cursor.execute('''
                        INSERT OR IGNORE INTO gov_contracts
                        (ticker, company_name, agency, contract_value, quarter, year,
                         award_date, description, contract_type, scraped_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (
                        row.get('ticker'),
                        row.get('company_name'),
                        row.get('agency'),
                        row.get('contract_value'),
                        row.get('quarter'),
                        row.get('year'),
                        row.get('award_date'),
                        row.get('description'),
                        row.get('contract_type'),
                        scraped_at
                    ))
                    count += cursor.rowcount
                except sqlite3.Error as e:
                    logger.warning(f"Error inserting contract: {e}")

            self.conn.commit()
            logger.info(f"Inserted {count} government contracts")
            return count

        except Exception as e:
            logger.error(f"Error inserting contract data: {e}")
            self.conn.rollback()
            return 0

    def insert_insider_trades(self, df: pd.DataFrame) -> int:
        """Insert insider trading data"""
        try:
            cursor = self.conn.cursor()
            count = 0

            for _, row in df.iterrows():
                try:
                    scraped_at = row.get('scraped_at', datetime.now())
                    if hasattr(scraped_at, 'to_pydatetime'):
                        scraped_at = scraped_at.to_pydatetime()

                    cursor.execute('''
                        INSERT OR IGNORE INTO insider_form4
                        (insider_name, insider_title, company_name, ticker, transaction_date,
                         filed_date, transaction_type, shares, price_per_share, total_value,
                         shares_owned_after, is_direct, sec_filing_url, scraped_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (
                        row.get('insider_name'),
                        row.get('insider_title'),
                        row.get('company_name'),
                        row.get('ticker'),
                        row.get('transaction_date'),
                        row.get('filed_date'),
                        row.get('transaction_type'),
                        row.get('shares'),
                        row.get('price_per_share'),
                        row.get('total_value'),
                        row.get('shares_owned_after'),
                        row.get('is_direct'),
                        row.get('sec_filing_url'),
                        scraped_at
                    ))
                    count += cursor.rowcount
                except sqlite3.Error as e:
                    logger.warning(f"Error inserting insider trade: {e}")

            self.conn.commit()
            logger.info(f"Inserted {count} insider trades")
            return count

        except Exception as e:
            logger.error(f"Error inserting insider trade data: {e}")
            self.conn.rollback()
            return 0

    def get_recent_congressional_trades(self, days: int = 30, limit: int = 100) -> pd.DataFrame:
        """Get recent congressional trades"""
        try:
            cutoff = datetime.now() - timedelta(days=days)
            query = '''
                SELECT * FROM congressional_trades
                WHERE transaction_date >= ?
                ORDER BY transaction_date DESC, filed_date DESC
                LIMIT ?
            '''
            return pd.read_sql_query(query, self.conn, params=(cutoff, limit))
        except Exception as e:
            logger.error(f"Error getting congressional trades: {e}")
            return pd.DataFrame()

    def get_trades_by_politician(self, politician_name: str, days: int = 365) -> pd.DataFrame:
        """Get trades for specific politician"""
        try:
            cutoff = datetime.now() - timedelta(days=days)
            query = '''
                SELECT * FROM congressional_trades
                WHERE politician_name LIKE ? AND transaction_date >= ?
                ORDER BY transaction_date DESC
            '''
            return pd.read_sql_query(query, self.conn, params=(f'%{politician_name}%', cutoff))
        except Exception as e:
            logger.error(f"Error getting politician trades: {e}")
            return pd.DataFrame()

    def get_most_traded_tickers_congress(self, days: int = 30, limit: int = 20) -> pd.DataFrame:
        """Get most traded tickers by congress members"""
        try:
            cutoff = datetime.now() - timedelta(days=days)
            query = '''
                SELECT ticker, company, COUNT(*) as trade_count,
                       SUM(CASE WHEN transaction_type IN ('purchase', 'buy') THEN 1 ELSE 0 END) as buys,
                       SUM(CASE WHEN transaction_type IN ('sale', 'sell') THEN 1 ELSE 0 END) as sells
                FROM congressional_trades
                WHERE transaction_date >= ?
                GROUP BY ticker
                ORDER BY trade_count DESC
                LIMIT ?
            '''
            return pd.read_sql_query(query, self.conn, params=(cutoff, limit))
        except Exception as e:
            logger.error(f"Error getting most traded tickers: {e}")
            return pd.DataFrame()

    def get_13f_holdings_by_filer(self, filer_name: str, latest_only: bool = True) -> pd.DataFrame:
        """Get 13F holdings for a specific filer"""
        try:
            if latest_only:
                query = '''
                    SELECT * FROM institutional_13f
                    WHERE filer_name LIKE ?
                    AND period_of_report = (
                        SELECT MAX(period_of_report) FROM institutional_13f WHERE filer_name LIKE ?
                    )
                    ORDER BY value_usd DESC
                '''
                return pd.read_sql_query(query, self.conn, params=(f'%{filer_name}%', f'%{filer_name}%'))
            else:
                query = '''
                    SELECT * FROM institutional_13f
                    WHERE filer_name LIKE ?
                    ORDER BY period_of_report DESC, value_usd DESC
                '''
                return pd.read_sql_query(query, self.conn, params=(f'%{filer_name}%',))
        except Exception as e:
            logger.error(f"Error getting 13F holdings: {e}")
            return pd.DataFrame()

    def get_database_stats(self) -> Dict:
        """Get statistics about the political trades database"""
        try:
            cursor = self.conn.cursor()

            stats = {
                'total_congressional_trades': cursor.execute('SELECT COUNT(*) FROM congressional_trades').fetchone()[0],
                'total_13f_holdings': cursor.execute('SELECT COUNT(*) FROM institutional_13f').fetchone()[0],
                'unique_politicians': cursor.execute('SELECT COUNT(DISTINCT politician_name) FROM congressional_trades').fetchone()[0],
                'unique_filers': cursor.execute('SELECT COUNT(DISTINCT filer_name) FROM institutional_13f').fetchone()[0],
                'database_size_mb': self.db_path.stat().st_size / (1024 * 1024) if self.db_path.exists() else 0
            }

            return stats

        except Exception as e:
            logger.error(f"Error getting database stats: {e}")
            return {}

    def close(self):
        """Close database connection"""
        if self.conn:
            self.conn.close()
            logger.info("Political trades database connection closed")


def main():
    """Test database operations"""
    db = PoliticalTradesDatabase()

    print("\n" + "="*60)
    print("POLITICAL TRADES DATABASE TEST")
    print("="*60 + "\n")

    stats = db.get_database_stats()
    print("Database Statistics:")
    for key, value in stats.items():
        print(f"  {key}: {value}")

    db.close()


if __name__ == '__main__':
    main()
