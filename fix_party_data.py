"""
Fix party affiliations in the returns cache
Pull correct party from congressional_trades
"""
import sqlite3

print("="*70)
print("FIXING PARTY AFFILIATIONS IN CACHE")
print("="*70)

db_path = 'data/political_trades.db'
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# Get all unique politicians from cache
cursor.execute('SELECT DISTINCT politician_name FROM politician_returns_cache')
politicians = [row[0] for row in cursor.fetchall()]

print(f"\nFound {len(politicians)} unique politicians in cache")
print("Looking up correct party affiliations...\n")

updated = 0
for politician in politicians:
    # Get the most common non-None party for this politician
    cursor.execute('''
        SELECT party, COUNT(*) as cnt
        FROM congressional_trades
        WHERE politician_name = ? AND party IS NOT NULL AND party != ''
        GROUP BY party
        ORDER BY cnt DESC
        LIMIT 1
    ''', (politician,))

    result = cursor.fetchone()

    if result and result[0]:
        party = result[0]

        # Update all cache entries for this politician
        cursor.execute('''
            UPDATE politician_returns_cache
            SET party = ?
            WHERE politician_name = ?
        ''', (party, politician))

        if cursor.rowcount > 0:
            updated += cursor.rowcount
            print(f"✓ {politician}: {party} ({cursor.rowcount} trades updated)")

# Also update office while we're at it
print("\n" + "-"*70)
print("Updating office affiliations...\n")

office_updated = 0
for politician in politicians:
    # Get the most common non-None office for this politician
    cursor.execute('''
        SELECT office, COUNT(*) as cnt
        FROM congressional_trades
        WHERE politician_name = ? AND office IS NOT NULL AND office != ''
        GROUP BY office
        ORDER BY cnt DESC
        LIMIT 1
    ''', (politician,))

    result = cursor.fetchone()

    if result and result[0]:
        office = result[0]

        # Update all cache entries for this politician
        cursor.execute('''
            UPDATE politician_returns_cache
            SET office = ?
            WHERE politician_name = ?
        ''', (office, politician))

        if cursor.rowcount > 0:
            office_updated += cursor.rowcount

conn.commit()
conn.close()

print(f"\n✅ SUCCESS!")
print(f"   Updated party for {updated} cached trades")
print(f"   Updated office for {office_updated} cached trades")
print("\nRefresh the Performance Tracker to see the changes!")
print("="*70)
