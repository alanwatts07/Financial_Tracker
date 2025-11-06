# Finviz Financial Tracker

A comprehensive Python-based financial data scraper and analyzer that tracks market movements, sector rotations, and money flows using free data from Finviz.

![Money Flow Intelligence Dashboard](assets/screenshot_fin.png)
*Real-time political trading tracker showing congressional positions, unrealized gains, and money flow intelligence*

## Features

- **Automated Data Collection**: Scrapes sector performance, top gainers/losers, most active stocks, and unusual volume from Finviz
- **Money Flow Analysis**: Identifies where money is flowing in and out of sectors
- **Sector Rotation Tracking**: Detects market rotation patterns and momentum
- **Interactive Dashboard**: Real-time Streamlit dashboard with visualizations
- **Automated Scheduling**: Run scrapers at regular intervals during market hours
- **Historical Data**: SQLite database for storing and analyzing historical trends
- **Market Alerts**: Get notified of unusual market activity

## Project Structure

```
finviz-tracker/
├── scrapers/
│   ├── base_scraper.py      # Base scraping utilities
│   ├── sector_scraper.py    # Sector performance scraper
│   └── movers_scraper.py    # Top movers scraper
├── data/
│   ├── models.py            # Data models
│   ├── database.py          # Database operations
│   └── finviz_tracker.db    # SQLite database (created on first run)
├── analysis/
│   └── money_flow.py        # Money flow analysis engine
├── dashboard/
│   └── app.py               # Streamlit dashboard
├── config.py                # Configuration settings
├── main.py                  # Main CLI interface
├── scheduler.py             # Automated scheduler
└── requirements.txt         # Python dependencies
```

## Installation

### 1. Clone or Download

```bash
cd finviz-tracker
```

### 2. Create Virtual Environment (Recommended)

```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

## Usage

### Quick Start

```bash
# 1. Collect data
python main.py scrape

# 2. Analyze the data
python main.py analyze

# 3. Launch the dashboard
python main.py dashboard
```

### CLI Commands

#### Scrape Data Once

```bash
python main.py scrape
```

Scrapes current market data from Finviz and stores it in the database.

#### Analyze Data

```bash
python main.py analyze
```

Runs money flow analysis and displays a comprehensive market report including:
- Market summary
- Sector rotation patterns
- Money flow (in/out by sector)
- Market alerts

#### Launch Dashboard

```bash
python main.py dashboard
```

Launches an interactive Streamlit dashboard at `http://localhost:8501` with:
- Real-time sector performance charts
- Top gainers and losers
- Unusual volume tracking
- Money flow visualizations
- Market alerts

Options:
```bash
python main.py dashboard --port 8080  # Use custom port
```

#### Show Statistics

```bash
python main.py stats
```

Displays database statistics including:
- Total snapshots collected
- Unique tickers tracked
- Database size
- Data age

#### Clean Up Old Data

```bash
python main.py cleanup --days 30
```

Removes data older than specified days (default: 90 days).

### Automated Scheduling

#### Run Continuously (Recommended)

```bash
python scheduler.py
```

Runs the scraper every hour (configurable) during market hours (9 AM - 4 PM ET).

Options:
```bash
# Run once and exit
python scheduler.py --mode once

# Scrape every 30 minutes
python scheduler.py --interval 30

# Ignore market hours (scrape 24/7)
python scheduler.py --ignore-market-hours
```

## Configuration

Edit `config.py` to customize:

```python
# Scraping settings
REQUEST_DELAY = 2  # Seconds between requests
SCRAPE_INTERVAL_MINUTES = 60  # Scrape frequency

# Market hours
MARKET_OPEN_HOUR = 9
MARKET_CLOSE_HOUR = 16

# Analysis thresholds
UNUSUAL_VOLUME_THRESHOLD = 2.0  # 2x average
SECTOR_MOVE_ALERT_THRESHOLD = 2.0  # 2% move triggers alert

# Dashboard
DASHBOARD_PORT = 8501
```

## What Data is Collected?

### Sector Performance
- 11 major market sectors
- Daily, weekly, monthly, and yearly performance
- Historical trends

### Stock Movers
- **Top Gainers**: Best performing stocks
- **Top Losers**: Worst performing stocks
- **Most Active**: Highest volume stocks
- **Unusual Volume**: Stocks with abnormal volume

