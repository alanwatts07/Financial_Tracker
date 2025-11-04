"""
Database operations for Finviz Tracker
Handles SQLite database creation, insertion, and queries
"""
import sqlite3
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Tuple
import pandas as pd
import sys
sys.path.append('..')
from config import DB_PATH, DATA_DIR

logger = logging.getLogger(__name__)


class FinvizDatabase:
    """SQLite database manager for Finviz tracker data"""

    def __init__(self, db_path: str = None):
        """
        Initialize database connection

        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = db_path or DB_PATH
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
            self.conn.row_factory = sqlite3.Row  # Enable column access by name
            logger.info(f"Connected to database: {self.db_path}")
        except sqlite3.Error as e:
            logger.error(f"Error connecting to database: {e}")
            raise

    def _create_tables(self):
        """Create database tables if they don't exist"""
        try:
            cursor = self.conn.cursor()

            # Sector performance table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS sector_snapshots (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    performance_1d REAL,
                    performance_1w REAL,
                    performance_1m REAL,
                    performance_3m REAL,
                    performance_6m REAL,
                    performance_1y REAL,
                    performance_ytd REAL,
                    timestamp TIMESTAMP NOT NULL,
                    UNIQUE(name, timestamp)
                )
            ''')

            # Stock snapshots table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS stock_snapshots (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ticker TEXT NOT NULL,
                    company TEXT,
                    sector TEXT,
                    industry TEXT,
                    country TEXT,
                    market_cap TEXT,
                    pe_ratio TEXT,
                    price REAL,
                    change_pct REAL,
                    volume INTEGER,
                    mover_type TEXT NOT NULL,
                    timestamp TIMESTAMP NOT NULL,
                    UNIQUE(ticker, mover_type, timestamp)
                )
            ''')

            # Market summary table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS market_summary (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    date DATE NOT NULL UNIQUE,
                    sectors_up INTEGER,
                    sectors_down INTEGER,
                    strongest_sector TEXT,
                    strongest_performance REAL,
                    weakest_sector TEXT,
                    weakest_performance REAL,
                    avg_sector_performance REAL,
                    total_gainers INTEGER,
                    total_losers INTEGER,
                    total_unusual_volume INTEGER,
                    total_most_active INTEGER,
                    timestamp TIMESTAMP NOT NULL
                )
            ''')

            # Create indexes for faster queries
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_sector_timestamp ON sector_snapshots(timestamp)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_sector_name ON sector_snapshots(name)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_stock_timestamp ON stock_snapshots(timestamp)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_stock_ticker ON stock_snapshots(ticker)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_stock_sector ON stock_snapshots(sector)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_stock_mover_type ON stock_snapshots(mover_type)')

            self.conn.commit()
            logger.info("Database tables created successfully")

        except sqlite3.Error as e:
            logger.error(f"Error creating tables: {e}")
            raise

    def insert_sector_data(self, df: pd.DataFrame) -> int:
        """
        Insert sector performance data

        Args:
            df: DataFrame with sector data

        Returns:
            Number of rows inserted
        """
        try:
            cursor = self.conn.cursor()
            count = 0

            for _, row in df.iterrows():
                try:
                    cursor.execute('''
                        INSERT OR IGNORE INTO sector_snapshots
                        (name, performance_1d, performance_1w, performance_1m,
                         performance_3m, performance_6m, performance_1y, performance_ytd, timestamp)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (
                        row.get('name', row.get('Name', '')),
                        row.get('performance_1d', row.get('Day', None)),
                        row.get('performance_1w', row.get('Week', None)),
                        row.get('performance_1m', row.get('Month', None)),
                        row.get('performance_3m', row.get('3Month', None)),
                        row.get('performance_6m', row.get('6Month', None)),
                        row.get('performance_1y', row.get('Year', None)),
                        row.get('performance_ytd', row.get('YTD', None)),
                        row.get('timestamp', datetime.now())
                    ))
                    count += cursor.rowcount
                except sqlite3.Error as e:
                    logger.warning(f"Error inserting sector row: {e}")

            self.conn.commit()
            logger.info(f"Inserted {count} sector snapshots")
            return count

        except Exception as e:
            logger.error(f"Error inserting sector data: {e}")
            self.conn.rollback()
            return 0

    def insert_stock_data(self, df: pd.DataFrame, mover_type: str) -> int:
        """
        Insert stock data

        Args:
            df: DataFrame with stock data
            mover_type: Type of mover ('gainers', 'losers', 'active', 'unusual')

        Returns:
            Number of rows inserted
        """
        try:
            cursor = self.conn.cursor()
            count = 0

            for _, row in df.iterrows():
                try:
                    # Get timestamp and convert pandas Timestamp to datetime
                    ts = row.get('timestamp', datetime.now())
                    if hasattr(ts, 'to_pydatetime'):
                        ts = ts.to_pydatetime()

                    cursor.execute('''
                        INSERT OR IGNORE INTO stock_snapshots
                        (ticker, company, sector, industry, country, market_cap,
                         pe_ratio, price, change_pct, volume, mover_type, timestamp)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (
                        row.get('Ticker', row.get('ticker', '')),
                        row.get('Company', row.get('company', '')),
                        row.get('Sector', row.get('sector', '')),
                        row.get('Industry', row.get('industry', '')),
                        row.get('Country', row.get('country', '')),
                        row.get('Market Cap', row.get('market_cap', '')),
                        row.get('P/E', row.get('pe_ratio', '')),
                        row.get('Price', row.get('price', None)),
                        row.get('Change', row.get('change_pct', None)),
                        row.get('Volume', row.get('volume', None)),
                        mover_type,
                        ts
                    ))
                    count += cursor.rowcount
                except sqlite3.Error as e:
                    logger.warning(f"Error inserting stock row: {e}")

            self.conn.commit()
            logger.info(f"Inserted {count} {mover_type} stock snapshots")
            return count

        except Exception as e:
            logger.error(f"Error inserting stock data: {e}")
            self.conn.rollback()
            return 0

    def get_latest_sector_data(self) -> pd.DataFrame:
        """Get the most recent sector performance data"""
        try:
            query = '''
                SELECT * FROM sector_snapshots
                WHERE timestamp = (SELECT MAX(timestamp) FROM sector_snapshots)
                ORDER BY performance_1d DESC
            '''
            return pd.read_sql_query(query, self.conn)
        except Exception as e:
            logger.error(f"Error getting latest sector data: {e}")
            return pd.DataFrame()

    def get_sector_history(self, sector_name: str, days: int = 30) -> pd.DataFrame:
        """
        Get historical performance for a specific sector

        Args:
            sector_name: Name of the sector
            days: Number of days of history

        Returns:
            DataFrame with historical data
        """
        try:
            cutoff = datetime.now() - timedelta(days=days)
            query = '''
                SELECT * FROM sector_snapshots
                WHERE name = ? AND timestamp >= ?
                ORDER BY timestamp ASC
            '''
            return pd.read_sql_query(query, self.conn, params=(sector_name, cutoff))
        except Exception as e:
            logger.error(f"Error getting sector history: {e}")
            return pd.DataFrame()

    def get_latest_movers(self, mover_type: str, limit: int = 20) -> pd.DataFrame:
        """Get the most recent movers of a specific type"""
        try:
            query = '''
                SELECT * FROM stock_snapshots
                WHERE mover_type = ?
                AND timestamp = (SELECT MAX(timestamp) FROM stock_snapshots WHERE mover_type = ?)
                ORDER BY change_pct DESC
                LIMIT ?
            '''
            return pd.read_sql_query(query, self.conn, params=(mover_type, mover_type, limit))
        except Exception as e:
            logger.error(f"Error getting latest movers: {e}")
            return pd.DataFrame()

    def get_sector_movers(self, sector: str, days: int = 1) -> pd.DataFrame:
        """
        Get all movers for a specific sector

        Args:
            sector: Sector name
            days: Number of days to look back

        Returns:
            DataFrame with sector movers
        """
        try:
            cutoff = datetime.now() - timedelta(days=days)
            query = '''
                SELECT * FROM stock_snapshots
                WHERE sector LIKE ? AND timestamp >= ?
                ORDER BY timestamp DESC, change_pct DESC
            '''
            return pd.read_sql_query(query, self.conn, params=(f'%{sector}%', cutoff))
        except Exception as e:
            logger.error(f"Error getting sector movers: {e}")
            return pd.DataFrame()

    def get_unusual_volume_by_sector(self, days: int = 1) -> pd.DataFrame:
        """Get unusual volume stocks grouped by sector"""
        try:
            cutoff = datetime.now() - timedelta(days=days)
            query = '''
                SELECT sector, COUNT(*) as stock_count, AVG(volume) as avg_volume
                FROM stock_snapshots
                WHERE mover_type = 'unusual' AND timestamp >= ?
                GROUP BY sector
                ORDER BY stock_count DESC
            '''
            return pd.read_sql_query(query, self.conn, params=(cutoff,))
        except Exception as e:
            logger.error(f"Error getting unusual volume by sector: {e}")
            return pd.DataFrame()

    def get_database_stats(self) -> Dict:
        """Get statistics about the database"""
        try:
            cursor = self.conn.cursor()

            stats = {
                'total_sector_snapshots': cursor.execute('SELECT COUNT(*) FROM sector_snapshots').fetchone()[0],
                'total_stock_snapshots': cursor.execute('SELECT COUNT(*) FROM stock_snapshots').fetchone()[0],
                'unique_tickers': cursor.execute('SELECT COUNT(DISTINCT ticker) FROM stock_snapshots').fetchone()[0],
                'unique_sectors': cursor.execute('SELECT COUNT(DISTINCT name) FROM sector_snapshots').fetchone()[0],
                'oldest_data': cursor.execute('SELECT MIN(timestamp) FROM sector_snapshots').fetchone()[0],
                'newest_data': cursor.execute('SELECT MAX(timestamp) FROM sector_snapshots').fetchone()[0],
                'database_size_mb': self.db_path.stat().st_size / (1024 * 1024) if self.db_path.exists() else 0
            }

            return stats

        except Exception as e:
            logger.error(f"Error getting database stats: {e}")
            return {}

    def cleanup_old_data(self, days_to_keep: int = 90):
        """
        Remove data older than specified days

        Args:
            days_to_keep: Number of days of data to retain
        """
        try:
            cutoff = datetime.now() - timedelta(days=days_to_keep)
            cursor = self.conn.cursor()

            cursor.execute('DELETE FROM sector_snapshots WHERE timestamp < ?', (cutoff,))
            sectors_deleted = cursor.rowcount

            cursor.execute('DELETE FROM stock_snapshots WHERE timestamp < ?', (cutoff,))
            stocks_deleted = cursor.rowcount

            self.conn.commit()
            logger.info(f"Cleanup complete: {sectors_deleted} sector snapshots, {stocks_deleted} stock snapshots removed")

        except Exception as e:
            logger.error(f"Error cleaning up old data: {e}")
            self.conn.rollback()

    def close(self):
        """Close database connection"""
        if self.conn:
            self.conn.close()
            logger.info("Database connection closed")


def main():
    """Test database operations"""
    db = FinvizDatabase()

    print("\n" + "="*60)
    print("DATABASE TEST")
    print("="*60 + "\n")

    # Get database stats
    stats = db.get_database_stats()
    print("Database Statistics:")
    for key, value in stats.items():
        print(f"  {key}: {value}")

    db.close()


if __name__ == '__main__':
    main()
