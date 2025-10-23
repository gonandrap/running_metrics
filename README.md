# Running Metrics Analyzer

A Python tool to analyze your Garmin Connect running data and discover fitness improvements through heart rate efficiency analysis.

Unlike Strava, which primarily measures fitness improvement through high-effort activities, this tool focuses on **heart rate efficiency** - comparing similar runs over time to detect if you're running the same routes with lower heart rates, indicating improved fitness.

## Key Features

- **Fetch running data** from Garmin Connect
- **Identify similar runs** based on distance, elevation, and route location
- **Analyze heart rate efficiency trends** over time
- **Detect fitness improvements** with statistical significance
- **Generate visualizations** showing progress on specific routes
- **Create detailed reports** with actionable insights

## How It Works

The analyzer measures fitness progress by:

1. **Grouping similar runs** - Activities with similar distance, elevation gain, and starting location are grouped together
2. **Calculating HR efficiency** - For each run, it calculates a normalized heart rate metric that accounts for distance and elevation
3. **Analyzing trends** - Statistical analysis identifies if your heart rate is decreasing over time for the same routes
4. **Finding improvements** - Detects when you achieve new personal bests in efficiency

**Key insight**: Running the same route with a lower average heart rate = improved cardiovascular fitness!

## Installation

### Prerequisites

- Python 3.8+
- Garmin Connect account

### Setup

1. Clone the repository:
```bash
git clone <repository-url>
cd running_metrics
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Configure your Garmin credentials:
```bash
cp .env.example .env
# Edit .env and add your Garmin Connect email and password
```

## Usage

### 1. Fetch Your Running Data

Download your activities from Garmin Connect:

```bash
python main.py fetch --days 365
```

This will:
- Login to Garmin Connect
- Fetch all running activities from the last 365 days
- Download detailed metrics (heart rate, splits, elevation)
- Store everything in a local database

### 2. Analyze Your Progress

Generate insights and visualizations:

```bash
python main.py analyze
```

This will:
- Identify similar routes you've run multiple times
- Analyze heart rate efficiency trends for each route
- Generate insights about your fitness progress
- Create visualizations showing your improvements
- Save a detailed report

### 3. View Detected Routes

See all the routes the analyzer has identified:

```bash
python main.py routes
```

## Example Insights

The analyzer can identify patterns like:

```
Strong improvement on 5.2km_120m_route_1: 8.3% more efficient over 12 runs
  - First run (2024-01-15): Avg HR 165 bpm
  - Latest run (2024-10-20): Avg HR 152 bpm
  - Statistical Significance: ✓ Yes
```

```
Improving on 10.5km_45m_route_2: 4.2% more efficient
  - Average HR reduced by 6 bpm
  - Trend: ↓ Improving
```

## Output Files

After running analysis, you'll find:

- `reports/fitness_report.txt` - Text summary of your progress
- `reports/weekly_volume.png` - Weekly distance and HR trends
- `reports/route_comparison.png` - Comparison across different routes
- `reports/hr_trend_<route>.png` - Detailed trend for each route
- `reports/improvements_<route>.png` - Timeline of improvement milestones

## Advanced Usage

### Custom Analysis Parameters

```bash
# Analyze only routes with 5+ activities
python main.py analyze --min-activities 5

# Skip plot generation (text report only)
python main.py analyze --no-plots

# Fetch specific time period
python main.py fetch --days 180
```

### Understanding the Metrics

**HR Efficiency Score**: A normalized metric calculated as:
```
HR Efficiency = (Average HR / Distance) / Elevation Factor
```
- Lower score = better efficiency
- Accounts for both distance and elevation
- Comparable across different terrain types

**Statistical Significance**: The analyzer uses linear regression to determine if the trend is statistically significant (p < 0.05), meaning the improvement is likely real and not just random variation.

## Project Structure

```
running_metrics/
├── src/
│   ├── garmin_client.py    # Garmin Connect API client
│   ├── data_store.py        # SQLite database management
│   ├── similarity.py        # Route similarity detection
│   ├── analyzer.py          # Fitness progress analysis
│   └── visualizer.py        # Chart and report generation
├── main.py                  # Main CLI application
├── requirements.txt         # Python dependencies
├── .env.example            # Credentials template
└── README.md               # This file
```

## Privacy & Security

- Your Garmin credentials are stored locally in `.env` (not committed to git)
- All data is stored locally in SQLite databases
- No data is sent to external services
- The `.gitignore` ensures sensitive data isn't accidentally committed

## Troubleshooting

### Login Failed
- Verify your Garmin Connect credentials in `.env`
- Check if you can login at garmin.com
- Garmin may require 2FA - currently not supported by the library

### No Routes Found
- Try reducing `--min-activities` (default is 3)
- Make sure you have run some routes multiple times
- Check that activities have heart rate data

### Missing Heart Rate Data
- Ensure you wear a heart rate monitor or watch with HR sensor
- Some activities may not have HR data - they'll be skipped in analysis

## Technical Details

This tool uses the unofficial [python-garminconnect](https://github.com/cyberjunky/python-garminconnect) library to access Garmin Connect data. For official API access, you would need to apply for the Garmin Connect Developer Program.

## Contributing

Contributions are welcome! Feel free to:
- Report bugs
- Suggest new features
- Submit pull requests

## License

See LICENSE file for details.

## Acknowledgments

- [python-garminconnect](https://github.com/cyberjunky/python-garminconnect) for Garmin API access
- Inspired by the need for better fitness progress metrics beyond traditional training load