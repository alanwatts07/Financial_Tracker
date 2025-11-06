"""
Committee to Stock Sector Mapping

Maps congressional committees to the stock market sectors they have jurisdiction/oversight over.
This is used to detect potential conflicts of interest when politicians trade in sectors they regulate.
"""

# Committee codes to stock sectors mapping
# Sectors from Yahoo Finance: https://finance.yahoo.com/sectors
COMMITTEE_SECTOR_MAP = {
    # Armed Services - Defense contractors, aerospace, weapons manufacturers
    'HSAS': ['Industrials'],  # House Armed Services
    'SSAS': ['Industrials'],  # Senate Armed Services

    # Banking & Financial Services
    'HSBA': ['Financial Services', 'Financial'],  # House Financial Services
    'SSBK': ['Financial Services', 'Financial'],  # Senate Banking

    # Energy & Commerce
    'HSIF': ['Energy', 'Utilities', 'Communication Services'],  # House Energy and Commerce
    'SSEG': ['Energy', 'Utilities'],  # Senate Energy and Natural Resources

    # Health/Healthcare
    'HSED': ['Healthcare'],  # House Education and Workforce (includes health benefits)
    'SSHR': ['Healthcare'],  # Senate Health, Education, Labor, and Pensions

    # Technology & Science
    'HSSY': ['Technology'],  # House Science, Space, and Technology
    'SSCM': ['Technology', 'Communication Services'],  # Senate Commerce (includes tech regulation)
    'HLIG': ['Technology', 'Communication Services'],  # House Intelligence (cyber/tech)
    'SLIN': ['Technology', 'Communication Services'],  # Senate Intelligence

    # Agriculture
    'HSAG': ['Consumer Defensive'],  # House Agriculture (food/ag stocks)
    'SSAF': ['Consumer Defensive'],  # Senate Agriculture, Nutrition, and Forestry

    # Transportation & Infrastructure
    'HSPW': ['Industrials'],  # House Transportation and Infrastructure
    'SSEV': ['Industrials', 'Utilities'],  # Senate Environment and Public Works

    # Natural Resources
    'HSII': ['Energy', 'Basic Materials'],  # House Natural Resources (oil, gas, mining)

    # Small Business
    'HSSM': ['ALL_SMALL_CAP'],  # House Small Business
    'SSSB': ['ALL_SMALL_CAP'],  # Senate Small Business and Entrepreneurship

    # Ways and Means / Finance - Tax policy affects ALL sectors
    'HSWM': ['ALL'],  # House Ways and Means (taxes)
    'SSFI': ['ALL'],  # Senate Finance (taxes)

    # Homeland Security
    'HSHM': ['Industrials', 'Technology'],  # House Homeland Security (defense tech, cybersecurity)
    'SSGA': ['Industrials', 'Technology'],  # Senate Homeland Security and Governmental Affairs

    # Foreign Affairs
    'HSFA': ['Energy', 'Industrials'],  # House Foreign Affairs (international business, defense)
    'SSFR': ['Energy', 'Industrials'],  # Senate Foreign Relations

    # Veterans Affairs
    'HSVR': ['Healthcare'],  # House Veterans' Affairs
    'SSVA': ['Healthcare'],  # Senate Veterans' Affairs

    # Judiciary
    'HSJU': ['Technology', 'Communication Services'],  # House Judiciary (antitrust, tech regulation)
    'SSJU': ['Technology', 'Communication Services'],  # Senate Judiciary

    # Appropriations - Funding for all government agencies
    'HSAP': ['ALL'],  # House Appropriations
    'SSAP': ['ALL'],  # Senate Appropriations
}


# Reverse mapping: Sector → Committees
SECTOR_COMMITTEE_MAP = {}

def build_sector_committee_map():
    """Build reverse mapping of sectors to committees"""
    global SECTOR_COMMITTEE_MAP
    SECTOR_COMMITTEE_MAP = {}

    for committee_code, sectors in COMMITTEE_SECTOR_MAP.items():
        for sector in sectors:
            if sector not in SECTOR_COMMITTEE_MAP:
                SECTOR_COMMITTEE_MAP[sector] = []
            SECTOR_COMMITTEE_MAP[sector].append(committee_code)

    return SECTOR_COMMITTEE_MAP


def get_oversight_sectors(committee_codes: list) -> set:
    """
    Get all stock sectors that a politician has oversight over based on their committees

    Args:
        committee_codes: List of committee codes (e.g., ['HSAS', 'HSIF'])

    Returns:
        Set of sector names
    """
    sectors = set()

    for code in committee_codes:
        if code in COMMITTEE_SECTOR_MAP:
            for sector in COMMITTEE_SECTOR_MAP[code]:
                if sector == 'ALL':
                    # They have oversight of all sectors (appropriations, tax committees)
                    return {'ALL'}
                elif sector == 'ALL_SMALL_CAP':
                    sectors.add('ALL_SMALL_CAP')
                else:
                    sectors.add(sector)

    return sectors


def is_oversight_trade(committee_codes: list, stock_sector: str, market_cap: float = None) -> bool:
    """
    Check if a trade is in a sector under the politician's committee oversight

    Args:
        committee_codes: List of committee codes
        stock_sector: Sector of the stock being traded
        market_cap: Market capitalization (optional, for small cap detection)

    Returns:
        True if this trade is in an oversight sector
    """
    oversight = get_oversight_sectors(committee_codes)

    # If they oversee all sectors (appropriations/finance)
    if 'ALL' in oversight:
        return True

    # Small business committee + small cap stock
    if 'ALL_SMALL_CAP' in oversight and market_cap and market_cap < 2_000_000_000:  # < $2B = small cap
        return True

    # Check if stock sector matches any oversight sectors
    # Handle variations in sector naming
    if stock_sector:
        # Normalize sector names
        normalized_stock_sector = stock_sector.strip()

        for oversight_sector in oversight:
            if oversight_sector == 'ALL_SMALL_CAP':
                continue

            # Direct match or partial match
            if normalized_stock_sector == oversight_sector:
                return True

            # Handle variations (e.g., "Financial" vs "Financial Services")
            if 'Financial' in oversight_sector and 'Financial' in normalized_stock_sector:
                return True

            if 'Technology' in oversight_sector and 'Technology' in normalized_stock_sector:
                return True

    return False


def get_committee_name(committee_code: str) -> str:
    """Get human-readable committee name"""
    from scrapers.committee_scraper import COMMITTEE_NAMES
    return COMMITTEE_NAMES.get(committee_code, committee_code)


# Build reverse mapping on module import
build_sector_committee_map()


if __name__ == '__main__':
    # Test the mappings
    print("Committee-to-Sector Mapping Test")
    print("=" * 70)

    # Example: Armed Services
    test_committees = ['HSAS', 'SSBK', 'HSIF']
    print(f"\nCommittees: {test_committees}")
    print(f"Oversight Sectors: {get_oversight_sectors(test_committees)}")

    # Example: Check if a trade is under oversight
    print(f"\nTrade in 'Industrials' sector: {is_oversight_trade(test_committees, 'Industrials')}")
    print(f"Trade in 'Healthcare' sector: {is_oversight_trade(test_committees, 'Healthcare')}")
    print(f"Trade in 'Financial Services' sector: {is_oversight_trade(test_committees, 'Financial Services')}")

    print("\n" + "=" * 70)
