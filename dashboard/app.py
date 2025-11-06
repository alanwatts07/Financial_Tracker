"""
Streamlit Dashboard for Finviz Financial Tracker
Interactive visualization of market data and money flow analysis
"""
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import pandas as pd
import sys
from pathlib import Path

# Add parent directory to path so we can import from data, analysis, etc.
parent_dir = Path(__file__).parent.parent
sys.path.insert(0, str(parent_dir))

from data.database import FinvizDatabase
from data.political_database import PoliticalTradesDatabase
from analysis.money_flow import MoneyFlowAnalyzer
from analysis.politician_returns import (
    get_politician_performance, get_leaderboard, flag_suspicious_timing,
    get_open_positions_summary
)
from scrapers.quiver_scraper import QuiverQuantScraper
from config import DASHBOARD_TITLE
import yfinance as yf

# Page configuration
st.set_page_config(
    page_title=DASHBOARD_TITLE,
    page_icon="💹",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS - Clean Terminal Theme
st.markdown("""
<style>
    /* Import retro terminal font */
    @import url('https://fonts.googleapis.com/css2?family=Share+Tech+Mono&display=swap');

    /* Main background - pure black */
    .stApp {
        background-color: #000000;
        color: #00ff00;
        font-family: 'Share Tech Mono', 'Courier New', monospace !important;
    }

    /* Terminal text - crisp green */
    h1, h2, h3, h4, h5, h6, p, span, div, label {
        color: #00ff00 !important;
        text-shadow: 0 0 1px #00ff00;
        font-family: 'Share Tech Mono', 'Courier New', monospace !important;
    }

    /* Metric cards - terminal style */
    .metric-card {
        background-color: #0a0a0a;
        border: 1px solid #00ff00;
        padding: 15px;
        border-radius: 0px;
        margin: 10px 0;
    }

    /* Alert high - red */
    .alert-high {
        background-color: #1a0000;
        color: #ff4444;
        border: 1px solid #ff4444;
        padding: 10px;
        border-radius: 0px;
        margin: 5px 0;
    }

    /* Alert medium - amber */
    .alert-medium {
        background-color: #1a1000;
        color: #ffaa00;
        border: 1px solid #ffaa00;
        padding: 10px;
        border-radius: 0px;
        margin: 5px 0;
    }

    /* Sidebar styling */
    section[data-testid="stSidebar"] {
        background-color: #000000;
        border-right: 1px solid #00ff00;
    }

    section[data-testid="stSidebar"] h1,
    section[data-testid="stSidebar"] h2,
    section[data-testid="stSidebar"] h3 {
        color: #00ff00 !important;
        text-shadow: 0 0 1px #00ff00;
    }

    /* Dataframes - terminal green */
    .dataframe {
        background-color: #000000 !important;
        color: #00ff00 !important;
        border: 1px solid #00ff00 !important;
    }

    .dataframe th {
        background-color: #0a0a0a !important;
        color: #00ff00 !important;
        border: 1px solid #00ff00 !important;
        text-shadow: none;
    }

    .dataframe td {
        background-color: #000000 !important;
        color: #00ff00 !important;
        border: 1px solid #00ff00 !important;
    }

    /* Buttons - terminal style */
    .stButton button {
        background-color: #0a0a0a;
        color: #00ff00;
        border: 1px solid #00ff00;
        border-radius: 0px;
        font-family: 'Share Tech Mono', 'Courier New', monospace !important;
        transition: all 0.2s;
    }

    .stButton button:hover {
        background-color: #1a1a1a;
        border: 1px solid #33ff33;
    }

    /* Tabs - terminal style */
    .stTabs [data-baseweb="tab-list"] {
        background-color: #000000;
        border-bottom: 1px solid #00ff00;
    }

    .stTabs [data-baseweb="tab"] {
        color: #00ff00 !important;
        background-color: #000000;
        border: 1px solid #00ff00;
        border-radius: 0px;
        font-family: 'Share Tech Mono', 'Courier New', monospace !important;
    }

    .stTabs [aria-selected="true"] {
        background-color: #0a0a0a !important;
        border-bottom: 2px solid #00ff00 !important;
    }

    /* Metrics - clean terminal */
    [data-testid="stMetricValue"] {
        color: #00ff00 !important;
        font-size: 2rem !important;
        text-shadow: 0 0 1px #00ff00;
        font-family: 'Share Tech Mono', 'Courier New', monospace !important;
    }

    [data-testid="stMetricLabel"] {
        color: #00ff00 !important;
        text-shadow: none;
        font-family: 'Share Tech Mono', 'Courier New', monospace !important;
    }

    /* Input fields */
    .stTextInput input, .stSelectbox select {
        background-color: #0a0a0a !important;
        color: #00ff00 !important;
        border: 1px solid #00ff00 !important;
        border-radius: 0px !important;
        font-family: 'Share Tech Mono', 'Courier New', monospace !important;
    }

    /* Expander - terminal accordion */
    .streamlit-expanderHeader {
        background-color: #0a0a0a !important;
        color: #00ff00 !important;
        border: 1px solid #00ff00 !important;
        border-radius: 0px !important;
        font-family: 'Share Tech Mono', 'Courier New', monospace !important;
    }

    /* Subtle scanline effect */
    .stApp::after {
        content: "";
        position: fixed;
        top: 0;
        left: 0;
        width: 100%;
        height: 100%;
        background: repeating-linear-gradient(
            0deg,
            rgba(0, 0, 0, 0.05),
            rgba(0, 0, 0, 0.05) 1px,
            transparent 1px,
            transparent 2px
        );
        pointer-events: none;
        z-index: 1000;
    }

    /* Markdown and text - terminal green */
    .stMarkdown {
        color: #00ff00 !important;
    }

    /* Links - brighter green */
    a {
        color: #33ff33 !important;
        text-shadow: none;
    }

    a:hover {
        color: #66ff66 !important;
    }

    /* Warning/Info boxes - terminal style */
    .stAlert {
        background-color: #0a0a0a !important;
        border: 1px solid #00ff00 !important;
        border-radius: 0px !important;
        color: #00ff00 !important;
    }

    /* Spinner - terminal loading */
    .stSpinner > div {
        border-color: #00ff00 !important;
    }
</style>
""", unsafe_allow_html=True)


@st.cache_resource
def get_database():
    """Get cached database connection"""
    return FinvizDatabase()


@st.cache_resource
def get_analyzer():
    """Get cached analyzer instance"""
    return MoneyFlowAnalyzer()


def get_political_db():
    """Get political database connection (not cached due to SQLite threading)"""
    return PoliticalTradesDatabase()


def fetch_ticker_info(ticker: str) -> dict:
    """
    Fetch ticker information from Yahoo Finance
    Returns dict with company info or None if not found
    """
    try:
        stock = yf.Ticker(ticker)
        info = stock.info

        # Check if we got valid data
        if not info or 'symbol' not in info:
            return None

        # Extract relevant information
        result = {
            'name': info.get('longName', info.get('shortName', ticker)),
            'sector': info.get('sector', 'N/A'),
            'industry': info.get('industry', 'N/A'),
            'description': info.get('longBusinessSummary', 'No description available'),
            'website': info.get('website', ''),
            'market_cap': info.get('marketCap', 0),
            'current_price': info.get('currentPrice', info.get('regularMarketPrice', 0)),
            'currency': info.get('currency', 'USD'),
            'quote_type': info.get('quoteType', 'Unknown')
        }

        return result

    except Exception as e:
        return None


def display_header():
    """Display dashboard header"""
    st.title("💹 " + DASHBOARD_TITLE)
    st.markdown("Real-time tracking of financial market movements and sector money flows")
    st.markdown("---")


def display_market_summary(analyzer):
    """Display market summary metrics"""
    st.header("📊 Market Summary")

    report = analyzer.generate_market_report()
    summary = report.get('market_summary', {})

    if summary:
        col1, col2, col3, col4 = st.columns(4)

        with col1:
            st.metric(
                "Sectors Tracked",
                summary.get('total_sectors_tracked', 0)
            )

        with col2:
            sectors_up = summary.get('sectors_up', 0)
            sectors_down = summary.get('sectors_down', 0)
            st.metric(
                "Advancing Sectors",
                sectors_up,
                delta=f"{sectors_up - sectors_down:+d}"
            )

        with col3:
            avg_perf = summary.get('avg_sector_performance', 0)
            st.metric(
                "Avg Sector Performance",
                f"{avg_perf:.2f}%",
                delta=f"{avg_perf:.2f}%"
            )

        with col4:
            strongest = summary.get('strongest_sector', {})
            if strongest:
                st.metric(
                    "Strongest Sector",
                    strongest.get('name', 'N/A'),
                    delta=f"{strongest.get('performance', 0):.2f}%"
                )

    else:
        st.warning("No market data available. Run the scraper first!")


def display_sector_performance(db):
    """Display sector performance chart"""
    st.header("🎯 Sector Performance")

    sectors = db.get_latest_sector_data()

    if not sectors.empty and 'performance_1d' in sectors.columns:
        # Sort by performance
        sectors_sorted = sectors.sort_values('performance_1d', ascending=True)

        # Create horizontal bar chart
        fig = go.Figure()

        colors = ['red' if x < 0 else 'green' for x in sectors_sorted['performance_1d']]

        fig.add_trace(go.Bar(
            y=sectors_sorted['name'],
            x=sectors_sorted['performance_1d'],
            orientation='h',
            marker=dict(color=colors),
            text=sectors_sorted['performance_1d'].apply(lambda x: f"{x:.2f}%"),
            textposition='auto'
        ))

        fig.update_layout(
            title="Sector Performance Today",
            xaxis_title="Performance (%)",
            yaxis_title="Sector",
            height=500,
            showlegend=False
        )

        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No sector performance data available yet.")


def display_money_flow(analyzer):
    """Display money flow analysis"""
    st.header("💰 Money Flow Analysis")

    report = analyzer.generate_market_report()
    flow = report.get('money_flow', {})

    if flow:
        col1, col2 = st.columns(2)

        with col1:
            st.subheader("Money Flowing IN 📈")
            inflows = flow.get('money_flowing_into', [])
            if inflows:
                df_inflows = pd.DataFrame(inflows)
                st.dataframe(
                    df_inflows[['sector', 'stock_count', 'avg_change']].head(5),
                    use_container_width=True
                )
            else:
                st.info("No significant inflows detected")

        with col2:
            st.subheader("Money Flowing OUT 📉")
            outflows = flow.get('money_flowing_out', [])
            if outflows:
                df_outflows = pd.DataFrame(outflows)
                st.dataframe(
                    df_outflows[['sector', 'stock_count', 'avg_change']].head(5),
                    use_container_width=True
                )
            else:
                st.info("No significant outflows detected")

        # Display sectors with most gainers/losers
        st.subheader("Top Sectors by Activity")
        col3, col4 = st.columns(2)

        with col3:
            st.write("**Most Gainers**")
            gainers = flow.get('sectors_with_most_gainers', {})
            if gainers:
                for sector, count in list(gainers.items())[:5]:
                    st.write(f"- {sector}: {count} stocks")

        with col4:
            st.write("**Most Losers**")
            losers = flow.get('sectors_with_most_losers', {})
            if losers:
                for sector, count in list(losers.items())[:5]:
                    st.write(f"- {sector}: {count} stocks")


def display_sector_rotation(analyzer):
    """Display sector rotation analysis"""
    st.header("🔄 Sector Rotation Analysis")

    rotation = analyzer.analyze_sector_rotation()

    if rotation:
        # Display rotation pattern
        pattern = rotation.get('rotation_pattern', 'unknown')
        pattern_emoji = {
            'risk_on': '🚀',
            'risk_off': '⚠️',
            'selective_strength': '🎯',
            'cautious_bullish': '📈',
            'cautious_bearish': '📉',
            'mixed': '🔀'
        }

        st.subheader(f"Current Pattern: {pattern_emoji.get(pattern, '❓')} {pattern.replace('_', ' ').title()}")

        # Display market breadth
        breadth = rotation.get('market_breadth', {})
        if breadth:
            col1, col2, col3 = st.columns(3)

            with col1:
                st.metric("Advancing", breadth.get('sectors_advancing', 0))
            with col2:
                st.metric("Declining", breadth.get('sectors_declining', 0))
            with col3:
                ratio = breadth.get('advance_decline_ratio', 0)
                st.metric("A/D Ratio", f"{ratio:.2f}")

        # Display hot and cold sectors
        col1, col2 = st.columns(2)

        with col1:
            st.subheader("🔥 Hot Sectors")
            hot = rotation.get('hot_sectors', [])
            if hot:
                for sector in hot[:5]:
                    st.write(f"**{sector.get('name', 'N/A')}**: {sector.get('performance_1d', 0):.2f}%")
            else:
                st.info("No hot sectors identified")

        with col2:
            st.subheader("❄️ Cold Sectors")
            cold = rotation.get('cold_sectors', [])
            if cold:
                for sector in cold[:5]:
                    st.write(f"**{sector.get('name', 'N/A')}**: {sector.get('performance_1d', 0):.2f}%")
            else:
                st.info("No cold sectors identified")


def display_top_movers(db):
    """Display top gaining and losing stocks"""
    st.header("📈 Top Movers")

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Top Gainers")
        gainers = db.get_latest_movers('gainers', limit=10)
        if not gainers.empty:
            # Use lowercase column names from database
            display_cols = ['ticker', 'company', 'sector', 'price', 'change_pct']
            available_cols = [col for col in display_cols if col in gainers.columns]
            if available_cols:
                # Rename for display
                display_df = gainers[available_cols].copy()
                display_df.columns = ['Ticker', 'Company', 'Sector', 'Price', 'Change %']
                st.dataframe(display_df, use_container_width=True)
        else:
            st.info("No gainers data available")

    with col2:
        st.subheader("Top Losers")
        losers = db.get_latest_movers('losers', limit=10)
        if not losers.empty:
            # Use lowercase column names from database
            display_cols = ['ticker', 'company', 'sector', 'price', 'change_pct']
            available_cols = [col for col in display_cols if col in losers.columns]
            if available_cols:
                # Rename for display
                display_df = losers[available_cols].copy()
                display_df.columns = ['Ticker', 'Company', 'Sector', 'Price', 'Change %']
                st.dataframe(display_df, use_container_width=True)
        else:
            st.info("No losers data available")


def display_unusual_volume(db):
    """Display unusual volume activity"""
    st.header("📊 Unusual Volume")

    unusual = db.get_latest_movers('unusual', limit=20)

    if not unusual.empty:
        # Group by sector
        by_sector = db.get_unusual_volume_by_sector()

        if not by_sector.empty:
            fig = px.bar(
                by_sector,
                x='sector',
                y='stock_count',
                title="Unusual Volume by Sector",
                labels={'stock_count': 'Number of Stocks', 'sector': 'Sector'}
            )
            st.plotly_chart(fig, use_container_width=True)

        # Display top unusual volume stocks
        st.subheader("Stocks with Unusual Volume")
        display_cols = ['ticker', 'company', 'sector', 'volume', 'change_pct']
        available_cols = [col for col in display_cols if col in unusual.columns]
        if available_cols:
            # Rename for display
            display_df = unusual[available_cols].copy()
            display_df.columns = ['Ticker', 'Company', 'Sector', 'Volume', 'Change %']
            st.dataframe(display_df, use_container_width=True)
    else:
        st.info("No unusual volume data available")


def display_alerts(analyzer):
    """Display market alerts"""
    st.header("🚨 Market Alerts")

    report = analyzer.generate_market_report()
    alerts = report.get('unusual_activity', [])

    if alerts:
        for alert in alerts[:10]:
            severity = alert.get('severity', 'low')
            message = alert.get('message', 'Unknown alert')

            if severity == 'high':
                st.error(f"🔴 {message}")
            elif severity == 'medium':
                st.warning(f"🟡 {message}")
            else:
                st.info(f"🔵 {message}")
    else:
        st.success("✅ No unusual activity detected")


def display_database_stats(db):
    """Display database statistics in sidebar"""
    st.sidebar.header("📈 Database Stats")

    stats = db.get_database_stats()

    if stats:
        st.sidebar.metric("Total Snapshots", stats.get('total_sector_snapshots', 0) + stats.get('total_stock_snapshots', 0))
        st.sidebar.metric("Unique Tickers", stats.get('unique_tickers', 0))
        st.sidebar.metric("Database Size", f"{stats.get('database_size_mb', 0):.2f} MB")

        newest = stats.get('newest_data', 'N/A')
        if newest and newest != 'N/A':
            st.sidebar.text(f"Last Update: {newest}")


def display_chamber_trades(political_db, chamber_name: str, office_filter: str = None):
    """Display trades for a specific chamber (House, Senate, or All)"""

    # Get stats for this chamber
    if office_filter:
        query = f"SELECT COUNT(*) FROM congressional_trades WHERE office = '{office_filter}'"
        total_trades = pd.read_sql_query(query, political_db.conn).iloc[0, 0]
    else:
        stats = political_db.get_database_stats()
        total_trades = stats.get('total_congressional_trades', 0)

    # Display summary metrics
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric(f"{chamber_name} Trades", total_trades)

    with col2:
        if office_filter:
            unique_pols = pd.read_sql_query(
                f"SELECT COUNT(DISTINCT politician_name) FROM congressional_trades WHERE office = '{office_filter}'",
                political_db.conn
            ).iloc[0, 0]
        else:
            unique_pols = political_db.get_database_stats().get('unique_politicians', 0)
        st.metric("Unique Politicians", unique_pols)

    with col3:
        if office_filter:
            recent = pd.read_sql_query(
                f"SELECT * FROM congressional_trades WHERE office = '{office_filter}' AND transaction_date >= date('now', '-30 days')",
                political_db.conn
            )
        else:
            recent = political_db.get_recent_congressional_trades(days=30)
        st.metric("Last 30 Days", len(recent))

    with col4:
        if not recent.empty:
            buys = len(recent[recent['transaction_type'] == 'purchase'])
            sells = len(recent[recent['transaction_type'] == 'sale'])
            st.metric("Buy/Sell Ratio", f"{buys}/{sells}")

    # Recent trades table
    st.subheader(f"Recent {chamber_name} Trades")
    if office_filter:
        recent_trades = pd.read_sql_query(
            f"""SELECT politician_name, party, ticker, company, transaction_type,
                       transaction_date, amount_range
                FROM congressional_trades
                WHERE office = '{office_filter}'
                ORDER BY transaction_date DESC LIMIT 50""",
            political_db.conn
        )
    else:
        recent_trades = political_db.get_recent_congressional_trades(days=30, limit=50)

    if not recent_trades.empty:
        display_df = recent_trades[['politician_name', 'party', 'ticker', 'company',
                                     'transaction_type', 'transaction_date', 'amount_range']].copy()
        display_df.columns = ['Politician', 'Party', 'Ticker', 'Company', 'Type', 'Date', 'Amount']
        st.dataframe(display_df, use_container_width=True)

    # Most traded tickers
    st.subheader(f"Most Traded Tickers in {chamber_name}")
    if office_filter:
        most_traded = pd.read_sql_query(f"""
            SELECT
                ticker,
                MAX(company) as company,
                COUNT(*) as trade_count,
                SUM(CASE WHEN transaction_type IN ('purchase', 'buy') THEN 1 ELSE 0 END) as buys,
                SUM(CASE WHEN transaction_type LIKE 'sale%' OR transaction_type = 'sell' THEN 1 ELSE 0 END) as sells
            FROM congressional_trades
            WHERE office = '{office_filter}'
            GROUP BY ticker
            ORDER BY trade_count DESC
            LIMIT 20
        """, political_db.conn)
    else:
        most_traded = political_db.get_most_traded_tickers_congress(days=30)

    if not most_traded.empty:
        fig = go.Figure()

        # Create custom data array with company names
        company_names = most_traded['company'].fillna(most_traded['ticker'])

        fig.add_trace(go.Bar(
            x=most_traded['ticker'],
            y=most_traded['buys'],
            name='Buys',
            marker_color='green',
            hovertemplate='<b>%{customdata[0]}</b><br>Ticker: %{x}<br>Buys: %{y}<br>Total Trades: %{customdata[1]}<extra></extra>',
            customdata=list(zip(company_names, most_traded['trade_count']))
        ))
        fig.add_trace(go.Bar(
            x=most_traded['ticker'],
            y=most_traded['sells'],
            name='Sells',
            marker_color='red',
            hovertemplate='<b>%{customdata[0]}</b><br>Ticker: %{x}<br>Sells: %{y}<br>Total Trades: %{customdata[1]}<extra></extra>',
            customdata=list(zip(company_names, most_traded['trade_count']))
        ))
        fig.update_layout(
            title=f"{chamber_name} Buys vs Sells by Ticker (hover for details)",
            xaxis_title="Ticker",
            yaxis_title="Number of Trades",
            barmode='group',
            height=400
        )
        st.plotly_chart(fig, use_container_width=True)


def display_congressional_trades(political_db):
    """Display congressional trading activity with House/Senate breakdown"""
    st.header("🏛️ Congressional Trades")

    stats = political_db.get_database_stats()
    total_trades = stats.get('total_congressional_trades', 0)

    if total_trades == 0:
        st.warning("""
        ⚠️ **No congressional trade data available yet!**

        To populate this section:
        1. Run: `python scrapers/congress_scraper.py` (for mock data)
        2. Or configure QuiverQuant API key for live data
        """)
        return

    # Create sub-tabs for House, Senate, and All Congress
    house_tab, senate_tab, all_tab = st.tabs(["🏛️ House", "🏛️ Senate", "📊 All Congress"])

    with house_tab:
        display_chamber_trades(political_db, "House", "Representatives")

    with senate_tab:
        display_chamber_trades(political_db, "Senate", "Senate")

    with all_tab:
        display_chamber_trades(political_db, "Congress", None)


def display_institutional_holdings(political_db):
    """Display 13F institutional holdings"""
    st.header("🏦 Institutional 13F Holdings")

    stats = political_db.get_database_stats()
    total_holdings = stats.get('total_13f_holdings', 0)

    if total_holdings == 0:
        st.info("""
        📊 **13F Holdings & Insider Trading**

        These features are available via QuiverQuant's Tier 2+ API subscription:

        **13F Institutional Holdings** (`/live/sec13f`)
        - Track hedge fund and institutional investor portfolios
        - Famous investors: Warren Buffett, Cathie Wood, Michael Burry, etc.
        - Quarterly 13F SEC filings

        **Insider Trading** (`/live/insiders`)
        - Corporate executive and director stock transactions
        - Real-time insider buy/sell alerts
        - Form 4 SEC filings

        ✅ **Currently Active (Tier 1):**
        - Congressional Trading (House & Senate)
        - Lobbying Activity
        - Government Contracts

        To enable 13F & Insider data, upgrade your QuiverQuant subscription at:
        https://www.quiverquant.com/pricing
        """)
        return

    # Display summary
    col1, col2 = st.columns(2)

    with col1:
        st.metric("Total Holdings Tracked", total_holdings)

    with col2:
        st.metric("Unique Investors", stats.get('unique_filers', 0))

    # Famous investors selector
    st.subheader("Holdings by Famous Investor")

    # Get list of all filers
    cursor = political_db.conn.cursor()
    filers = cursor.execute('SELECT DISTINCT filer_name FROM institutional_13f').fetchall()
    filer_names = [f[0] for f in filers] if filers else []

    if filer_names:
        selected_filer = st.selectbox("Select Investor:", filer_names)

        if selected_filer:
            holdings = political_db.get_13f_holdings_by_filer(selected_filer, latest_only=True)

            if not holdings.empty:
                st.write(f"**Latest Holdings for {selected_filer}**")
                st.write(f"Period of Report: {holdings['period_of_report'].iloc[0]}")

                # Display top holdings
                display_df = holdings[['ticker', 'company_name', 'shares', 'value_usd',
                                       'percent_of_portfolio']].head(20).copy()
                display_df.columns = ['Ticker', 'Company', 'Shares', 'Value (USD)', '% of Portfolio']

                # Format numbers
                display_df['Shares'] = display_df['Shares'].apply(lambda x: f"{x:,}" if pd.notna(x) else "")
                display_df['Value (USD)'] = display_df['Value (USD)'].apply(lambda x: f"${x:,}" if pd.notna(x) else "")
                display_df['% of Portfolio'] = display_df['% of Portfolio'].apply(lambda x: f"{x:.2f}%" if pd.notna(x) else "")

                st.dataframe(display_df, use_container_width=True)

                # Portfolio composition chart
                st.subheader("Top 10 Holdings by Portfolio Weight")
                top10 = holdings.nlargest(10, 'percent_of_portfolio')

                fig = px.pie(
                    top10,
                    values='percent_of_portfolio',
                    names='ticker',
                    title=f"{selected_filer} - Top 10 Holdings"
                )
                st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No institutional holdings data available yet.")


def display_lobbying_data(political_db):
    """Display lobbying spending data"""
    st.header("🏛️ Corporate Lobbying Activity")

    cursor = political_db.conn.cursor()

    # Check if we have data
    total_lobbying = cursor.execute('SELECT COUNT(*) FROM lobbying').fetchone()[0]

    if total_lobbying == 0:
        st.warning("⚠️ No lobbying data available. Run: `python scrapers/quiver_scraper.py`")
        return

    # Summary metrics
    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("Total Lobbying Records", f"{total_lobbying:,}")

    with col2:
        total_spend = cursor.execute('SELECT SUM(amount) FROM lobbying WHERE amount IS NOT NULL').fetchone()[0]
        if total_spend:
            st.metric("Total Lobbying Spend", f"${total_spend:,.0f}")

    with col3:
        unique_tickers = cursor.execute('SELECT COUNT(DISTINCT ticker) FROM lobbying').fetchone()[0]
        st.metric("Companies Lobbying", unique_tickers)

    # Top lobbying spenders
    st.subheader("💰 Top 20 Companies by Lobbying Spend")
    lobby_top = pd.read_sql_query('''
        SELECT
            ticker,
            MAX(client) as company_name,
            SUM(amount) as total_spent,
            COUNT(*) as records
        FROM lobbying
        WHERE amount IS NOT NULL
        GROUP BY ticker
        ORDER BY total_spent DESC
        LIMIT 20
    ''', political_db.conn)

    if not lobby_top.empty:
        fig = px.bar(
            lobby_top,
            x='ticker',
            y='total_spent',
            title="Lobbying Spend by Company (hover for details)",
            labels={'total_spent': 'Total Spend ($)', 'ticker': 'Ticker'},
            color='total_spent',
            color_continuous_scale='Reds',
            hover_data={'total_spent': False, 'records': False, 'company_name': False, 'ticker': False},
            custom_data=['company_name', 'total_spent', 'records']
        )
        fig.update_traces(
            hovertemplate='<b>%{customdata[0]}</b><br>Ticker: %{x}<br>Total Spent: $%{customdata[1]:,.0f}<br>Records: %{customdata[2]}<extra></extra>'
        )
        fig.update_layout(height=500)
        st.plotly_chart(fig, use_container_width=True)

        # Show table
        display_df = lobby_top[['ticker', 'total_spent', 'records']].copy()
        display_df['total_spent'] = display_df['total_spent'].apply(lambda x: f"${x:,.0f}")
        display_df.columns = ['Ticker', 'Total Spent', 'Records']
        st.dataframe(display_df, use_container_width=True)


def display_gov_contracts_data(political_db):
    """Display government contracts data"""
    st.header("💼 Government Contracts")

    cursor = political_db.conn.cursor()

    # Check if we have data
    total_contracts = cursor.execute('SELECT COUNT(*) FROM gov_contracts').fetchone()[0]

    if total_contracts == 0:
        st.warning("⚠️ No government contracts data available. Run: `python scrapers/quiver_scraper.py`")
        return

    # Summary metrics
    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("Total Contracts", f"{total_contracts:,}")

    with col2:
        total_value = cursor.execute('SELECT SUM(contract_value) FROM gov_contracts WHERE contract_value IS NOT NULL').fetchone()[0]
        if total_value:
            st.metric("Total Contract Value", f"${total_value/1e9:.1f}B")

    with col3:
        unique_companies = cursor.execute('SELECT COUNT(DISTINCT ticker) FROM gov_contracts').fetchone()[0]
        st.metric("Companies with Contracts", unique_companies)

    # Top contractors
    st.subheader("🎯 Top 20 Government Contractors")
    contracts_top = pd.read_sql_query('''
        SELECT
            gc.ticker,
            COALESCE(
                (SELECT MAX(client) FROM lobbying WHERE ticker = gc.ticker LIMIT 1),
                MAX(gc.company_name),
                gc.ticker
            ) as company_name,
            SUM(gc.contract_value) as total_value,
            COUNT(*) as contracts
        FROM gov_contracts gc
        WHERE gc.contract_value IS NOT NULL
        GROUP BY gc.ticker
        ORDER BY total_value DESC
        LIMIT 20
    ''', political_db.conn)

    if not contracts_top.empty:
        fig = px.bar(
            contracts_top,
            x='ticker',
            y='total_value',
            title="Total Government Contract Value by Company (hover for details)",
            labels={'total_value': 'Total Value ($)', 'ticker': 'Ticker'},
            color='total_value',
            color_continuous_scale='Blues',
            hover_data={'total_value': False, 'contracts': False, 'company_name': False, 'ticker': False},
            custom_data=['company_name', 'total_value', 'contracts']
        )
        fig.update_traces(
            hovertemplate='<b>%{customdata[0]}</b><br>Ticker: %{x}<br>Contract Value: $%{customdata[1]:,.0f}<br>Contracts: %{customdata[2]}<extra></extra>'
        )
        fig.update_layout(height=500)
        st.plotly_chart(fig, use_container_width=True)

        # Show table
        display_df = contracts_top[['ticker', 'total_value', 'contracts']].copy()
        display_df.loc[:, 'total_value'] = display_df['total_value'].apply(lambda x: f"${x/1e9:.2f}B" if x > 1e9 else f"${x/1e6:.1f}M")
        display_df.columns = ['Ticker', 'Total Value', 'Contracts']
        st.dataframe(display_df, use_container_width=True)


def display_ticker_deep_dive(political_db):
    """Interactive ticker analysis - click to see all money flow data for a ticker"""
    st.header("🔍 Ticker Deep Dive")
    st.markdown("Select any ticker to see all money flow data: trades, lobbying, contracts")

    cursor = political_db.conn.cursor()

    # Get all unique tickers that have any activity
    all_tickers = pd.read_sql_query('''
        SELECT DISTINCT ticker FROM (
            SELECT ticker FROM congressional_trades
            UNION
            SELECT ticker FROM lobbying WHERE ticker IS NOT NULL
            UNION
            SELECT ticker FROM gov_contracts WHERE ticker IS NOT NULL
        ) ORDER BY ticker
    ''', political_db.conn)

    if all_tickers.empty:
        st.warning("No ticker data available")
        return

    # Ticker selector
    selected_ticker = st.selectbox(
        "🔍 Search for a ticker:",
        options=[''] + all_tickers['ticker'].tolist(),
        index=0
    )

    if not selected_ticker:
        st.info("👆 Select a ticker above to see detailed money flow analysis")
        return

    st.markdown("---")
    st.subheader(f"💰 Money Flow Analysis: **{selected_ticker}**")

    # Company Information from Yahoo Finance
    with st.expander("📊 Company Information (Yahoo Finance)", expanded=True):
        with st.spinner("Fetching ticker information..."):
            ticker_info = fetch_ticker_info(selected_ticker)

            if ticker_info:
                # Display key metrics in columns
                col_a, col_b, col_c = st.columns(3)

                with col_a:
                    if ticker_info['current_price']:
                        st.metric("Current Price", f"${ticker_info['current_price']:.2f} {ticker_info['currency']}")
                    st.write(f"**Type:** {ticker_info['quote_type']}")

                with col_b:
                    if ticker_info['market_cap']:
                        if ticker_info['market_cap'] > 1e12:
                            st.metric("Market Cap", f"${ticker_info['market_cap']/1e12:.2f}T")
                        elif ticker_info['market_cap'] > 1e9:
                            st.metric("Market Cap", f"${ticker_info['market_cap']/1e9:.2f}B")
                        else:
                            st.metric("Market Cap", f"${ticker_info['market_cap']/1e6:.2f}M")
                    st.write(f"**Sector:** {ticker_info['sector']}")

                with col_c:
                    st.write(f"**Industry:** {ticker_info['industry']}")
                    if ticker_info['website']:
                        st.markdown(f"[Company Website]({ticker_info['website']})")

                st.markdown("---")
                st.markdown(f"**{ticker_info['name']}**")
                st.write(ticker_info['description'])
            else:
                st.info(f"No information found for {selected_ticker} on Yahoo Finance")

    # Create three columns for summary metrics
    col1, col2, col3 = st.columns(3)

    # Congressional trades
    trades = pd.read_sql_query('''
        SELECT COUNT(*) as count,
               SUM(CASE WHEN transaction_type IN ('purchase', 'buy') THEN 1 ELSE 0 END) as buys,
               SUM(CASE WHEN transaction_type IN ('sale', 'sell') THEN 1 ELSE 0 END) as sells
        FROM congressional_trades
        WHERE ticker = ?
    ''', political_db.conn, params=(selected_ticker,))

    with col1:
        total_trades = trades['count'].iloc[0] if not trades.empty else 0
        buys = trades['buys'].iloc[0] if not trades.empty else 0
        sells = trades['sells'].iloc[0] if not trades.empty else 0
        st.metric("Congressional Trades", f"{total_trades} ({buys}B / {sells}S)")

    # Lobbying
    lobby = pd.read_sql_query('''
        SELECT SUM(amount) as total FROM lobbying WHERE ticker = ?
    ''', political_db.conn, params=(selected_ticker,))

    with col2:
        lobby_total = lobby['total'].iloc[0] if not lobby.empty and lobby['total'].iloc[0] else 0
        st.metric("Lobbying Spend", f"${lobby_total/1e6:.1f}M" if lobby_total > 0 else "$0")

    # Gov contracts
    contracts = pd.read_sql_query('''
        SELECT SUM(contract_value) as total FROM gov_contracts WHERE ticker = ?
    ''', political_db.conn, params=(selected_ticker,))

    with col3:
        contract_total = contracts['total'].iloc[0] if not contracts.empty and contracts['total'].iloc[0] else 0
        if contract_total > 1e9:
            st.metric("Gov Contracts", f"${contract_total/1e9:.2f}B")
        elif contract_total > 0:
            st.metric("Gov Contracts", f"${contract_total/1e6:.1f}M")
        else:
            st.metric("Gov Contracts", "$0")

    # Recent Congressional Trades
    st.markdown("---")
    st.subheader("📊 Recent Congressional Trades")
    recent_trades = pd.read_sql_query('''
        SELECT politician_name, party, transaction_type, transaction_date, amount_range
        FROM congressional_trades
        WHERE ticker = ?
        ORDER BY transaction_date DESC
        LIMIT 20
    ''', political_db.conn, params=(selected_ticker,))

    if not recent_trades.empty:
        recent_trades.columns = ['Politician', 'Party', 'Type', 'Date', 'Amount']
        st.dataframe(recent_trades, use_container_width=True)
    else:
        st.info("No congressional trades for this ticker")

    # Lobbying Details
    if lobby_total > 0:
        st.markdown("---")
        st.subheader("🏛️ Lobbying Activity")
        lobby_details = pd.read_sql_query('''
            SELECT report_year, report_quarter, SUM(amount) as total, COUNT(*) as records
            FROM lobbying
            WHERE ticker = ?
            GROUP BY report_year, report_quarter
            ORDER BY report_year DESC, report_quarter DESC
            LIMIT 10
        ''', political_db.conn, params=(selected_ticker,))

        if not lobby_details.empty:
            lobby_details['total'] = lobby_details['total'].apply(lambda x: f"${x/1e6:.2f}M")
            lobby_details.columns = ['Year', 'Quarter', 'Total Spent', 'Records']
            st.dataframe(lobby_details, use_container_width=True)

    # Gov Contracts Details
    if contract_total > 0:
        st.markdown("---")
        st.subheader("💼 Government Contracts")
        contract_details = pd.read_sql_query('''
            SELECT year, quarter, SUM(contract_value) as total, COUNT(*) as contracts
            FROM gov_contracts
            WHERE ticker = ?
            GROUP BY year, quarter
            ORDER BY year DESC, quarter DESC
            LIMIT 10
        ''', political_db.conn, params=(selected_ticker,))

        if not contract_details.empty:
            contract_details['total'] = contract_details['total'].apply(
                lambda x: f"${x/1e9:.2f}B" if x > 1e9 else f"${x/1e6:.1f}M"
            )
            contract_details.columns = ['Year', 'Quarter', 'Total Value', 'Contracts']
            st.dataframe(contract_details, use_container_width=True)

    # Off-Exchange (Dark Pool) Trading
    st.markdown("---")
    st.subheader("🌑 Off-Exchange / Dark Pool Trading")
    st.markdown("**Track institutional dark pool and alternative venue trading activity**")

    try:
        scraper = QuiverQuantScraper()
        # Fetch all data and filter client-side (API filter can timeout)
        darkpool_data = scraper.scrape_off_exchange()
        scraper.close()

        if darkpool_data is not None and not darkpool_data.empty:
            # Filter for selected ticker
            darkpool_data = darkpool_data[darkpool_data['Ticker'] == selected_ticker].copy()

            if darkpool_data.empty:
                st.info(f"No dark pool trading data available for {selected_ticker}")
            else:
                # Convert Date column to datetime for proper sorting/plotting
                darkpool_data['Date'] = pd.to_datetime(darkpool_data['Date'])
                darkpool_data = darkpool_data.sort_values('Date')

                # Summary metrics
                col1, col2, col3 = st.columns(3)

                with col1:
                    avg_dpi = darkpool_data['DPI'].mean() if 'DPI' in darkpool_data.columns else 0
                    st.metric("Avg Dark Pool Index", f"{avg_dpi:.2f}%")

                with col2:
                    total_otc = darkpool_data['OTC_Total'].sum() if 'OTC_Total' in darkpool_data.columns else 0
                    st.metric("Total OTC Volume", f"{total_otc/1e6:.1f}M")

                with col3:
                    avg_short = darkpool_data['OTC_Short'].mean() if 'OTC_Short' in darkpool_data.columns else 0
                    st.metric("Avg OTC Short Vol", f"{avg_short/1e3:.1f}K")

                # Chart: Dark Pool Index over time
                if 'DPI' in darkpool_data.columns and len(darkpool_data) > 0:
                    fig = go.Figure()

                    fig.add_trace(go.Scatter(
                        x=darkpool_data['Date'],
                        y=darkpool_data['DPI'],
                        mode='lines+markers',
                        name='Dark Pool Index',
                        line=dict(color='purple', width=2),
                        marker=dict(size=6)
                    ))

                    fig.update_layout(
                        title=f"{selected_ticker} - Dark Pool Index Trend ({len(darkpool_data)} trading days)",
                        xaxis_title="Date",
                        yaxis_title="Dark Pool Index (%)",
                        height=400,
                        hovermode='x unified',
                        showlegend=True
                    )

                    st.plotly_chart(fig, use_container_width=True)

                # Chart: OTC Volume breakdown
                if 'OTC_Total' in darkpool_data.columns and 'OTC_Short' in darkpool_data.columns and len(darkpool_data) > 0:
                    fig2 = go.Figure()

                    fig2.add_trace(go.Scatter(
                        x=darkpool_data['Date'],
                        y=darkpool_data['OTC_Total'],
                        mode='lines',
                        name='Total OTC Volume',
                        line=dict(color='blue', width=2),
                        fill='tozeroy'
                    ))

                    fig2.add_trace(go.Scatter(
                        x=darkpool_data['Date'],
                        y=darkpool_data['OTC_Short'],
                        mode='lines',
                        name='OTC Short Volume',
                        line=dict(color='red', width=2)
                    ))

                    fig2.update_layout(
                        title=f"{selected_ticker} - OTC/Dark Pool Volume",
                        xaxis_title="Date",
                        yaxis_title="Volume",
                        height=400,
                        hovermode='x unified',
                        showlegend=True
                    )

                    st.plotly_chart(fig2, use_container_width=True)

                # Show recent data table
                st.markdown(f"**Recent Dark Pool Activity ({min(20, len(darkpool_data))} most recent days)**")
                recent_dp = darkpool_data.tail(20).copy()

                # Drop scraped_at before formatting
                if 'scraped_at' in recent_dp.columns:
                    recent_dp = recent_dp.drop(columns=['scraped_at'])

                # Format date
                recent_dp['Date'] = recent_dp['Date'].dt.strftime('%Y-%m-%d')

                # Select and rename columns for display
                display_dp = recent_dp[['Date', 'OTC_Short', 'OTC_Total', 'DPI']].copy()
                display_dp.columns = ['Date', 'OTC Short Vol', 'OTC Total Vol', 'Dark Pool Index (%)']

                st.dataframe(display_dp, use_container_width=True)

        else:
            st.info(f"No dark pool trading data available for {selected_ticker}")

    except Exception as e:
        st.warning(f"Unable to fetch dark pool data: {str(e)}")


def display_money_flow_correlations(political_db):
    """Display correlations between congressional trades and gov contracts/lobbying"""
    st.header("🔥 Money Flow Correlations")
    st.markdown("**Politicians trading companies that receive government money or lobby heavily**")

    cursor = political_db.conn.cursor()

    # Politicians trading companies with gov contracts
    st.subheader("💼 Politicians Trading Companies With Government Contracts")

    contracts_correlation = pd.read_sql_query('''
        SELECT
            ct.politician_name,
            ct.party,
            ct.ticker,
            ct.transaction_type,
            ct.transaction_date,
            ct.amount_range,
            SUM(gc.contract_value) as total_contracts
        FROM congressional_trades ct
        JOIN gov_contracts gc ON ct.ticker = gc.ticker
        WHERE ct.transaction_date >= date('2025-01-01')
        GROUP BY ct.politician_name, ct.ticker, ct.transaction_type, ct.transaction_date
        ORDER BY total_contracts DESC, ct.transaction_date DESC
        LIMIT 50
    ''', political_db.conn)

    if not contracts_correlation.empty:
        # Format for display
        display_df = contracts_correlation.copy()
        display_df['total_contracts'] = display_df['total_contracts'].apply(
            lambda x: f"${x/1e9:.2f}B" if x > 1e9 else f"${x/1e6:.1f}M"
        )
        display_df.columns = ['Politician', 'Party', 'Ticker', 'Type', 'Date', 'Amount', 'Gov Contracts']
        st.dataframe(display_df.head(30), use_container_width=True)
    else:
        st.info("No correlations found between congressional trades and government contracts")

    st.markdown("---")

    # Politicians trading companies that lobby
    st.subheader("🏛️ Politicians Trading Companies That Lobby Heavily")

    lobby_correlation = pd.read_sql_query('''
        SELECT
            ct.politician_name,
            ct.party,
            ct.ticker,
            ct.transaction_type,
            ct.transaction_date,
            ct.amount_range,
            SUM(l.amount) as total_lobbying
        FROM congressional_trades ct
        JOIN lobbying l ON ct.ticker = l.ticker
        WHERE ct.transaction_date >= date('2025-01-01')
        AND l.amount IS NOT NULL
        GROUP BY ct.politician_name, ct.ticker, ct.transaction_type, ct.transaction_date
        ORDER BY total_lobbying DESC, ct.transaction_date DESC
        LIMIT 50
    ''', political_db.conn)

    if not lobby_correlation.empty:
        # Format for display
        display_df = lobby_correlation.copy()
        display_df['total_lobbying'] = display_df['total_lobbying'].apply(lambda x: f"${x/1e6:.1f}M")
        display_df.columns = ['Politician', 'Party', 'Ticker', 'Type', 'Date', 'Amount', 'Lobbying $']
        st.dataframe(display_df.head(30), use_container_width=True)
    else:
        st.info("No correlations found between congressional trades and lobbying")

    st.markdown("---")

    # Summary: Most suspicious tickers
    st.subheader("⚠️ Most Traded Tickers With Government Money Flow")

    suspicious_tickers = pd.read_sql_query('''
        SELECT
            ct.ticker,
            COUNT(DISTINCT ct.politician_name) as politicians_trading,
            COUNT(*) as total_trades,
            COALESCE(SUM(gc.contract_value), 0) as gov_contracts,
            COALESCE(SUM(l.amount), 0) as lobbying_spend
        FROM congressional_trades ct
        LEFT JOIN gov_contracts gc ON ct.ticker = gc.ticker
        LEFT JOIN lobbying l ON ct.ticker = l.ticker
        WHERE ct.transaction_date >= date('2025-01-01')
        GROUP BY ct.ticker
        HAVING gov_contracts > 0 OR lobbying_spend > 0
        ORDER BY total_trades DESC, gov_contracts DESC
        LIMIT 20
    ''', political_db.conn)

    if not suspicious_tickers.empty:
        display_df = suspicious_tickers.copy()
        display_df['gov_contracts'] = display_df['gov_contracts'].apply(
            lambda x: f"${x/1e9:.2f}B" if x > 1e9 else f"${x/1e6:.1f}M" if x > 0 else "$0"
        )
        display_df['lobbying_spend'] = display_df['lobbying_spend'].apply(
            lambda x: f"${x/1e6:.1f}M" if x > 0 else "$0"
        )
        display_df.columns = ['Ticker', 'Politicians Trading', 'Total Trades', 'Gov Contracts', 'Lobbying']
        st.dataframe(display_df, use_container_width=True)


def display_performance_tracker(political_db):
    """Display politician trading performance and returns"""
    st.header("📈 Performance Tracker")
    st.markdown("**Track politician trading returns from buy to sell and identify suspicious timing**")

    # Get database path
    db_path = political_db.db_path

    # Performance leaderboard
    st.subheader("🏆 Performance Leaderboard")
    st.markdown("Politicians with at least 3 roundtrip trades (buy → sell)")

    with st.spinner("Calculating returns... This may take a minute as we fetch historical prices..."):
        try:
            leaderboard = get_leaderboard(db_path, min_trades=3)

            if leaderboard.empty:
                st.warning("""
                ⚠️ **Not enough data for performance analysis yet**

                Performance tracking requires politicians to have:
                - At least 3 completed buy → sell pairs
                - Historical price data available

                Keep scraping data and check back later!
                """)
                return

            # Display summary metrics
            col1, col2, col3, col4 = st.columns(4)

            with col1:
                st.metric("Politicians Analyzed", len(leaderboard))

            with col2:
                avg_return = leaderboard['avg_return'].mean()
                st.metric("Average Return", f"{avg_return:.2f}%",
                         delta=f"{avg_return:.2f}%")

            with col3:
                total_trades = leaderboard['num_trades'].sum()
                st.metric("Total Roundtrip Trades", int(total_trades))

            with col4:
                best_performer = leaderboard.iloc[0]
                st.metric("Top Performer", best_performer['politician_name'],
                         delta=f"{best_performer['avg_return']:.2f}%")

            # Display leaderboard table
            st.markdown("---")
            st.subheader("📊 Full Leaderboard")

            display_lb = leaderboard.copy()

            # Format columns
            display_lb['avg_return'] = display_lb['avg_return'].apply(lambda x: f"{x:.2f}%")
            display_lb['median_return'] = display_lb['median_return'].apply(lambda x: f"{x:.2f}%")
            display_lb['total_return'] = display_lb['total_return'].apply(lambda x: f"{x:.2f}%")
            display_lb['avg_holding_days'] = display_lb['avg_holding_days'].apply(lambda x: f"{x:.0f}")

            # Select and rename columns
            display_cols = display_lb[['politician_name', 'party', 'num_trades', 'avg_return',
                                       'median_return', 'avg_holding_days']].copy()
            display_cols.columns = ['Politician', 'Party', 'Trades', 'Avg Return', 'Median Return', 'Avg Hold Days']

            # Color code by return
            st.dataframe(display_cols, use_container_width=True)

            # Chart: Performance comparison
            st.markdown("---")
            st.subheader("📊 Politician Trading Performance")
            st.markdown("*Comparing average returns across all roundtrip trades*")

            # Create single combined chart with all politicians
            fig = go.Figure()

            # Sort by return for better visualization
            sorted_lb = leaderboard.sort_values('avg_return', ascending=True)

            # Dynamic color based on positive/negative returns
            colors = ['#00CC00' if x > 0 else '#FF4444' for x in sorted_lb['avg_return']]

            fig.add_trace(go.Bar(
                y=sorted_lb['politician_name'],
                x=sorted_lb['avg_return'],
                orientation='h',
                marker=dict(color=colors),
                text=sorted_lb['avg_return'].apply(lambda x: f"{x:.1f}%"),
                textposition='outside',
                hovertemplate='<b>%{y}</b><br>Avg Return: %{x:.2f}%<br>Party: %{customdata[0]}<br>Trades: %{customdata[1]}<extra></extra>',
                customdata=list(zip(sorted_lb['party'], sorted_lb['num_trades'].astype(int)))
            ))

            # Add vertical line at 0%
            fig.add_vline(x=0, line_dash="dash", line_color="gray", opacity=0.5)

            fig.update_layout(
                title="All Politicians Ranked by Average Trading Return",
                xaxis_title="Average Return (%)",
                yaxis_title="",
                height=max(400, len(sorted_lb) * 40),  # Dynamic height based on number of politicians
                showlegend=False,
                xaxis=dict(zeroline=True, zerolinewidth=2, zerolinecolor='gray'),
                margin=dict(l=150)  # More space for names
            )

            st.plotly_chart(fig, use_container_width=True)

            # Key insights
            st.markdown("---")
            st.subheader("📈 Key Insights")
            col1, col2, col3 = st.columns(3)

            with col1:
                profitable = len(leaderboard[leaderboard['avg_return'] > 0])
                st.metric("Profitable Traders", f"{profitable}/{len(leaderboard)}",
                         delta=f"{(profitable/len(leaderboard)*100):.0f}%" if len(leaderboard) > 0 else "0%")

            with col2:
                if len(leaderboard) > 0:
                    best_return = leaderboard['avg_return'].max()
                    st.metric("Best Return", f"{best_return:.2f}%", delta="🏆")

            with col3:
                if len(leaderboard) > 0:
                    worst_return = leaderboard['avg_return'].min()
                    st.metric("Worst Return", f"{worst_return:.2f}%", delta="⚠️")

        except Exception as e:
            st.error(f"Error calculating performance: {str(e)}")
            st.info("Make sure you have congressional trade data and internet connection for price fetching")
            return

    # Individual politician deep dive
    st.markdown("---")
    st.subheader("🔍 Individual Politician Performance")

    politician_list = leaderboard['politician_name'].tolist() if not leaderboard.empty else []

    if politician_list:
        selected_politician = st.selectbox(
            "Select politician for detailed analysis:",
            [''] + politician_list
        )

        if selected_politician:
            with st.spinner(f"Loading {selected_politician}'s trading performance..."):
                try:
                    perf = get_politician_performance(db_path, selected_politician)

                    if not perf.empty:
                        # Add suspicious flags
                        perf = flag_suspicious_timing(perf)

                        # Summary metrics
                        col1, col2, col3, col4 = st.columns(4)

                        with col1:
                            st.metric("Total Trades", len(perf))

                        with col2:
                            avg_ret = perf['return_pct'].mean()
                            st.metric("Avg Return", f"{avg_ret:.2f}%",
                                     delta=f"{avg_ret:.2f}%")

                        with col3:
                            total_profit = perf['estimated_profit'].sum()
                            if total_profit > 0:
                                st.metric("Est. Total Profit", f"${total_profit/1e3:.1f}K")
                            else:
                                st.metric("Est. Total Profit", f"${total_profit/1e3:.1f}K")

                        with col4:
                            suspicious = len(perf[perf['suspicious_flags'] != ''])
                            st.metric("Suspicious Flags", suspicious)

                        # Trade details table
                        st.markdown("---")
                        st.subheader("📋 All Roundtrip Trades")

                        display_perf = perf[['ticker', 'buy_date', 'sell_date', 'buy_price', 'sell_price',
                                            'return_pct', 'holding_period_days', 'estimated_profit',
                                            'suspicious_flags']].copy()

                        # Format columns
                        display_perf['buy_price'] = display_perf['buy_price'].apply(lambda x: f"${x:.2f}")
                        display_perf['sell_price'] = display_perf['sell_price'].apply(lambda x: f"${x:.2f}")
                        display_perf['return_pct'] = display_perf['return_pct'].apply(lambda x: f"{x:.2f}%")
                        display_perf['estimated_profit'] = display_perf['estimated_profit'].apply(
                            lambda x: f"${x/1e3:.1f}K" if pd.notna(x) else "N/A"
                        )

                        display_perf.columns = ['Ticker', 'Buy Date', 'Sell Date', 'Buy Price', 'Sell Price',
                                               'Return %', 'Hold Days', 'Est. Profit', 'Flags']

                        st.dataframe(display_perf, use_container_width=True)

                        # Performance chart
                        st.markdown("---")
                        st.subheader("📈 Trading Performance Over Time")
                        st.markdown(f"*Each point represents a completed buy→sell trade by {selected_politician}*")

                        fig = go.Figure()

                        # Separate profitable vs unprofitable trades
                        profitable = perf[perf['return_pct'] > 0]
                        unprofitable = perf[perf['return_pct'] <= 0]

                        # Add profitable trades (green)
                        if not profitable.empty:
                            fig.add_trace(go.Scatter(
                                x=profitable['sell_date'],
                                y=profitable['return_pct'],
                                mode='markers+text',
                                marker=dict(size=12, color='#00CC00', symbol='circle'),
                                text=profitable['ticker'],
                                textposition='top center',
                                name='Profitable',
                                hovertemplate='<b>%{text}</b><br>Sold: %{x}<br>Return: %{y:.2f}%<br>🟢 PROFIT<extra></extra>'
                            ))

                        # Add unprofitable trades (red)
                        if not unprofitable.empty:
                            fig.add_trace(go.Scatter(
                                x=unprofitable['sell_date'],
                                y=unprofitable['return_pct'],
                                mode='markers+text',
                                marker=dict(size=12, color='#FF4444', symbol='circle'),
                                text=unprofitable['ticker'],
                                textposition='bottom center',
                                name='Loss',
                                hovertemplate='<b>%{text}</b><br>Sold: %{x}<br>Return: %{y:.2f}%<br>🔴 LOSS<extra></extra>'
                            ))

                        # Add horizontal line at 0% (break-even)
                        fig.add_hline(y=0, line_dash="dash", line_color="gray", opacity=0.5,
                                     annotation_text="Break Even", annotation_position="right")

                        fig.update_layout(
                            title=f"{selected_politician} - Chronological Trading Results",
                            xaxis_title="Trade Close Date (when sold)",
                            yaxis_title="Return % (gain or loss)",
                            height=500,
                            hovermode='closest',
                            showlegend=True,
                            legend=dict(yanchor="top", y=0.99, xanchor="left", x=0.01)
                        )

                        st.plotly_chart(fig, use_container_width=True)

                        # Summary of this chart
                        wins = len(profitable)
                        losses = len(unprofitable)
                        st.info(f"📊 **Win/Loss Ratio:** {wins} profitable trades vs {losses} losses = {(wins/(wins+losses)*100):.0f}% win rate")

                        # Suspicious timing analysis
                        if suspicious > 0:
                            st.markdown("---")
                            st.subheader("⚠️ Suspicious Timing Analysis")
                            suspicious_trades = perf[perf['suspicious_flags'] != '']

                            st.warning(f"Found {len(suspicious_trades)} trades with suspicious characteristics:")

                            for idx, trade in suspicious_trades.iterrows():
                                with st.expander(f"🚩 {trade['ticker']} - {trade['buy_date']} to {trade['sell_date']}"):
                                    col1, col2 = st.columns(2)

                                    with col1:
                                        st.write(f"**Return:** {trade['return_pct']:.2f}%")
                                        st.write(f"**Holding Period:** {trade['holding_period_days']} days")
                                        st.write(f"**Buy Filing Delay:** {trade['buy_filing_delay']} days")

                                    with col2:
                                        st.write(f"**Buy Price:** ${trade['buy_price']:.2f}")
                                        st.write(f"**Sell Price:** ${trade['sell_price']:.2f}")
                                        if pd.notna(trade['estimated_profit']):
                                            st.write(f"**Est. Profit:** ${trade['estimated_profit']/1e3:.1f}K")

                                    st.write(f"**Flags:** {trade['suspicious_flags']}")

                except Exception as e:
                    st.error(f"Error loading politician performance: {str(e)}")


def display_open_positions(political_db):
    """Display open positions (stocks politicians are currently holding)"""
    st.header("📊 Open Positions")
    st.markdown("**What politicians are currently holding - their current bets on the market**")

    db_path = political_db.db_path

    with st.spinner("Loading open positions..."):
        try:
            open_pos = get_open_positions_summary(db_path)

            if open_pos.empty:
                st.warning("""
                ⚠️ **No open positions calculated yet**

                Run the open positions calculator:
                ```bash
                python precalculate_open_positions.py
                ```

                This will find all stocks politicians have bought but not yet sold,
                and calculate their current unrealized gains/losses.
                """)
                return

            # Summary metrics
            col1, col2, col3, col4 = st.columns(4)

            with col1:
                st.metric("Total Open Positions", len(open_pos))

            with col2:
                unique_pols = open_pos['politician_name'].nunique()
                st.metric("Politicians Holding", unique_pols)

            with col3:
                avg_return = open_pos['unrealized_return_pct'].mean()
                st.metric("Avg Unrealized Return", f"{avg_return:.2f}%",
                         delta=f"{avg_return:.2f}%")

            with col4:
                total_unrealized = open_pos['unrealized_profit'].sum()
                if pd.notna(total_unrealized):
                    st.metric("Total Unrealized P/L", f"${total_unrealized/1e6:.1f}M")

            # Skip industry data fetching for now (too slow - 1000+ API calls)
            # TODO: Add sector/industry to cache when calculating positions

            # Top unrealized gains
            st.markdown("---")
            st.subheader("🚀 Top 20 Unrealized Gains")
            st.markdown("*Stocks politicians are currently winning on*")

            top_gains = open_pos.nlargest(20, 'unrealized_return_pct')

            # Select columns based on what's available (sector may not be in cache yet)
            base_cols = ['politician_name', 'party', 'ticker']
            if 'sector' in open_pos.columns:
                base_cols.append('sector')
            base_cols.extend(['buy_date', 'buy_price', 'current_price', 'unrealized_return_pct',
                             'days_held', 'unrealized_profit'])

            display_gains = top_gains[base_cols].copy()

            display_gains['buy_price'] = display_gains['buy_price'].apply(lambda x: f"${x:.2f}" if pd.notna(x) else "")
            display_gains['current_price'] = display_gains['current_price'].apply(lambda x: f"${x:.2f}" if pd.notna(x) else "")
            display_gains['unrealized_return_pct'] = display_gains['unrealized_return_pct'].apply(lambda x: f"{x:.2f}%" if pd.notna(x) else "")
            display_gains['unrealized_profit'] = display_gains['unrealized_profit'].apply(
                lambda x: f"${x/1e3:.1f}K" if pd.notna(x) else ""
            )

            # Set column names based on what we have
            col_names = ['Politician', 'Party', 'Ticker']
            if 'sector' in open_pos.columns:
                col_names.append('Sector')
            col_names.extend(['Buy Date', 'Buy Price', 'Current', 'Return %', 'Days Held', 'Est. Profit'])
            display_gains.columns = col_names
            st.dataframe(display_gains, use_container_width=True)

            # Top unrealized losses
            st.markdown("---")
            st.subheader("📉 Top 20 Unrealized Losses")
            st.markdown("*Stocks politicians are currently losing on (bag-holding)*")

            top_losses = open_pos.nsmallest(20, 'unrealized_return_pct')

            # Select columns based on what's available (sector may not be in cache yet)
            base_cols_loss = ['politician_name', 'party', 'ticker']
            if 'sector' in open_pos.columns:
                base_cols_loss.append('sector')
            base_cols_loss.extend(['buy_date', 'buy_price', 'current_price', 'unrealized_return_pct',
                                  'days_held', 'unrealized_profit'])

            display_losses = top_losses[base_cols_loss].copy()

            display_losses['buy_price'] = display_losses['buy_price'].apply(lambda x: f"${x:.2f}" if pd.notna(x) else "")
            display_losses['current_price'] = display_losses['current_price'].apply(lambda x: f"${x:.2f}" if pd.notna(x) else "")
            display_losses['unrealized_return_pct'] = display_losses['unrealized_return_pct'].apply(lambda x: f"{x:.2f}%" if pd.notna(x) else "")
            display_losses['unrealized_profit'] = display_losses['unrealized_profit'].apply(
                lambda x: f"${x/1e3:.1f}K" if pd.notna(x) else ""
            )

            # Set column names based on what we have
            col_names_loss = ['Politician', 'Party', 'Ticker']
            if 'sector' in open_pos.columns:
                col_names_loss.append('Sector')
            col_names_loss.extend(['Buy Date', 'Buy Price', 'Current', 'Return %', 'Days Held', 'Est. Loss'])
            display_losses.columns = col_names_loss
            st.dataframe(display_losses, use_container_width=True)

            # Market outlook based on holdings (only if sector data is available)
            if 'sector' in open_pos.columns:
                st.markdown("---")
                st.subheader("🔮 Market Outlook Based on Political Holdings")
                st.markdown("*Where the 'smart money' (politicians with CEO access) is positioned*")

                # Calculate bullish/bearish sentiment by sector
                sector_sentiment = open_pos.groupby('sector').agg({
                    'unrealized_return_pct': ['mean', 'count'],
                    'politician_name': 'nunique'
                }).reset_index()

                sector_sentiment.columns = ['Sector', 'Avg Return', 'Position Count', 'Politician Count']
                sector_sentiment = sector_sentiment[sector_sentiment['Position Count'] >= 3]  # At least 3 positions
                sector_sentiment = sector_sentiment.sort_values('Avg Return', ascending=False)

                col1, col2 = st.columns(2)

                with col1:
                    st.markdown("**🟢 Most Bullish Sectors** (High conviction, positive returns)")
                    bullish = sector_sentiment[sector_sentiment['Avg Return'] > 0].head(5)

                    for idx, row in bullish.iterrows():
                        # Terminal-style sector box
                        st.markdown(f"""
                        <div style='border: 1px solid #00ff00; padding: 10px; margin: 8px 0; background-color: #0a0a0a;'>
                            <div style='color: #00ff00; font-weight: bold; margin-bottom: 8px; font-size: 14px;'>{row['Sector']}</div>
                            <div style='display: flex; gap: 8px; flex-wrap: wrap;'>
                                <div style='border: 1px solid #00ff00; padding: 4px 8px; background-color: #000000; font-size: 11px;'>
                                    Return: {row['Avg Return']:.1f}%
                                </div>
                                <div style='border: 1px solid #00ff00; padding: 4px 8px; background-color: #000000; font-size: 11px;'>
                                    Positions: {int(row['Position Count'])}
                                </div>
                                <div style='border: 1px solid #00ff00; padding: 4px 8px; background-color: #000000; font-size: 11px;'>
                                    Politicians: {int(row['Politician Count'])}
                                </div>
                            </div>
                        </div>
                        """, unsafe_allow_html=True)

                with col2:
                    st.markdown("**🔴 Most Bearish Sectors** (Underwater positions)")
                    bearish = sector_sentiment[sector_sentiment['Avg Return'] <= 0].tail(5)

                    for idx, row in bearish.iterrows():
                        # Terminal-style sector box with red accent for bearish
                        st.markdown(f"""
                        <div style='border: 1px solid #ff4444; padding: 10px; margin: 8px 0; background-color: #0a0a0a;'>
                            <div style='color: #ff4444; font-weight: bold; margin-bottom: 8px; font-size: 14px;'>{row['Sector']}</div>
                            <div style='display: flex; gap: 8px; flex-wrap: wrap;'>
                                <div style='border: 1px solid #ff4444; padding: 4px 8px; background-color: #000000; font-size: 11px; color: #ff4444;'>
                                    Return: {row['Avg Return']:.1f}%
                                </div>
                                <div style='border: 1px solid #ff4444; padding: 4px 8px; background-color: #000000; font-size: 11px; color: #00ff00;'>
                                    Positions: {int(row['Position Count'])}
                                </div>
                                <div style='border: 1px solid #ff4444; padding: 4px 8px; background-color: #000000; font-size: 11px; color: #00ff00;'>
                                    Politicians: {int(row['Politician Count'])}
                                </div>
                            </div>
                        </div>
                        """, unsafe_allow_html=True)
            else:
                st.markdown("---")
                st.info("💡 **Sector analysis will be available after recalculating open positions**\n\nRun `python precalculate_open_positions.py` to add sector data to the cache.")

        except Exception as e:
            st.error(f"Error loading open positions: {str(e)}")
            st.info("Make sure you've run: python precalculate_open_positions.py")


def display_political_trades_page():
    """Main page for political trades"""
    st.title("🏛️ Money Flow Intelligence")
    st.markdown("Track congressional trades, lobbying, government contracts, and institutional investors")
    st.markdown("---")

    political_db = get_political_db()

    # Tab navigation for all money flow data
    tab1, tab2, tab3, tab4, tab5, tab6, tab7, tab8 = st.tabs([
        "Congressional Trades",
        "📈 Performance Tracker",
        "📊 Open Positions",
        "Lobbying",
        "Gov Contracts",
        "💰 Correlations",
        "🔍 Ticker Deep Dive",
        "13F Holdings"
    ])

    with tab1:
        display_congressional_trades(political_db)

    with tab2:
        display_performance_tracker(political_db)

    with tab3:
        display_open_positions(political_db)

    with tab4:
        display_lobbying_data(political_db)

    with tab5:
        display_gov_contracts_data(political_db)

    with tab6:
        display_money_flow_correlations(political_db)

    with tab7:
        display_ticker_deep_dive(political_db)

    with tab8:
        display_institutional_holdings(political_db)

    # Footer
    st.markdown("---")
    st.markdown(f"*Last updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*")


def display_market_overview_page():
    """Main page for market overview"""
    # Initialize database and analyzer
    db = get_database()
    analyzer = get_analyzer()

    # Main dashboard
    display_header()

    # Check if we have data
    stats = db.get_database_stats()
    has_sector_data = stats.get('total_sector_snapshots', 0) > 0
    has_stock_data = stats.get('total_stock_snapshots', 0) > 0

    if not has_sector_data and not has_stock_data:
        st.warning("""
        ⚠️ **No data available yet!**

        To populate the dashboard:
        1. Run the main scraper: `python main.py scrape`
        2. Or run the scheduler: `python scheduler.py`

        The dashboard will automatically update once data is collected.
        """)
        return

    if not has_sector_data:
        st.info("ℹ️ Note: Sector performance data is not available. Showing stock movers only.")

    # Display all sections
    try:
        display_market_summary(analyzer)
        st.markdown("---")

        display_sector_performance(db)
        st.markdown("---")

        display_money_flow(analyzer)
        st.markdown("---")

        display_sector_rotation(analyzer)
        st.markdown("---")

        display_top_movers(db)
        st.markdown("---")

        display_unusual_volume(db)
        st.markdown("---")

        display_alerts(analyzer)

    except Exception as e:
        st.error(f"Error displaying dashboard: {e}")
        st.info("Try refreshing the data or running the scraper again.")

    # Footer
    st.markdown("---")
    st.markdown(f"*Last updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*")


def main():
    """Main dashboard application"""
    # Sidebar navigation
    st.sidebar.title("📊 Navigation")

    # Page selector
    page = st.sidebar.radio(
        "Select Page:",
        ["Market Overview", "Money Flow Intelligence"],
        index=0
    )

    st.sidebar.markdown("---")
    st.sidebar.title("⚙️ Settings")

    # Refresh button
    if st.sidebar.button("🔄 Refresh Data"):
        st.cache_resource.clear()
        st.rerun()

    st.sidebar.markdown("---")

    # Display appropriate database stats based on page
    if page == "Market Overview":
        db = get_database()
        display_database_stats(db)
    else:
        # Create a fresh database connection for sidebar stats (to avoid threading issues)
        stats_db = PoliticalTradesDatabase()
        st.sidebar.header("🏛️ Money Flow Stats")

        try:
            cursor = stats_db.conn.cursor()

            # Get counts
            congressional = cursor.execute('SELECT COUNT(*) FROM congressional_trades').fetchone()[0]
            lobbying = cursor.execute('SELECT COUNT(*) FROM lobbying').fetchone()[0]
            contracts = cursor.execute('SELECT COUNT(*) FROM gov_contracts').fetchone()[0]
            holdings = cursor.execute('SELECT COUNT(*) FROM institutional_13f').fetchone()[0]

            st.sidebar.metric("Congressional Trades", f"{congressional:,}")
            st.sidebar.metric("Lobbying Records", f"{lobbying:,}")
            st.sidebar.metric("Gov Contracts", f"{contracts:,}")
            st.sidebar.metric("13F Holdings", f"{holdings:,}")

            # Total data points
            total = congressional + lobbying + contracts + holdings
            st.sidebar.markdown("---")
            st.sidebar.metric("**Total Data Points**", f"{total:,}")
        finally:
            stats_db.close()

    # Display selected page
    if page == "Market Overview":
        display_market_overview_page()
    else:  # Money Flow Intelligence
        display_political_trades_page()


if __name__ == '__main__':
    main()
