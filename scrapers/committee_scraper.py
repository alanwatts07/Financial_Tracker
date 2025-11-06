"""
Committee Assignment Scraper

Fetches congressional committee membership data from the unitedstates/congress-legislators GitHub repo
"""

import requests
import yaml
import sqlite3
from datetime import datetime
from typing import Dict, List

# URLs for committee data from unitedstates GitHub repo
COMMITTEES_URL = "https://raw.githubusercontent.com/unitedstates/congress-legislators/main/committees-current.yaml"
MEMBERSHIP_URL = "https://raw.githubusercontent.com/unitedstates/congress-legislators/main/committee-membership-current.yaml"

# Committee full names mapping (code → name)
COMMITTEE_NAMES = {
    # House Committees
    'HSAG': 'Agriculture',
    'HSAP': 'Appropriations',
    'HSAS': 'Armed Services',
    'HSBA': 'Financial Services',
    'HSBU': 'Budget',
    'HSED': 'Education and Workforce',
    'HSFA': 'Foreign Affairs',
    'HSGO': 'Oversight and Government Reform',
    'HSHA': 'House Administration',
    'HSHM': 'Homeland Security',
    'HSIF': 'Energy and Commerce',
    'HSII': 'Natural Resources',
    'HLIG': 'Intelligence',
    'HSJU': 'Judiciary',
    'HSPW': 'Transportation and Infrastructure',
    'HSRU': 'Rules',
    'HSSM': 'Small Business',
    'HSSO': 'Ethics',
    'HSSY': 'Science, Space, and Technology',
    'HSVR': 'Veterans Affairs',
    'HSWM': 'Ways and Means',

    # Senate Committees
    'SSAF': 'Agriculture, Nutrition, and Forestry',
    'SSAP': 'Appropriations',
    'SSAS': 'Armed Services',
    'SSBK': 'Banking, Housing, and Urban Affairs',
    'SSBU': 'Budget',
    'SSCM': 'Commerce, Science, and Transportation',
    'SSEG': 'Energy and Natural Resources',
    'SSEV': 'Environment and Public Works',
    'SSFI': 'Finance',
    'SSFR': 'Foreign Relations',
    'SSGA': 'Homeland Security and Governmental Affairs',
    'SSHR': 'Health, Education, Labor, and Pensions',
    'SSJU': 'Judiciary',
    'SSRA': 'Rules and Administration',
    'SSSB': 'Small Business and Entrepreneurship',
    'SSVA': 'Veterans Affairs',
    'SLIN': 'Intelligence',
}


def fetch_committee_data() -> Dict:
    """
    Fetch committee membership data from GitHub

    Returns:
        Dict mapping committee codes to member lists
    """
    print("📥 Fetching committee membership data from GitHub...")
    response = requests.get(MEMBERSHIP_URL)
    response.raise_for_status()

    data = yaml.safe_load(response.text)
    print(f"✅ Fetched data for {len(data)} committees")
    return data


def save_to_database(committee_data: Dict, db_path: str):
    """
    Save committee assignments to database

    Args:
        committee_data: Dict mapping committee codes to member lists
        db_path: Path to SQLite database
    """
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # Clear existing data
    cursor.execute('DELETE FROM committee_assignments')

    total_members = 0

    for committee_code, members in committee_data.items():
        # Skip subcommittees (they have more complex codes)
        if len(committee_code) > 4:
            continue

        # Get committee name
        committee_name = COMMITTEE_NAMES.get(committee_code, committee_code)

        for member in members:
            name = member.get('name', '')
            bioguide = member.get('bioguide', '')
            party = member.get('party', '')  # 'majority' or 'minority'
            rank = member.get('rank', 0)
            title = member.get('title', '')

            is_chair = 'Chairman' in title or 'Chair' in title
            is_ranking = 'Ranking' in title

            cursor.execute('''
                INSERT OR REPLACE INTO committee_assignments
                (politician_name, bioguide, committee_code, committee_name,
                 party_in_committee, rank, is_chair, is_ranking_member, added_date)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (name, bioguide, committee_code, committee_name, party,
                  rank, is_chair, is_ranking, datetime.now()))

            total_members += 1

    conn.commit()
    conn.close()

    print(f"💾 Saved {total_members} committee assignments to database")
    return total_members


def scrape_committees(db_path: str = 'data/political_trades.db'):
    """
    Main function to scrape and save committee assignments

    Args:
        db_path: Path to database

    Returns:
        Number of committee assignments saved
    """
    print("="*70)
    print("CONGRESSIONAL COMMITTEE SCRAPER")
    print("="*70)
    print()

    try:
        committee_data = fetch_committee_data()
        total = save_to_database(committee_data, db_path)

        print()
        print("="*70)
        print(f"✅ SUCCESS! Scraped {total} committee assignments")
        print("="*70)

        return total

    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        raise


if __name__ == '__main__':
    scrape_committees()
