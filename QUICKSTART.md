# Quick Start Guide

Get started with Running Metrics Analyzer in 5 minutes!

## Step 1: Install Dependencies (1 minute)

```bash
pip install -r requirements.txt
```

## Step 2: Configure Credentials (1 minute)

1. Copy the example environment file:
```bash
cp .env.example .env
```

2. Edit `.env` and add your Garmin Connect credentials:
```
GARMIN_EMAIL=your_email@example.com
GARMIN_PASSWORD=your_password
```

## Step 3: Fetch Your Data (2-3 minutes)

Download your last year of running activities:

```bash
python main.py fetch --days 365
```

You should see:
```
============================================================
FETCHING GARMIN DATA
============================================================
Successfully logged in to Garmin Connect
Fetching activities from 2023-10-23 to 2024-10-23
Found 156 running activities
...
✓ Successfully fetched and stored 156 activities
```

## Step 4: Analyze Your Progress (1 minute)

Generate insights and visualizations:

```bash
python main.py analyze
```

This will:
- Find routes you've run multiple times
- Analyze your heart rate efficiency trends
- Generate charts and reports in the `reports/` folder
- Show you where you've improved

## View Your Results

Check the `reports/` folder for:
- `fitness_report.txt` - Summary of your progress
- Various PNG charts showing your trends

## Example Output

```
============================================================
KEY INSIGHTS
============================================================

1. Strong improvement on 5.2km_120m_route_1: 8.3% more efficient over 12 runs
   Route: 5.2km_120m_route_1
   Activities: 12
   Date Range: 2024-01-15 to 2024-10-20
   Improvement: 8.3%

2. Improving on 10.1km_45m_route_2: 4.2% more efficient
   Route: 10.1km_45m_route_2
   Activities: 8
   Date Range: 2024-02-03 to 2024-10-18
   Improvement: 4.2%
```

## What's Next?

### See All Your Routes
```bash
python main.py routes
```

### Customize Analysis
```bash
# Only show routes with 5+ runs
python main.py analyze --min-activities 5

# Generate report without charts
python main.py analyze --no-plots
```

### Fetch Recent Data
```bash
# Update with last 30 days
python main.py fetch --days 30
```

## Understanding Your Results

**Heart Rate Efficiency**: The key metric is whether your average heart rate is decreasing over time for similar runs. This indicates improved cardiovascular fitness.

**Routes**: The tool groups similar runs based on:
- Distance (within 0.5 km)
- Elevation gain (within 50 m)
- Starting location (within 1 km)

**Improvement Percentage**: Shows how much more efficient you've become. For example, 8% improvement means your heart rate is 8% lower for the same effort.

## Tips for Best Results

1. **Run routes consistently** - The more times you run the same route, the better the trend analysis
2. **Wear a heart rate monitor** - Accurate HR data is essential for the analysis
3. **Mix routes** - Having 3-4 regular routes gives you multiple data points
4. **Check weekly** - Update your data weekly to see progress trends

## Troubleshooting

**No routes found?**
- Make sure you've run some routes at least 3 times
- Try: `python main.py analyze --min-activities 2`

**Login issues?**
- Double-check credentials in `.env`
- Try logging in at garmin.com to verify

**Missing heart rate data?**
- Some older activities might not have HR data
- The tool will skip these automatically

## Need Help?

Check the full README.md for:
- Detailed usage instructions
- Advanced features
- Troubleshooting guide
- Technical details
