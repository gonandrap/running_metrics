#!/usr/bin/env python3
"""
Running Metrics Analyzer
Main script to fetch, analyze, and visualize running data from Garmin Connect
"""
import os
import argparse
from datetime import datetime, timedelta
from pathlib import Path
from dotenv import load_dotenv

from src.garmin_client import GarminClient
from src.data_store import ActivityStore
from src.similarity import RunSimilarityAnalyzer
from src.analyzer import FitnessAnalyzer
from src.visualizer import RunningVisualizer


def fetch_data(args):
    """Fetch running data from Garmin Connect"""
    print("\n" + "="*60)
    print("FETCHING GARMIN DATA")
    print("="*60)

    # Load credentials
    load_dotenv()
    email = os.getenv('GARMIN_EMAIL')
    password = os.getenv('GARMIN_PASSWORD')

    if not email or not password:
        print("Error: GARMIN_EMAIL and GARMIN_PASSWORD must be set in .env file")
        print("Copy .env.example to .env and fill in your credentials")
        return False

    # Initialize client
    client = GarminClient(email, password)

    if not client.login():
        print("Failed to login to Garmin Connect")
        return False

    # Calculate date range
    end_date = datetime.now()
    start_date = end_date - timedelta(days=args.days)

    print(f"\nFetching activities from {start_date.date()} to {end_date.date()}")

    # Get activities
    activities = client.get_activities(start_date, end_date, activity_type="running")

    if not activities:
        print("No running activities found")
        return False

    print(f"\nFound {len(activities)} running activities")

    # Initialize data store
    store = ActivityStore(args.db_path)

    # Fetch detailed data for each activity
    data_dir = Path("data/activities")
    print("\nDownloading detailed activity data...")

    for i, activity in enumerate(activities, 1):
        activity_id = activity.get('activityId')
        print(f"  [{i}/{len(activities)}] Activity {activity_id}...", end="")

        # Download complete activity data
        activity_data = client.download_activity_data(activity_id, data_dir)

        # Save to database
        if store.save_activity(activity_data):
            print(" ✓")
        else:
            print(" ✗")

    print(f"\n✓ Successfully fetched and stored {len(activities)} activities")
    return True


def analyze_data(args):
    """Analyze running data and generate insights"""
    print("\n" + "="*60)
    print("ANALYZING RUNNING DATA")
    print("="*60)

    # Load data
    store = ActivityStore(args.db_path)
    activities_df = store.get_all_activities()

    if activities_df.empty:
        print("No activities found. Run 'fetch' command first.")
        return False

    print(f"\nLoaded {len(activities_df)} activities")

    # Get summary statistics
    summary = store.get_activities_summary()
    print("\nOverall Statistics:")
    print(f"  Total Distance: {summary['total_distance']:.2f} km")
    print(f"  Total Duration: {summary['total_duration']:.2f} hours")
    print(f"  Average HR: {summary['avg_hr']:.1f} bpm")
    print(f"  Date Range: {summary['date_range']['first']} to {summary['date_range']['last']}")

    # Find similar runs
    print("\nFinding similar runs (routes)...")
    similarity_analyzer = RunSimilarityAnalyzer(activities_df)
    route_groups = similarity_analyzer.get_route_groups(min_group_size=args.min_activities)

    print(f"Found {len(route_groups)} routes with {args.min_activities}+ activities")

    if not route_groups:
        print("\nNot enough repeated routes found.")
        print(f"Try reducing --min-activities (current: {args.min_activities})")
        return False

    # Analyze each route
    print("\nAnalyzing fitness progress by route:")
    print("-" * 60)

    fitness_analyzer = FitnessAnalyzer(activities_df)

    for route_name, route_activities in route_groups.items():
        print(f"\n{route_name}:")
        print(f"  Activities: {len(route_activities)}")

        analysis = fitness_analyzer.analyze_route_progress(route_activities)

        if 'error' not in analysis:
            hr_eff = analysis['hr_efficiency']
            hr_trend = analysis['avg_hr_trend']

            print(f"  HR Efficiency Improvement: {hr_eff['improvement_pct']:.1f}%")
            print(f"  Average HR Change: {hr_trend['change']:.1f} bpm")
            print(f"  Trend: {'↓ Improving' if hr_eff['is_improving'] else '→ Stable'}")

            if hr_eff['statistical_significance']:
                print("  Statistical Significance: ✓ Yes")
            else:
                print("  Statistical Significance: ✗ Not yet")

    # Generate insights
    print("\n" + "="*60)
    print("KEY INSIGHTS")
    print("="*60)

    insights = fitness_analyzer.generate_insights(route_groups)

    if not insights:
        print("\nNo significant insights yet. Keep running consistently!")
    else:
        for i, insight in enumerate(insights, 1):
            print(f"\n{i}. {insight['message']}")

    # Create visualizations
    if not args.no_plots:
        print("\n" + "="*60)
        print("GENERATING VISUALIZATIONS")
        print("="*60)

        visualizer = RunningVisualizer(output_dir=args.output_dir)

        # Plot weekly volume
        print("\nCreating weekly volume chart...")
        visualizer.plot_weekly_volume(activities_df)

        # Plot route comparisons
        if len(route_groups) > 1:
            print("Creating route comparison chart...")
            visualizer.plot_route_comparison(route_groups)

        # Plot individual route trends
        for route_name, route_activities in route_groups.items():
            print(f"Creating trend chart for {route_name}...")
            visualizer.plot_hr_efficiency_trend(route_activities, route_name)

            # Plot improvements
            improvements = fitness_analyzer.find_improvements(route_activities)
            if improvements:
                visualizer.plot_improvement_timeline(improvements, route_name)

        # Create summary report
        print("\nGenerating summary report...")
        visualizer.create_summary_report(insights, summary)

        print(f"\n✓ All visualizations saved to {args.output_dir}/")

    return True


