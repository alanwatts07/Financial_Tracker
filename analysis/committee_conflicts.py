"""
Committee Conflict of Interest Analysis

Analyzes politician trading activity to detect potential conflicts of interest
when they trade stocks in sectors under their committee oversight.
"""

import sqlite3
import pandas as pd
from typing import Dict, List, Optional
from analysis.committee_sector_mapping import get_oversight_sectors, is_oversight_trade, get_committee_name


def get_politician_committees(politician_name: str, db_path: str) -> List[Dict]:
    """
    Get all committees for a politician

    Args:
        politician_name: Name of politician
        db_path: Path to database

    Returns:
        List of committee dicts
    """
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.execute('''
        SELECT committee_code, committee_name, is_chair, is_ranking_member, rank
        FROM committee_assignments
        WHERE politician_name = ?
        ORDER BY is_chair DESC, is_ranking_member DESC, rank ASC
    ''', (politician_name,))

    committees = []
    for row in cursor.fetchall():
        committees.append({
            'code': row[0],
            'name': row[1],
            'is_chair': bool(row[2]),
            'is_ranking_member': bool(row[3]),
            'rank': row[4]
        })

    conn.close()
    return committees


def analyze_politician_conflicts(politician_name: str, db_path: str) -> Optional[Dict]:
    """
    Analyze a single politician for conflicts of interest

    Args:
        politician_name: Name of politician
        db_path: Path to database

    Returns:
        Dict with conflict analysis or None if no committees/trades
    """
    # Get politician's committees
    committees = get_politician_committees(politician_name, db_path)

    if not committees:
        return None

    committee_codes = [c['code'] for c in committees]
    oversight_sectors = get_oversight_sectors(committee_codes)

    # Get all trades (from both open positions and closed trades)
    conn = sqlite3.connect(db_path)

    # Closed trades
    closed_trades_query = '''
        SELECT ticker, return_pct, estimated_profit, buy_date, sell_date,
               NULL as sector
        FROM politician_returns_cache
        WHERE politician_name = ?
    '''

    # Open positions with sector data
    open_positions_query = '''
        SELECT ticker, unrealized_return_pct as return_pct,
               unrealized_profit as estimated_profit, buy_date,
               NULL as sell_date, sector
        FROM open_positions_cache
        WHERE politician_name = ?
    '''

    closed_df = pd.read_sql_query(closed_trades_query, conn, params=(politician_name,))
    open_df = pd.read_sql_query(open_positions_query, conn, params=(politician_name,))

    conn.close()

    # For closed trades, we need to fetch sector data (this is approximate)
    # We'll use the current sector data which may not match historical
    all_trades = pd.concat([closed_df, open_df], ignore_index=True)

    if len(all_trades) == 0:
        return None

    # Calculate conflict metrics
    oversight_trades = []
    non_oversight_trades = []

    for idx, trade in all_trades.iterrows():
        sector = trade.get('sector')

        if is_oversight_trade(committee_codes, sector):
            oversight_trades.append(trade)
        else:
            non_oversight_trades.append(trade)

    total_trades = len(all_trades)
    oversight_count = len(oversight_trades)
    non_oversight_count = len(non_oversight_trades)

    # Calculate conflict score (% of trades in oversight sectors)
    conflict_score = (oversight_count / total_trades * 100) if total_trades > 0 else 0

    # Calculate average returns
    oversight_df = pd.DataFrame(oversight_trades)
    non_oversight_df = pd.DataFrame(non_oversight_trades)

    avg_oversight_return = oversight_df['return_pct'].mean() if len(oversight_df) > 0 else 0
    avg_non_oversight_return = non_oversight_df['return_pct'].mean() if len(non_oversight_df) > 0 else 0

    # Return advantage (do they perform better in oversight sectors?)
    return_advantage = avg_oversight_return - avg_non_oversight_return

    # Total estimated profits
    oversight_profit = oversight_df['estimated_profit'].sum() if len(oversight_df) > 0 else 0
    non_oversight_profit = non_oversight_df['estimated_profit'].sum() if len(non_oversight_df) > 0 else 0

    return {
        'politician_name': politician_name,
        'committees': committees,
        'committee_count': len(committees),
        'oversight_sectors': list(oversight_sectors),
        'total_trades': total_trades,
        'oversight_trades': oversight_count,
        'non_oversight_trades': non_oversight_count,
        'conflict_score': round(conflict_score, 1),
        'avg_oversight_return': round(avg_oversight_return, 2),
        'avg_non_oversight_return': round(avg_non_oversight_return, 2),
        'return_advantage': round(return_advantage, 2),
        'oversight_profit': oversight_profit,
        'non_oversight_profit': non_oversight_profit,
        'total_profit': oversight_profit + non_oversight_profit
    }


