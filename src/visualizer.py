"""
Visualization Module
Creates charts and reports for running data analysis
"""
import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict, List, Optional
from datetime import datetime


class RunningVisualizer:
    """Creates visualizations for running data analysis"""

    def __init__(self, output_dir: str = "reports"):
        """
        Initialize the visualizer

        Args:
            output_dir: Directory to save visualization outputs
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        # Set style
        sns.set_style("whitegrid")
        plt.rcParams['figure.figsize'] = (12, 6)

    def plot_hr_efficiency_trend(self, route_activities: pd.DataFrame,
                                 route_name: str,
                                 save: bool = True) -> Optional[str]:
        """
        Plot heart rate efficiency trend over time

        Args:
            route_activities: DataFrame of activities on the same route
            route_name: Name of the route
            save: Whether to save the plot

        Returns:
            Path to saved plot or None
        """
        if len(route_activities) < 2:
            print("Need at least 2 activities to plot trend")
            return None

        # Ensure datetime
        route_activities = route_activities.copy()
        route_activities['date'] = pd.to_datetime(route_activities['date'])

        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 10))

        # Plot 1: Average Heart Rate over time
        ax1.plot(route_activities['date'], route_activities['avg_hr'],
                marker='o', linewidth=2, markersize=8, color='#e74c3c')

        # Add trend line
        x_numeric = np.arange(len(route_activities))
        z = np.polyfit(x_numeric, route_activities['avg_hr'].values, 1)
        p = np.poly1d(z)
        ax1.plot(route_activities['date'], p(x_numeric),
                linestyle='--', color='#c0392b', alpha=0.7,
                label=f'Trend ({"↓ Improving" if z[0] < 0 else "→ Stable"})')

        ax1.set_xlabel('Date', fontsize=12)
        ax1.set_ylabel('Average Heart Rate (bpm)', fontsize=12)
        ax1.set_title(f'Heart Rate Trend - {route_name}', fontsize=14, fontweight='bold')
        ax1.legend()
        ax1.grid(True, alpha=0.3)

        # Plot 2: HR Efficiency over time
        if 'hr_efficiency' in route_activities.columns:
            valid_efficiency = route_activities.dropna(subset=['hr_efficiency'])

            if len(valid_efficiency) >= 2:
                ax2.plot(valid_efficiency['date'], valid_efficiency['hr_efficiency'],
                        marker='o', linewidth=2, markersize=8, color='#3498db')

                # Add trend line
                x_eff = np.arange(len(valid_efficiency))
                z_eff = np.polyfit(x_eff, valid_efficiency['hr_efficiency'].values, 1)
                p_eff = np.poly1d(z_eff)
                improvement = "✓ Improving" if z_eff[0] < 0 else "→ No change"
                ax2.plot(valid_efficiency['date'], p_eff(x_eff),
                        linestyle='--', color='#2980b9', alpha=0.7,
                        label=f'Trend ({improvement})')

                ax2.set_xlabel('Date', fontsize=12)
                ax2.set_ylabel('HR Efficiency (lower is better)', fontsize=12)
                ax2.set_title('Heart Rate Efficiency Trend', fontsize=14, fontweight='bold')
                ax2.legend()
                ax2.grid(True, alpha=0.3)

                # Invert y-axis since lower is better
                ax2.invert_yaxis()

        plt.tight_layout()

        if save:
            filename = f"hr_trend_{route_name.replace(' ', '_')}.png"
            filepath = self.output_dir / filename
            plt.savefig(filepath, dpi=300, bbox_inches='tight')
            print(f"Plot saved: {filepath}")
            plt.close()
            return str(filepath)

        plt.show()
        return None

    def plot_route_comparison(self, route_groups: Dict[str, pd.DataFrame],
                             save: bool = True) -> Optional[str]:
        """
        Compare heart rate efficiency across different routes

        Args:
            route_groups: Dictionary of route names to activity DataFrames
            save: Whether to save the plot

        Returns:
            Path to saved plot or None
        """
        if not route_groups:
            print("No route groups to compare")
            return None

        fig, ax = plt.subplots(figsize=(14, 8))

        route_data = []
        for route_name, activities in route_groups.items():
            if 'hr_efficiency' not in activities.columns:
                continue

            valid = activities.dropna(subset=['hr_efficiency'])
            if len(valid) > 0:
                for _, activity in valid.iterrows():
                    route_data.append({
                        'route': route_name,
                        'hr_efficiency': activity['hr_efficiency'],
                        'date': activity['date']
                    })

        if not route_data:
            print("No data with HR efficiency to plot")
            return None

        df = pd.DataFrame(route_data)

        # Create box plot
        sns.boxplot(data=df, x='route', y='hr_efficiency', ax=ax, palette='Set2')

        ax.set_xlabel('Route', fontsize=12)
        ax.set_ylabel('HR Efficiency (lower is better)', fontsize=12)
        ax.set_title('Heart Rate Efficiency Comparison Across Routes',
                    fontsize=14, fontweight='bold')
        ax.tick_params(axis='x', rotation=45)
        ax.grid(True, alpha=0.3, axis='y')

        # Invert y-axis
        ax.invert_yaxis()

        plt.tight_layout()

        if save:
            filepath = self.output_dir / "route_comparison.png"
            plt.savefig(filepath, dpi=300, bbox_inches='tight')
            print(f"Plot saved: {filepath}")
            plt.close()
            return str(filepath)

        plt.show()
        return None

    def plot_improvement_timeline(self, improvements: List[Dict],
                                  route_name: str,
                                  save: bool = True) -> Optional[str]:
        """
        Plot improvement milestones over time

        Args:
            improvements: List of improvement dictionaries
            route_name: Name of the route
            save: Whether to save the plot

        Returns:
            Path to saved plot or None
        """
        if not improvements:
            print("No improvements to plot")
            return None

        df = pd.DataFrame(improvements)
        df['date'] = pd.to_datetime(df['date'])
        df = df.sort_values('date')

        fig, ax = plt.subplots(figsize=(12, 6))

        # Plot improvement percentages
        ax.bar(df['date'], df['improvement_pct'], color='#27ae60', alpha=0.7)

        ax.set_xlabel('Date', fontsize=12)
        ax.set_ylabel('Improvement (%)', fontsize=12)
        ax.set_title(f'Fitness Improvement Milestones - {route_name}',
                    fontsize=14, fontweight='bold')
        ax.grid(True, alpha=0.3, axis='y')

        # Add cumulative improvement line
        df['cumulative'] = df['improvement_pct'].cumsum()
        ax2 = ax.twinx()
        ax2.plot(df['date'], df['cumulative'], color='#2980b9',
                linewidth=2, marker='o', label='Cumulative Improvement')
        ax2.set_ylabel('Cumulative Improvement (%)', fontsize=12, color='#2980b9')
        ax2.tick_params(axis='y', labelcolor='#2980b9')

        plt.tight_layout()

        if save:
            filename = f"improvements_{route_name.replace(' ', '_')}.png"
            filepath = self.output_dir / filename
            plt.savefig(filepath, dpi=300, bbox_inches='tight')
            print(f"Plot saved: {filepath}")
            plt.close()
            return str(filepath)

        plt.show()
        return None

    def create_summary_report(self, insights: List[Dict],
                             summary_stats: Dict,
                             save: bool = True) -> Optional[str]:
        """
        Create a text summary report

        Args:
            insights: List of insight dictionaries
            summary_stats: Summary statistics dictionary
            save: Whether to save the report

        Returns:
            Path to saved report or None
        """
        report_lines = [
            "=" * 60,
            "RUNNING METRICS - FITNESS PROGRESS REPORT",
            "=" * 60,
            f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            "",
            "OVERALL STATISTICS",
            "-" * 60,
            f"Total Activities: {summary_stats.get('total_activities', 0)}",
            f"Total Distance: {summary_stats.get('total_distance', 0):.2f} km",
            f"Total Time: {summary_stats.get('total_duration', 0):.2f} hours",
            f"Average Distance: {summary_stats.get('avg_distance', 0):.2f} km",
            f"Average Heart Rate: {summary_stats.get('avg_hr', 0):.1f} bpm",
            "",
            "FITNESS INSIGHTS",
            "-" * 60,
        ]

        if not insights:
            report_lines.append("No insights available yet. Keep logging your runs!")
        else:
            for i, insight in enumerate(insights, 1):
                report_lines.append(f"\n{i}. {insight['message']}")
                report_lines.append(f"   Route: {insight['route']}")
                report_lines.append(f"   Activities: {insight['activities_count']}")
                report_lines.append(f"   Date Range: {insight['date_range']['first']} to {insight['date_range']['last']}")
                report_lines.append(f"   Improvement: {abs(insight['improvement_pct']):.1f}%")

        report_lines.extend([
            "",
            "=" * 60,
            "Keep up the great work!",
            "=" * 60
        ])

        report_text = "\n".join(report_lines)

        if save:
            filepath = self.output_dir / "fitness_report.txt"
            with open(filepath, 'w') as f:
                f.write(report_text)
            print(f"Report saved: {filepath}")
            return str(filepath)

        print(report_text)
        return None

    def plot_weekly_volume(self, activities_df: pd.DataFrame,
                          save: bool = True) -> Optional[str]:
        """
        Plot weekly running volume over time

        Args:
            activities_df: DataFrame of all activities
            save: Whether to save the plot

        Returns:
            Path to saved plot or None
        """
        if activities_df.empty:
            print("No activities to plot")
            return None

        activities_df = activities_df.copy()
        activities_df['date'] = pd.to_datetime(activities_df['date'])
        activities_df['week'] = activities_df['date'].dt.to_period('W').dt.to_timestamp()

        # Aggregate by week
        weekly = activities_df.groupby('week').agg({
            'distance': 'sum',
            'duration': 'sum',
            'avg_hr': 'mean'
        }).reset_index()

        weekly['duration_hours'] = weekly['duration'] / 3600

        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 10))

        # Plot distance
        ax1.bar(weekly['week'], weekly['distance'], color='#3498db', alpha=0.7)
        ax1.set_xlabel('Week', fontsize=12)
        ax1.set_ylabel('Distance (km)', fontsize=12)
        ax1.set_title('Weekly Running Distance', fontsize=14, fontweight='bold')
        ax1.grid(True, alpha=0.3, axis='y')

        # Plot average HR
        ax2.plot(weekly['week'], weekly['avg_hr'], marker='o',
                linewidth=2, color='#e74c3c')
        ax2.set_xlabel('Week', fontsize=12)
        ax2.set_ylabel('Average Heart Rate (bpm)', fontsize=12)
        ax2.set_title('Weekly Average Heart Rate', fontsize=14, fontweight='bold')
        ax2.grid(True, alpha=0.3)

        plt.tight_layout()

        if save:
            filepath = self.output_dir / "weekly_volume.png"
            plt.savefig(filepath, dpi=300, bbox_inches='tight')
            print(f"Plot saved: {filepath}")
            plt.close()
            return str(filepath)

        plt.show()
        return None
