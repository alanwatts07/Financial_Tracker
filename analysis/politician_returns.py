"""
Politician Trading Performance Analysis

This module analyzes politician trading returns by matching buy/sell pairs,
fetching historical prices, and calculating profit/loss.
"""

import sqlite3
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Tuple
import yfinance as yf
import pandas as pd
from collections import defaultdict
import time


def get_paired_trades(db_path: str, politician_name: Optional[str] = None) -> List[Dict]:
    """
    Find buy/sell pairs for the same politician + ticker combination

    Args:
        db_path: Path to SQLite database
        politician_name: Optional filter for specific politician

    Returns:
        List of dicts containing paired trade information
    """
    conn = sqlite3.connect(db_path, check_same_thread=False)
    cursor = conn.cursor()

    # Query to find politicians with both buys and sells
    query = """
    SELECT
        politician_name,
        ticker,
        transaction_type,
        transaction_date,
        filed_date,
        amount_min,
        amount_max,
        amount_range,
        party,
        office
    FROM congressional_trades
    WHERE ticker IN (
        SELECT ticker
        FROM congressional_trades
        WHERE politician_name = ct.politician_name
        GROUP BY ticker
        HAVING
            SUM(CASE WHEN transaction_type LIKE 'purchase%' THEN 1 ELSE 0 END) > 0
            AND SUM(CASE WHEN transaction_type LIKE 'sale%' THEN 1 ELSE 0 END) > 0
    )
    """

    if politician_name:
        query += " AND politician_name = ?"
        cursor.execute(query.replace("ct.politician_name", "?"), (politician_name, politician_name))
    else:
        query = query.replace("ct.politician_name", "politician_name")
        cursor.execute(query)

    trades = []
    for row in cursor.fetchall():
        trades.append({
            'politician_name': row[0],
            'ticker': row[1],
            'transaction_type': row[2],
            'transaction_date': row[3],
            'filed_date': row[4],
            'amount_min': row[5],
            'amount_max': row[6],
            'amount_range': row[7],
            'party': row[8],
            'office': row[9]
        })

    conn.close()
    return trades


def match_buy_sell_pairs(trades: List[Dict]) -> List[Dict]:
    """
    Match buy and sell transactions to create roundtrip trades
    Uses FIFO (First In First Out) matching

    Args:
        trades: List of trade dicts

    Returns:
        List of matched pair dicts with buy and sell information
    """
    # Group by politician and ticker
    grouped = defaultdict(lambda: {'buys': [], 'sells': []})

    for trade in trades:
        key = (trade['politician_name'], trade['ticker'])
        if 'purchase' in trade['transaction_type'].lower():
            grouped[key]['buys'].append(trade)
        elif 'sale' in trade['transaction_type'].lower():
            grouped[key]['sells'].append(trade)

    # Match pairs using FIFO
    pairs = []
    for (politician, ticker), transactions in grouped.items():
        # Sort by date
        buys = sorted(transactions['buys'], key=lambda x: x['transaction_date'])
        sells = sorted(transactions['sells'], key=lambda x: x['transaction_date'])

        # Match buys to subsequent sells
        for buy in buys:
            buy_date = datetime.fromisoformat(buy['transaction_date'])

            for sell in sells:
                sell_date = datetime.fromisoformat(sell['transaction_date'])

                # Only match if sell comes after buy
                if sell_date > buy_date:
                    pairs.append({
                        'politician_name': politician,
                        'ticker': ticker,
                        'party': buy.get('party'),
                        'office': buy.get('office'),
                        'buy_date': buy['transaction_date'],
                        'sell_date': sell['transaction_date'],
                        'buy_amount_min': buy['amount_min'],
                        'buy_amount_max': buy['amount_max'],
                        'sell_amount_min': sell['amount_min'],
                        'sell_amount_max': sell['amount_max'],
                        'buy_filed_date': buy['filed_date'],
                        'sell_filed_date': sell['filed_date'],
                        'holding_period_days': (sell_date - buy_date).days
                    })
                    break  # FIFO - match to first available sell

    return pairs


# Cache of known delisted/invalid tickers to skip
_DELISTED_CACHE = set()

