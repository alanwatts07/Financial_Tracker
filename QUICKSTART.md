# Quick Start Guide

Get up and running with Finviz Financial Tracker in 5 minutes!

## Step 1: Install Dependencies

```bash
cd finviz-tracker
pip install -r requirements.txt
```

## Step 2: Collect Your First Data

```bash
python main.py scrape
```

This will:
- Scrape current sector performance
- Get top gainers, losers, most active stocks
- Track unusual volume
- Store everything in a local SQLite database

Expected output:
```
📊 Scraping sector performance...
✓ Collected 11 sectors, stored 11 snapshots

📈 Scraping top gainers...
✓ Collected 50 stocks, stored 50 snapshots
...
```

## Step 3: View Analysis

```bash
python main.py analyze
```

You'll see:
- Market summary (advancing vs declining sectors)
- Sector rotation patterns
- Money flow analysis (which sectors money is flowing into/out of)
- Market alerts

## Step 4: Launch Dashboard

```bash
python main.py dashboard
```

Open your browser to: `http://localhost:8501`

The dashboard shows:
- Interactive sector performance charts
- Real-time money flow visualizations
- Top movers and unusual volume
- Market alerts and patterns

## Step 5: Automate Collection (Optional)

To continuously collect data during market hours:

```bash
python scheduler.py
```

This will:
- Scrape data every hour (9 AM - 4 PM ET)
- Build historical database
- Track trends over time

## Common Commands

```bash
# Collect data once
python main.py scrape

# Analyze data
python main.py analyze

# Launch dashboard
python main.py dashboard

# Show database stats
python main.py stats

# Clean old data (keep last 30 days)
python main.py cleanup --days 30

# Run scheduler continuously
python scheduler.py

# Run scheduler once and exit
python scheduler.py --mode once
```

## What to Expect

### First Run
- Collects current snapshot
- Dashboard will show current day only
- Limited historical analysis

### After 1 Day
- Can see daily trends
- Money flow patterns emerge
- Better sector rotation detection

### After 1 Week
- Historical comparisons available
- Pattern recognition improves
- Momentum analysis more accurate

## Customize Settings

Edit `config.py` to change:

```python
# How often to scrape (minutes)
SCRAPE_INTERVAL_MINUTES = 60

# Market hours (Eastern Time)
MARKET_OPEN_HOUR = 9
MARKET_CLOSE_HOUR = 16

# Alert threshold (%)
SECTOR_MOVE_ALERT_THRESHOLD = 2.0
```

## Tips for Best Results

1. **Run During Market Hours**: Data is most useful when markets are open

2. **Scrape Regularly**: Run scheduler during trading days to build history

3. **Check Dashboard Daily**: Review money flows to spot trends

4. **Monitor Alerts**: Pay attention to unusual volume and sector moves

5. **Be Patient**: More data = better analysis (give it a few days)

## Troubleshooting

### "No data available"
→ Run `python main.py scrape` first

### "Module not found"
→ Run `pip install -r requirements.txt`

### "Can't connect to Finviz"
→ Check internet connection, wait a minute and retry

### Dashboard won't start
→ Make sure port 8501 is available, or use `--port 8080`

## Next Steps

Once you're comfortable:
- Customize alert thresholds in `config.py`
- Set up scheduler to run automatically (cron/Task Scheduler)
- Export data for further analysis
- Build custom visualizations

## Need Help?

Check the full README.md for detailed documentation.

---

Happy tracking! 📈💰
