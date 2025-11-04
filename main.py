"""
Main entry point for Finviz Financial Tracker
Provides CLI interface for all operations
"""
import argparse
import logging
import sys
from datetime import datetime
from scrapers.sector_scraper import SectorScraper
from scrapers.movers_scraper import MoversScraper
from data.database import FinvizDatabase
from analysis.money_flow import MoneyFlowAnalyzer
from config import LOG_LEVEL

# Set up logging
logging.basicConfig(
    level=getattr(logging, LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def scrape_data(args):
    """Run scrapers to collect data"""
    logger.info("Starting data collection...")

    db = FinvizDatabase()
    sector_scraper = SectorScraper()
    movers_scraper = MoversScraper()

    try:
        # Scrape sectors
        print("\n📊 Scraping sector performance...")
        sector_data = sector_scraper.scrape_sector_performance()

        if sector_data is not None and not sector_data.empty:
            count = db.insert_sector_data(sector_data)
            print(f"✓ Collected {len(sector_data)} sectors, stored {count} snapshots")
        else:
            print("✗ Failed to collect sector data")

        # Scrape movers
        mover_types = ['gainers', 'losers', 'active', 'unusual']
        total_stocks = 0

        for mover_type in mover_types:
            print(f"\n📈 Scraping top {mover_type}...")
            movers_data = movers_scraper.scrape_movers(mover_type, limit=50)

            if movers_data is not None and not movers_data.empty:
                count = db.insert_stock_data(movers_data, mover_type)
                print(f"✓ Collected {len(movers_data)} stocks, stored {count} snapshots")
                total_stocks += len(movers_data)
            else:
                print(f"✗ Failed to collect {mover_type} data")

        print(f"\n{'='*60}")
        print(f"✓ Data collection complete!")
        print(f"  Total stocks tracked: {total_stocks}")
        print(f"{'='*60}\n")

    except Exception as e:
        logger.error(f"Error during scraping: {e}")
        print(f"\n✗ Error: {e}")

    finally:
        sector_scraper.close()
        movers_scraper.close()
        db.close()


def analyze_data(args):
    """Run analysis on collected data"""
    logger.info("Running money flow analysis...")

    analyzer = MoneyFlowAnalyzer()

    try:
        print("\n" + "="*60)
        print("MONEY FLOW ANALYSIS REPORT")
        print("="*60 + "\n")

        report = analyzer.generate_market_report()

        # Market Summary
        print("📊 MARKET SUMMARY")
        print("-"*60)
        summary = report.get('market_summary', {})
        if summary:
            print(f"Sectors Tracked: {summary.get('total_sectors_tracked', 0)}")
            print(f"Advancing: {summary.get('sectors_up', 0)} | Declining: {summary.get('sectors_down', 0)}")
            print(f"Average Performance: {summary.get('avg_sector_performance', 0):.2f}%")

            strongest = summary.get('strongest_sector', {})
            if strongest:
                print(f"Strongest: {strongest.get('name', 'N/A')} ({strongest.get('performance', 0):+.2f}%)")

            weakest = summary.get('weakest_sector', {})
            if weakest:
                print(f"Weakest: {weakest.get('name', 'N/A')} ({weakest.get('performance', 0):+.2f}%)")
        else:
            print("No data available")

        # Sector Rotation
        print("\n\n🔄 SECTOR ROTATION")
        print("-"*60)
        rotation = report.get('sector_rotation', {})
        if rotation:
            pattern = rotation.get('rotation_pattern', 'unknown')
            print(f"Pattern: {pattern.replace('_', ' ').upper()}")

            breadth = rotation.get('market_breadth', {})
            if breadth:
                ratio = breadth.get('advance_decline_ratio', 0)
                print(f"A/D Ratio: {ratio:.2f}")

            hot = rotation.get('hot_sectors', [])
            if hot:
                print("\nHot Sectors:")
                for sector in hot[:5]:
                    print(f"  🔥 {sector.get('name', 'N/A')}: {sector.get('performance_1d', 0):+.2f}%")

            cold = rotation.get('cold_sectors', [])
            if cold:
                print("\nCold Sectors:")
                for sector in cold[:5]:
                    print(f"  ❄️  {sector.get('name', 'N/A')}: {sector.get('performance_1d', 0):+.2f}%")

        # Money Flow
        print("\n\n💰 MONEY FLOW")
        print("-"*60)
        flow = report.get('money_flow', {})
        if flow:
            print(f"Strongest Inflow: {flow.get('strongest_inflow_sector', 'N/A')}")
            print(f"Strongest Outflow: {flow.get('strongest_outflow_sector', 'N/A')}")

            inflows = flow.get('money_flowing_into', [])
            if inflows:
                print("\nMoney Flowing IN:")
                for sector_flow in inflows[:5]:
                    print(f"  📈 {sector_flow.get('sector', 'N/A')}: {sector_flow.get('stock_count', 0)} stocks")

            outflows = flow.get('money_flowing_out', [])
            if outflows:
                print("\nMoney Flowing OUT:")
                for sector_flow in outflows[:5]:
                    print(f"  📉 {sector_flow.get('sector', 'N/A')}: {sector_flow.get('stock_count', 0)} stocks")

        # Alerts
        print("\n\n🚨 MARKET ALERTS")
        print("-"*60)
        alerts = report.get('unusual_activity', [])
        if alerts:
            for alert in alerts[:10]:
                severity = alert.get('severity', 'low')
                message = alert.get('message', 'Unknown')
                emoji = {'high': '🔴', 'medium': '🟡', 'low': '🔵'}.get(severity, '⚪')
                print(f"{emoji} [{severity.upper()}] {message}")
        else:
            print("✓ No unusual activity detected")

        print("\n" + "="*60)
        print(f"Report generated at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("="*60 + "\n")

    except Exception as e:
        logger.error(f"Error during analysis: {e}")
        print(f"\n✗ Error: {e}")

    finally:
        analyzer.close()


def show_stats(args):
    """Show database statistics"""
    db = FinvizDatabase()

    try:
        print("\n" + "="*60)
        print("DATABASE STATISTICS")
        print("="*60 + "\n")

        stats = db.get_database_stats()

        if stats:
            print(f"Total Sector Snapshots: {stats.get('total_sector_snapshots', 0):,}")
            print(f"Total Stock Snapshots: {stats.get('total_stock_snapshots', 0):,}")
            print(f"Unique Tickers Tracked: {stats.get('unique_tickers', 0):,}")
            print(f"Unique Sectors: {stats.get('unique_sectors', 0):,}")
            print(f"\nDatabase Size: {stats.get('database_size_mb', 0):.2f} MB")
            print(f"\nOldest Data: {stats.get('oldest_data', 'N/A')}")
            print(f"Newest Data: {stats.get('newest_data', 'N/A')}")
        else:
            print("No statistics available")

        print("\n" + "="*60 + "\n")

    finally:
        db.close()


def cleanup_data(args):
    """Clean up old data"""
    db = FinvizDatabase()

    try:
        print(f"\n🗑️  Cleaning up data older than {args.days} days...")
        db.cleanup_old_data(args.days)
        print("✓ Cleanup complete\n")

    finally:
        db.close()


def run_dashboard(args):
    """Launch the Streamlit dashboard"""
    import subprocess

    print("\n🚀 Launching Finviz Tracker Dashboard...")
    print(f"Dashboard will be available at http://localhost:{args.port}")
    print("Press Ctrl+C to stop the dashboard\n")

    try:
        subprocess.run([
            'streamlit',
            'run',
            'dashboard/app.py',
            '--server.port',
            str(args.port),
            '--server.headless',
            'true'
        ])
    except KeyboardInterrupt:
        print("\n\n✓ Dashboard stopped")
    except FileNotFoundError:
        print("✗ Error: Streamlit not found. Install it with: pip install streamlit")


def main():
    """Main CLI interface"""
    parser = argparse.ArgumentParser(
        description='Finviz Financial Tracker - Track market money flows',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s scrape              # Collect data once
  %(prog)s analyze             # Analyze collected data
  %(prog)s dashboard           # Launch interactive dashboard
  %(prog)s stats               # Show database statistics
  %(prog)s cleanup --days 30   # Remove data older than 30 days
        """
    )

    subparsers = parser.add_subparsers(dest='command', help='Available commands')

    # Scrape command
    scrape_parser = subparsers.add_parser('scrape', help='Scrape data from Finviz')
    scrape_parser.set_defaults(func=scrape_data)

    # Analyze command
    analyze_parser = subparsers.add_parser('analyze', help='Analyze collected data')
    analyze_parser.set_defaults(func=analyze_data)

    # Dashboard command
    dashboard_parser = subparsers.add_parser('dashboard', help='Launch dashboard')
    dashboard_parser.add_argument('--port', type=int, default=8501, help='Dashboard port (default: 8501)')
    dashboard_parser.set_defaults(func=run_dashboard)

    # Stats command
    stats_parser = subparsers.add_parser('stats', help='Show database statistics')
    stats_parser.set_defaults(func=show_stats)

    # Cleanup command
    cleanup_parser = subparsers.add_parser('cleanup', help='Clean up old data')
    cleanup_parser.add_argument('--days', type=int, default=90, help='Keep data newer than N days (default: 90)')
    cleanup_parser.set_defaults(func=cleanup_data)

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return

    # Execute command
    args.func(args)


if __name__ == '__main__':
    main()