def fetch_historical_price(ticker: str, date: str, max_retries: int = 3) -> Optional[float]:
    """
    Fetch historical closing price for a ticker on a specific date with rate limiting

    Args:
        ticker: Stock ticker symbol
        date: Date string in ISO format (YYYY-MM-DD)
        max_retries: Maximum number of retry attempts

    Returns:
        Closing price or None if not available
    """
    # Skip known delisted tickers immediately
    if ticker in _DELISTED_CACHE:
        return None

    for attempt in range(max_retries):
        try:
            # Add delay to avoid rate limiting (500ms between requests)
            if attempt > 0:
                time.sleep(2 ** attempt)  # Exponential backoff: 1s, 2s, 4s
            else:
                time.sleep(0.5)  # Base delay

            stock = yf.Ticker(ticker)
            date_obj = datetime.fromisoformat(date)

            # Fetch data for a week around the date to handle weekends/holidays
            start_date = (date_obj - timedelta(days=7)).strftime('%Y-%m-%d')
            end_date = (date_obj + timedelta(days=7)).strftime('%Y-%m-%d')

            hist = stock.history(start=start_date, end=end_date)

            if hist.empty:
                return None

            # Try to get exact date first
            if date in hist.index.strftime('%Y-%m-%d').tolist():
                return hist.loc[hist.index.strftime('%Y-%m-%d') == date, 'Close'].iloc[0]

            # If exact date not available, get closest date
            hist.index = pd.to_datetime(hist.index)
            closest_idx = (hist.index - pd.to_datetime(date)).abs().argmin()
            return hist.iloc[closest_idx]['Close']

        except Exception as e:
            error_msg = str(e)

            # Check for delisted ticker - skip immediately
            if 'possibly delisted' in error_msg or 'no timezone found' in error_msg or 'no price data found' in error_msg:
                _DELISTED_CACHE.add(ticker)
                return None

            # Rate limiting - retry with backoff
            if 'Too Many Requests' in error_msg or 'Rate limit' in error_msg:
                if attempt < max_retries - 1:
                    # Rate limited - wait longer before retry
                    wait_time = 5 * (2 ** attempt)  # 5s, 10s, 20s
                    print(f"  ⏳ Rate limited on {ticker}, waiting {wait_time}s before retry {attempt + 1}/{max_retries}...")
                    time.sleep(wait_time)
                    continue

            # Other error - don't retry
            return None

    return None


def calculate_return(buy_price: float, sell_price: float) -> float:
    """
    Calculate percentage return

    Args:
        buy_price: Purchase price
        sell_price: Sale price

    Returns:
        Return percentage
    """
    if buy_price == 0:
        return 0.0
    return ((sell_price - buy_price) / buy_price) * 100