### For Each Stock
- Ticker and company name
- Sector and industry
- Price and percentage change
- Volume
- Market cap
- P/E ratio

## Analysis Features

### Money Flow Detection
Identifies where institutional and retail money is flowing:
- Sectors with increasing volume and positive price action (inflows)
- Sectors with increasing volume and negative price action (outflows)
- Concentration of unusual volume

### Sector Rotation Patterns
Detects market regimes:
- **Risk On**: Broad rally across sectors
- **Risk Off**: Broad selloff
- **Selective Strength**: Some sectors leading
- **Mixed**: No clear pattern

### Market Alerts
Automatic alerts for:
- Sector moves exceeding threshold (default: 2%)
- Concentrated unusual volume (5+ stocks in one sector)
- Unusual market breadth patterns

## Data Sources (All Free)

- **Finviz**: Primary source for all market data
  - No API key required
  - Respectful rate limiting (2 seconds between requests)
  - Uses both `finvizfinance` library and BeautifulSoup fallback

## Best Practices

1. **Respect Rate Limits**: The scrapers include built-in rate limiting (2 seconds between requests). Don't decrease this.

2. **Run During Market Hours**: For best results, run the scheduler during market hours (9:30 AM - 4:00 PM ET).

3. **Regular Scraping**: Run at least every hour during market hours to track intraday money flows.

4. **Data Cleanup**: Periodically clean up old data to keep database size manageable:
   ```bash
   python main.py cleanup --days 60
   ```

5. **Monitor Logs**: Check `tracker.log` for any issues or errors.

## Dashboard Features

The Streamlit dashboard provides:

- **Market Summary**: Overview metrics and stats
- **Sector Performance**: Interactive bar chart showing daily performance
- **Money Flow Analysis**:
  - Sectors with money flowing in/out
  - Most active sectors
- **Sector Rotation**:
  - Current market pattern
  - Hot and cold sectors
  - Market breadth indicators
- **Top Movers**: Real-time gainers and losers
- **Unusual Volume**: Stocks and sectors with unusual activity
- **Market Alerts**: Automatic notifications of unusual activity

## Troubleshooting

### No Data in Dashboard

Run the scraper first:
```bash
python main.py scrape
```

### Import Errors

Make sure all dependencies are installed:
```bash
pip install -r requirements.txt
```

### Finviz Blocking Requests

If you get 429 errors:
1. Increase `REQUEST_DELAY` in `config.py`
2. Decrease scraping frequency
3. Wait a few minutes before retrying

### Database Locked Error

Close any other processes accessing the database:
```bash
# Find processes
ps aux | grep python

# Kill if necessary
kill <process_id>
```

## Legal and Ethical Considerations

- ✅ Uses publicly available data from Finviz
- ✅ Respects robots.txt and rate limits
- ✅ Implements delays between requests (2 seconds)
- ✅ Proper User-Agent headers
- ❌ Do not decrease rate limits
- ❌ Do not use for commercial purposes without review
- ❌ Do not scrape aggressively

## Limitations

- Data is delayed (not real-time tick data)
- Limited to what Finviz provides for free
- No historical data before you start scraping
- Simple SQLite database (not suitable for high-frequency trading)
- US market focus

## Future Enhancements

Potential improvements:
- Add more data sources (Yahoo Finance, FRED, SEC)
- Email/SMS alerts for market events
- Machine learning for pattern recognition
- Export reports to PDF
- Mobile-responsive dashboard
- Multi-timeframe analysis
- Correlation heatmaps

## Contributing

Feel free to fork and improve this project. Suggested areas:
- Additional data sources
- More sophisticated analysis algorithms
- Enhanced visualizations
- Performance optimizations

## License

This project is for educational purposes. Ensure compliance with Finviz's terms of service when using.

## Support

For issues or questions:
1. Check the troubleshooting section
2. Review logs in `tracker.log`
3. Ensure all dependencies are installed
4. Verify Finviz is accessible

## Acknowledgments

- Data provided by [Finviz](https://finviz.com)
- Built with Python, Streamlit, Pandas, and Plotly
- Uses the `finvizfinance` library by [litman90](https://github.com/lit26/finvizfinance)

---

**Disclaimer**: This tool is for educational and informational purposes only. Not financial advice. Always do your own research before making investment decisions.
