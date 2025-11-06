"""
Update Committee Assignments CLI Script

Run this to refresh committee assignments from Congress
"""

from scrapers.committee_scraper import scrape_committees
from analysis.committee_conflicts import get_conflict_leaderboard
import pandas as pd

if __name__ == '__main__':
    # Step 1: Scrape latest committee assignments
    print()
    scrape_committees()

    # Step 2: Generate conflict analysis
    print()
    print("="*70)
    print("CONFLICT OF INTEREST ANALYSIS")
    print("="*70)
    print()

    db_path = 'data/political_trades.db'

    leaderboard = get_conflict_leaderboard(db_path, min_trades=10)

    if not leaderboard.empty:
        print(f"Found {len(leaderboard)} politicians with potential conflicts\n")

        # Show top 10 by conflict score
        top_conflicts = leaderboard.head(10)

        print("🔴 TOP 10 HIGHEST CONFLICT SCORES:")
        print("-" * 70)

        for idx, row in top_conflicts.iterrows():
            print(f"\n{idx+1}. {row['politician_name']}")
            print(f"   Party: {row.get('committees', [{}])[0].get('name', 'Unknown') if row.get('committees') else 'N/A'}")
            print(f"   Committees: {row['committee_count']}")
            print(f"   Total Trades: {row['total_trades']}")
            print(f"   🚨 Conflict Score: {row['conflict_score']}%")
            print(f"   Avg Return (Oversight): {row['avg_oversight_return']}%")
            print(f"   Avg Return (Non-Oversight): {row['avg_non_oversight_return']}%")
            print(f"   📊 Return Advantage: {row['return_advantage']}%")

        print("\n" + "="*70)
        print("✅ Analysis complete!")
        print("="*70)

        # Export to CSV
        export_file = 'committee_conflicts.csv'
        leaderboard.to_csv(export_file, index=False)
        print(f"\n📊 Full results exported to: {export_file}")

    else:
        print("⚠️  No conflicts detected (need sector data in cache)")
        print("Run: python precalculate_open_positions.py")

    print()