def calculate_pair_returns(pairs: List[Dict], db_path: str) -> List[Dict]:
    """
    Calculate returns for each matched buy/sell pair with caching

    Args:
        pairs: List of matched pair dicts
        db_path: Path to database for caching

    Returns:
        List of pairs with return calculations added
    """
    conn = sqlite3.connect(db_path, check_same_thread=False)
    cursor = conn.cursor()

    results = []
    new_calculations = []

    print(f"\n📊 Processing {len(pairs)} trade pairs...")
    cached_count = 0
    new_count = 0

    for i, pair in enumerate(pairs, 1):
        # Check cache first
        cursor.execute('''
            SELECT buy_price, sell_price, return_pct, estimated_profit,
                   buy_filing_delay, sell_filing_delay
            FROM politician_returns_cache
            WHERE politician_name = ? AND ticker = ? AND buy_date = ? AND sell_date = ?
        ''', (pair['politician_name'], pair['ticker'], pair['buy_date'], pair['sell_date']))

        cached = cursor.fetchone()

        if cached:
            # Use cached values
            cached_count += 1
            results.append({
                **pair,
                'buy_price': cached[0],
                'sell_price': cached[1],
                'return_pct': cached[2],
                'estimated_profit': cached[3],
                'buy_filing_delay': cached[4],
                'sell_filing_delay': cached[5]
            })
        else:
            # Calculate new
            new_count += 1
            if new_count % 10 == 1:
                print(f"  📈 Calculating returns... {i}/{len(pairs)} pairs processed ({cached_count} cached, {new_count} new)")

            buy_price = fetch_historical_price(pair['ticker'], pair['buy_date'])
            sell_price = fetch_historical_price(pair['ticker'], pair['sell_date'])

            if buy_price and sell_price:
                return_pct = calculate_return(buy_price, sell_price)

                # Estimate profit using amount midpoints
                buy_mid = (pair['buy_amount_min'] + pair['buy_amount_max']) / 2 if pair['buy_amount_min'] and pair['buy_amount_max'] else None
                sell_mid = (pair['sell_amount_min'] + pair['sell_amount_max']) / 2 if pair['sell_amount_min'] and pair['sell_amount_max'] else None

                estimated_profit = None
                if buy_mid and sell_mid:
                    estimated_profit = sell_mid - buy_mid

                # Calculate filing delays
                buy_delay = None
                if pair['buy_filed_date']:
                    buy_delay = (datetime.fromisoformat(pair['buy_filed_date']) -
                               datetime.fromisoformat(pair['buy_date'])).days

                sell_delay = None
                if pair['sell_filed_date']:
                    sell_delay = (datetime.fromisoformat(pair['sell_filed_date']) -
                                datetime.fromisoformat(pair['sell_date'])).days

                result = {
                    **pair,
                    'buy_price': buy_price,
                    'sell_price': sell_price,
                    'return_pct': return_pct,
                    'estimated_profit': estimated_profit,
                    'buy_filing_delay': buy_delay,
                    'sell_filing_delay': sell_delay
                }

                results.append(result)
                new_calculations.append(result)

    # Cache new calculations
    if new_calculations:
        print(f"\n💾 Caching {len(new_calculations)} new return calculations to database...")
        for calc in new_calculations:
            cursor.execute('''
                INSERT OR IGNORE INTO politician_returns_cache
                (politician_name, ticker, party, office, buy_date, sell_date,
                 buy_price, sell_price, return_pct, buy_amount_min, buy_amount_max,
                 sell_amount_min, sell_amount_max, estimated_profit, buy_filing_delay,
                 sell_filing_delay, holding_period_days, calculated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                calc['politician_name'], calc['ticker'], calc.get('party'), calc.get('office'),
                calc['buy_date'], calc['sell_date'], calc['buy_price'], calc['sell_price'],
                calc['return_pct'], calc.get('buy_amount_min'), calc.get('buy_amount_max'),
                calc.get('sell_amount_min'), calc.get('sell_amount_max'),
                calc.get('estimated_profit'), calc.get('buy_filing_delay'),
                calc.get('sell_filing_delay'), calc.get('holding_period_days'),
                datetime.now()
            ))
        conn.commit()

    print(f"✅ Finished! {len(results)} total pairs ({cached_count} from cache, {new_count} newly calculated)\n")

    conn.close()
    return results


def get_politician_performance(db_path: str, politician_name: Optional[str] = None) -> pd.DataFrame:
    """
    Get complete trading performance for politician(s) (reads from cache)

    Args:
        db_path: Path to SQLite database
        politician_name: Optional filter for specific politician

    Returns:
        DataFrame with performance metrics
    """
    try:
        conn = sqlite3.connect(db_path, check_same_thread=False)

        # Read directly from cache table
        if politician_name:
            query = 'SELECT * FROM politician_returns_cache WHERE politician_name = ? ORDER BY sell_date DESC'
            df = pd.read_sql_query(query, conn, params=(politician_name,))
        else:
            query = 'SELECT * FROM politician_returns_cache ORDER BY sell_date DESC'
            df = pd.read_sql_query(query, conn)

        conn.close()
        return df

    except Exception as e:
        print(f"Error reading performance from cache: {e}")
        return pd.DataFrame()


def get_leaderboard(db_path: str, min_trades: int = 3) -> pd.DataFrame:
    """
    Get leaderboard of politician trading performance (reads from cache)

    Args:
        db_path: Path to SQLite database
        min_trades: Minimum number of roundtrip trades required

    Returns:
        DataFrame with aggregated performance by politician
    """
    try:
        conn = sqlite3.connect(db_path, check_same_thread=False)

        # Read directly from cache table
        query = '''
            SELECT
                politician_name,
                AVG(return_pct) as avg_return,
                AVG(return_pct) as median_return,
                COUNT(*) as num_trades,
                SUM(return_pct) as total_return,
                SUM(estimated_profit) as estimated_total_profit,
                AVG(holding_period_days) as avg_holding_days,
                AVG(buy_filing_delay) as avg_buy_delay,
                AVG(sell_filing_delay) as avg_sell_delay,
                party,
                office
            FROM politician_returns_cache
            GROUP BY politician_name
            HAVING COUNT(*) >= ?
            ORDER BY AVG(return_pct) DESC
        '''

        leaderboard = pd.read_sql_query(query, conn, params=(min_trades,))
        conn.close()

        return leaderboard

    except Exception as e:
        print(f"Error reading leaderboard from cache: {e}")
        return pd.DataFrame()


def get_open_positions(db_path: str, politician_name: Optional[str] = None) -> List[Dict]:
    """
    Find open positions (buys without matching sells)

    Args:
        db_path: Path to SQLite database
        politician_name: Optional filter for specific politician

    Returns:
        List of open position dicts
    """
    conn = sqlite3.connect(db_path, check_same_thread=False)
    cursor = conn.cursor()

    # Get all purchases
    query = """
    SELECT
        politician_name,
        ticker,
        transaction_date,
        filed_date,
        amount_min,
        amount_max,
        amount_range,
        party,
        office
    FROM congressional_trades
    WHERE transaction_type LIKE 'purchase%'
    """

    params = []
    if politician_name:
        query += " AND politician_name = ?"
        params.append(politician_name)

    query += " ORDER BY transaction_date DESC"

    if params:
        cursor.execute(query, params)
    else:
        cursor.execute(query)

    purchases = []
    for row in cursor.fetchall():
        purchases.append({
            'politician_name': row[0],
            'ticker': row[1],
            'transaction_date': row[2],
            'filed_date': row[3],
            'amount_min': row[4],
            'amount_max': row[5],
            'amount_range': row[6],
            'party': row[7],
            'office': row[8]
        })

    # For each purchase, check if there's a matching or later sell
    open_positions = []
    for purchase in purchases:
        cursor.execute("""
            SELECT COUNT(*) FROM congressional_trades
            WHERE politician_name = ?
            AND ticker = ?
            AND transaction_type LIKE 'sale%'
            AND transaction_date >= ?
        """, (purchase['politician_name'], purchase['ticker'], purchase['transaction_date']))

        sell_count = cursor.fetchone()[0]

        # If no sell found, it's an open position
        if sell_count == 0:
            open_positions.append(purchase)

    conn.close()
    return open_positions


def calculate_open_position_returns(positions: List[Dict], db_path: str) -> List[Dict]:
    """
    Calculate current unrealized returns for open positions with caching (optimized with batching)

    Args:
        positions: List of open position dicts
        db_path: Path to database for caching

    Returns:
        List of positions with current price and unrealized return
    """
    conn = sqlite3.connect(db_path, check_same_thread=False)
    cursor = conn.cursor()

    results = []
    new_calculations = []

    print(f"\n📊 Processing {len(positions)} open positions...", flush=True)
    cached_count = 0
    new_count = 0

    today = datetime.now().strftime('%Y-%m-%d')

    # First pass - check cache and separate cached vs uncached
    uncached_positions = []
    for i, position in enumerate(positions, 1):
        # Check cache first (updated today)
        cursor.execute('''
            SELECT buy_price, current_price, unrealized_return_pct, unrealized_profit,
                   buy_filing_delay, days_held, last_updated, sector
            FROM open_positions_cache
            WHERE politician_name = ? AND ticker = ? AND buy_date = ?
            AND DATE(last_updated) = DATE('now')
        ''', (position['politician_name'], position['ticker'], position['transaction_date']))

        cached = cursor.fetchone()

        if cached:
            # Use cached values from today
            cached_count += 1
            results.append({
                **position,
                'buy_price': cached[0],
                'current_price': cached[1],
                'unrealized_return_pct': cached[2],
                'unrealized_profit': cached[3],
                'buy_filing_delay': cached[4],
                'days_held': cached[5],
                'last_updated': cached[6],
                'sector': cached[7]
            })
        else:
            uncached_positions.append(position)

    print(f"  ✓ Found {cached_count} positions in cache (updated today)", flush=True)
    print(f"  📈 Need to calculate {len(uncached_positions)} positions", flush=True)

    if not uncached_positions:
        conn.close()
        return results

    # Group uncached positions by ticker for batch processing
    by_ticker = defaultdict(list)
    for pos in uncached_positions:
        by_ticker[pos['ticker']].append(pos)

    unique_tickers = list(by_ticker.keys())
    print(f"  🔍 Fetching data for {len(unique_tickers)} unique tickers...\n", flush=True)

    # Fetch current price and sector once per ticker
    ticker_data = {}
    for idx, ticker in enumerate(unique_tickers, 1):
        if idx % 25 == 1 or idx == len(unique_tickers):
            print(f"  Progress: {idx}/{len(unique_tickers)} tickers processed...", flush=True)

        current_price = fetch_historical_price(ticker, today)

        # Fetch sector information
        sector = 'Unknown'
        try:
            stock = yf.Ticker(ticker)
            info = stock.info
            if info and 'sector' in info:
                sector = info.get('sector', 'Unknown')
        except:
            pass

        ticker_data[ticker] = {
            'current_price': current_price,
            'sector': sector
        }

    print(f"\n  💰 Calculating returns for all positions...", flush=True)

    # Now process each uncached position using the batched ticker data
    for position in uncached_positions:
        new_count += 1

        ticker = position['ticker']
        buy_price = fetch_historical_price(ticker, position['transaction_date'])
        current_price = ticker_data[ticker]['current_price']
        sector = ticker_data[ticker]['sector']

        if buy_price and current_price:
            unrealized_return = calculate_return(buy_price, current_price)

            # Estimate unrealized profit using amount midpoints
            buy_mid = (position['amount_min'] + position['amount_max']) / 2 if position['amount_min'] and position['amount_max'] else None
            unrealized_profit = None
            if buy_mid:
                unrealized_profit = buy_mid * (unrealized_return / 100)

            # Calculate filing delay
            buy_delay = None
            if position['filed_date']:
                buy_delay = (datetime.fromisoformat(position['filed_date']) -
                           datetime.fromisoformat(position['transaction_date'])).days

            # Days held
            days_held = (datetime.now() - datetime.fromisoformat(position['transaction_date'])).days

            result = {
                **position,
                'buy_price': buy_price,
                'current_price': current_price,
                'unrealized_return_pct': unrealized_return,
                'unrealized_profit': unrealized_profit,
                'buy_filing_delay': buy_delay,
                'days_held': days_held,
                'sector': sector,
                'last_updated': datetime.now()
            }

            results.append(result)
            new_calculations.append(result)

    # Cache new calculations
    if new_calculations:
        print(f"\n💾 Caching {len(new_calculations)} open position calculations to database...", flush=True)
        for calc in new_calculations:
            cursor.execute('''
                INSERT OR REPLACE INTO open_positions_cache
                (politician_name, ticker, party, office, buy_date, buy_price, current_price,
                 unrealized_return_pct, amount_min, amount_max, unrealized_profit,
                 buy_filing_delay, days_held, sector, last_updated)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                calc['politician_name'], calc['ticker'], calc.get('party'), calc.get('office'),
                calc['transaction_date'], calc['buy_price'], calc['current_price'],
                calc['unrealized_return_pct'], calc.get('amount_min'), calc.get('amount_max'),
                calc.get('unrealized_profit'), calc.get('buy_filing_delay'),
                calc.get('days_held'), calc.get('sector'), datetime.now()
            ))
        conn.commit()
        print(f"  ✓ Cache updated!", flush=True)

    print(f"\n✅ Finished! {len(results)} total open positions ({cached_count} from cache, {new_count} newly calculated)\n", flush=True)

    conn.close()
    return results