def get_conflict_leaderboard(db_path: str, min_trades: int = 10) -> pd.DataFrame:
    """
    Get leaderboard of politicians ranked by conflict score

    Args:
        db_path: Path to database
        min_trades: Minimum number of trades to be included

    Returns:
        DataFrame with conflict analysis for all politicians
    """
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # Get all politicians with committee assignments
    cursor.execute('SELECT DISTINCT politician_name FROM committee_assignments')
    politicians = [row[0] for row in cursor.fetchall()]

    conn.close()

    results = []

    for politician in politicians:
        analysis = analyze_politician_conflicts(politician, db_path)

        if analysis and analysis['total_trades'] >= min_trades:
            results.append(analysis)

    if not results:
        return pd.DataFrame()

    df = pd.DataFrame(results)

    # Sort by conflict score descending
    df = df.sort_values('conflict_score', ascending=False)

    return df


def get_committee_trading_summary(committee_code: str, db_path: str) -> Dict:
    """
    Get trading summary for all members of a committee

    Args:
        committee_code: Committee code (e.g., 'HSAS', 'SSBK')
        db_path: Path to database

    Returns:
        Dict with committee trading summary
    """
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # Get committee members
    cursor.execute('''
        SELECT politician_name, is_chair, is_ranking_member
        FROM committee_assignments
        WHERE committee_code = ?
        ORDER BY is_chair DESC, is_ranking_member DESC, rank ASC
    ''', (committee_code,))

    members = cursor.fetchall()
    conn.close()

    if not members:
        return None

    member_analyses = []

    for member_name, is_chair, is_ranking in members:
        analysis = analyze_politician_conflicts(member_name, db_path)

        if analysis:
            analysis['is_chair'] = bool(is_chair)
            analysis['is_ranking_member'] = bool(is_ranking)
            member_analyses.append(analysis)

    return {
        'committee_code': committee_code,
        'committee_name': get_committee_name(committee_code),
        'member_count': len(members),
        'members_with_trades': len(member_analyses),
        'members': member_analyses
    }


if __name__ == '__main__':
    # Test conflict analysis
    db_path = 'data/political_trades.db'

    print("="*70)
    print("COMMITTEE CONFLICT ANALYSIS TEST")
    print("="*70)

    # Test with a specific politician
    test_politician = "Tommy Tuberville"  # Known to have many trades

    print(f"\n🔍 Analyzing {test_politician}...")
    analysis = analyze_politician_conflicts(test_politician, db_path)

    if analysis:
        print(f"\nCommittees ({len(analysis['committees'])}):")
        for c in analysis['committees']:
            role = " (CHAIR)" if c['is_chair'] else " (Ranking)" if c['is_ranking_member'] else ""
            print(f"  - {c['name']}{role}")

        print(f"\nOversight Sectors: {', '.join(analysis['oversight_sectors'])}")
        print(f"\nTrades:")
        print(f"  Total: {analysis['total_trades']}")
        print(f"  In Oversight Sectors: {analysis['oversight_trades']} ({analysis['conflict_score']}%)")
        print(f"  Outside Oversight: {analysis['non_oversight_trades']}")

        print(f"\nReturns:")
        print(f"  Oversight Sectors: {analysis['avg_oversight_return']}%")
        print(f"  Non-Oversight: {analysis['avg_non_oversight_return']}%")
        print(f"  Advantage: {analysis['return_advantage']}%")

        print(f"\n💰 Conflict Score: {analysis['conflict_score']}%")

    print("\n" + "="*70)
