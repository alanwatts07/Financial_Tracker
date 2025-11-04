"""
Precalculate open positions and their current unrealized P&L
Run this to see what politicians are currently holding
"""
import sys
from pathlib import Path

# Add parent directory to path
parent_dir = Path(__file__).parent
sys.path.insert(0, str(parent_dir))

from analysis.politician_returns import get_open_positions, calculate_open_position_returns

print("="*70)
print("OPEN POSITIONS CALCULATOR")
print("="*70)
print("\nThis will find all open positions (buys without sells)")
print("and calculate their current unrealized returns.\n")

db_path = 'data/political_trades.db'

# Find all open positions
print("🔍 Finding open positions...")
open_positions = get_open_positions(db_path)

if open_positions:
    print(f"\n✅ Found {len(open_positions)} open positions!")

    # Calculate current returns
    results = calculate_open_position_returns(open_positions, db_path)

    if results:
        print(f"\n✅ SUCCESS! Calculated unrealized returns for {len(results)} open positions")

        # Show top unrealized gains
        sorted_results = sorted(results, key=lambda x: x.get('unrealized_return_pct', 0), reverse=True)

        print("\n📈 Top 10 Unrealized Gains:")
        print("-" * 70)
        for i, pos in enumerate(sorted_results[:10], 1):
            print(f"{i}. {pos['politician_name']} - ${pos['ticker']}")
            print(f"   Buy: ${pos['buy_price']:.2f} → Current: ${pos['current_price']:.2f}")
            print(f"   Unrealized Return: {pos['unrealized_return_pct']:.2f}%")
            print(f"   Days Held: {pos['days_held']}")
            print()

        print("\n📉 Top 10 Unrealized Losses:")
        print("-" * 70)
        for i, pos in enumerate(sorted_results[-10:][::-1], 1):
            print(f"{i}. {pos['politician_name']} - ${pos['ticker']}")
            print(f"   Buy: ${pos['buy_price']:.2f} → Current: ${pos['current_price']:.2f}")
            print(f"   Unrealized Return: {pos['unrealized_return_pct']:.2f}%")
            print(f"   Days Held: {pos['days_held']}")
            print()
    else:
        print("\n⚠️  Could not calculate returns (no price data available)")
else:
    print("\n⚠️  No open positions found (all buys have matching sells)")

print("\n" + "="*70)
