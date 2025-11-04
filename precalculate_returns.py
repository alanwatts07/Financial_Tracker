"""
Precalculate all politician returns and cache them
Run this in the background to avoid waiting in the dashboard
"""
import sys
from pathlib import Path

# Add parent directory to path
parent_dir = Path(__file__).parent
sys.path.insert(0, str(parent_dir))

from analysis.politician_returns import get_politician_performance

print("="*70)
print("POLITICIAN RETURNS PRECALCULATION")
print("="*70)
print("\nThis will calculate returns for ALL roundtrip trades and cache them.")
print("You can close this and check back later - results are saved to database.\n")

db_path = 'data/political_trades.db'

# This will calculate and cache all returns
df = get_politician_performance(db_path)

if not df.empty:
    print(f"\n✅ SUCCESS! Calculated returns for {len(df)} roundtrip trades")
    print(f"   Unique politicians: {df['politician_name'].nunique()}")
    print(f"\nAll results are now cached in the database.")
    print("Refresh the Performance Tracker tab to see them instantly!")
else:
    print("\n⚠️  No roundtrip trades found with available price data.")

print("\n" + "="*70)