def show_routes(args):
    """Show all detected routes"""
    print("\n" + "="*60)
    print("DETECTED ROUTES")
    print("="*60)

    store = ActivityStore(args.db_path)
    activities_df = store.get_all_activities()

    if activities_df.empty:
        print("No activities found. Run 'fetch' command first.")
        return False

    similarity_analyzer = RunSimilarityAnalyzer(activities_df)
    route_groups = similarity_analyzer.get_route_groups(min_group_size=2)

    if not route_groups:
        print("\nNo repeated routes found.")
        return False

    for route_name, route_activities in route_groups.items():
        print(f"\n{route_name}")
        print(f"  Activities: {len(route_activities)}")
        print(f"  Distance: {route_activities['distance'].mean():.2f} km")
        print(f"  Elevation: {route_activities['elevation_gain'].mean():.0f} m")
        print(f"  First run: {route_activities['date'].min()}")
        print(f"  Last run: {route_activities['date'].max()}")

    return True


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description="Analyze running data from Garmin Connect",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Fetch last 90 days of data
  python main.py fetch --days 90

  # Analyze data and generate reports
  python main.py analyze

  # Show detected routes
  python main.py routes

  # Analyze with custom settings
  python main.py analyze --min-activities 5 --no-plots
        """
    )

    subparsers = parser.add_subparsers(dest='command', help='Command to execute')

    # Fetch command
    fetch_parser = subparsers.add_parser('fetch', help='Fetch data from Garmin Connect')
    fetch_parser.add_argument('--days', type=int, default=365,
                             help='Number of days to fetch (default: 365)')
    fetch_parser.add_argument('--db-path', default='data/activities.db',
                             help='Database path (default: data/activities.db)')

    # Analyze command
    analyze_parser = subparsers.add_parser('analyze', help='Analyze running data')
    analyze_parser.add_argument('--db-path', default='data/activities.db',
                               help='Database path (default: data/activities.db)')
    analyze_parser.add_argument('--min-activities', type=int, default=3,
                               help='Minimum activities per route (default: 3)')
    analyze_parser.add_argument('--output-dir', default='reports',
                               help='Output directory for reports (default: reports)')
    analyze_parser.add_argument('--no-plots', action='store_true',
                               help='Skip generating plots')

    # Routes command
    routes_parser = subparsers.add_parser('routes', help='Show detected routes')
    routes_parser.add_argument('--db-path', default='data/activities.db',
                              help='Database path (default: data/activities.db)')

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return

    # Execute command
    if args.command == 'fetch':
        success = fetch_data(args)
    elif args.command == 'analyze':
        success = analyze_data(args)
    elif args.command == 'routes':
        success = show_routes(args)
    else:
        parser.print_help()
        return

    if success:
        print("\n✓ Done!")
    else:
        print("\n✗ Command failed")


if __name__ == '__main__':
    main()