def get_open_positions_summary(db_path: str, politician_name: Optional[str] = None) -> pd.DataFrame:
    """
    Get summary of open positions (reads from cache)

    Args:
        db_path: Path to SQLite database
        politician_name: Optional filter for specific politician

    Returns:
        DataFrame with open positions and unrealized returns
    """
    try:
        conn = sqlite3.connect(db_path, check_same_thread=False)

        # Read directly from cache table
        if politician_name:
            query = '''
                SELECT * FROM open_positions_cache
                WHERE politician_name = ?
                ORDER BY unrealized_return_pct DESC
            '''
            df = pd.read_sql_query(query, conn, params=(politician_name,))
        else:
            query = 'SELECT * FROM open_positions_cache ORDER BY unrealized_return_pct DESC'
            df = pd.read_sql_query(query, conn)

        conn.close()
        return df

    except Exception as e:
        print(f"Error reading open positions from cache: {e}")
        return pd.DataFrame()


def flag_suspicious_timing(df: pd.DataFrame, filing_delay_threshold: int = 30) -> pd.DataFrame:
    """
    Flag trades with suspicious timing characteristics

    Args:
        df: DataFrame with trade returns
        filing_delay_threshold: Days threshold for suspicious filing delay

    Returns:
        DataFrame with suspicious flags added
    """
    if df.empty:
        return df

    df = df.copy()
    df['suspicious_flags'] = ''

    # Flag late filings
    if 'buy_filing_delay' in df.columns:
        df.loc[df['buy_filing_delay'] > filing_delay_threshold, 'suspicious_flags'] += 'Late Buy Filing; '

    if 'sell_filing_delay' in df.columns:
        df.loc[df['sell_filing_delay'] > filing_delay_threshold, 'suspicious_flags'] += 'Late Sell Filing; '

    # Flag unusually high returns (top 10%)
    if 'return_pct' in df.columns and len(df) > 0:
        top_10_threshold = df['return_pct'].quantile(0.9)
        df.loc[df['return_pct'] > top_10_threshold, 'suspicious_flags'] += 'Exceptional Return; '

    # Flag very short holding periods (< 7 days - possible insider info)
    if 'holding_period_days' in df.columns:
        df.loc[df['holding_period_days'] < 7, 'suspicious_flags'] += 'Very Short Hold; '

    # Clean up flags
    df['suspicious_flags'] = df['suspicious_flags'].str.rstrip('; ')

    return df
