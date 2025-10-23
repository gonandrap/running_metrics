"""
Fitness Progress Analyzer
Analyzes heart rate efficiency trends to measure fitness improvements
"""
import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional
from datetime import datetime
from scipy import stats


class FitnessAnalyzer:
    """Analyzes fitness progress through heart rate efficiency"""

    def __init__(self, activities_df: pd.DataFrame):
        """
        Initialize the fitness analyzer

        Args:
            activities_df: DataFrame containing activity data
        """
        self.activities_df = activities_df.copy()
        self._ensure_datetime()

    def _ensure_datetime(self):
        """Ensure date column is datetime type"""
        if not self.activities_df.empty:
            self.activities_df['date'] = pd.to_datetime(self.activities_df['date'])

    def calculate_hr_efficiency(self, activity: pd.Series) -> float:
        """
        Calculate heart rate efficiency metric

        Lower HR for the same effort = better efficiency

        Args:
            activity: Activity row from DataFrame

        Returns:
            HR efficiency score (lower is better)
        """
        if pd.isna(activity['avg_hr']) or activity['distance'] == 0:
            return None

        # HR efficiency = avg HR per km per meter of elevation
        # Normalized to account for both flat and hilly runs
        elevation_factor = 1 + (activity['elevation_gain'] / (activity['distance'] * 1000))
        hr_per_km = activity['avg_hr'] / activity['distance']

        return hr_per_km / elevation_factor

    def analyze_route_progress(self, route_activities: pd.DataFrame) -> Dict:
        """
        Analyze fitness progress for a specific route

        Args:
            route_activities: DataFrame of activities on the same route

        Returns:
            Dictionary with progress analysis
        """
        if len(route_activities) < 2:
            return {
                'error': 'Need at least 2 activities for trend analysis',
                'activities_count': len(route_activities)
            }

        # Sort by date
        route_activities = route_activities.sort_values('date')

        # Calculate efficiency for each run
        route_activities['hr_efficiency'] = route_activities.apply(
            self.calculate_hr_efficiency, axis=1
        )

        # Remove runs without HR data
        valid_activities = route_activities.dropna(subset=['hr_efficiency'])

        if len(valid_activities) < 2:
            return {
                'error': 'Need at least 2 activities with HR data',
                'activities_count': len(valid_activities)
            }

        # Calculate trend using linear regression
        # Lower HR efficiency over time = improvement
        x = np.arange(len(valid_activities))
        y = valid_activities['hr_efficiency'].values

        slope, intercept, r_value, p_value, std_err = stats.linregress(x, y)

        # Calculate percentage improvement
        first_efficiency = y[0]
        last_efficiency = y[-1]
        improvement_pct = ((first_efficiency - last_efficiency) / first_efficiency) * 100

        # Calculate average HR trend
        hr_slope, hr_intercept, hr_r, hr_p, hr_err = stats.linregress(
            x, valid_activities['avg_hr'].values
        )

        # Calculate pace trend (if available)
        pace_trend = None
        if 'pace' in valid_activities.columns:
            valid_pace = valid_activities.dropna(subset=['pace'])
            if len(valid_pace) >= 2:
                pace_x = np.arange(len(valid_pace))
                pace_slope, _, pace_r, _, _ = stats.linregress(
                    pace_x, valid_pace['pace'].values
                )
                pace_trend = {
                    'slope': pace_slope,
                    'correlation': pace_r**2
                }

        return {
            'activities_count': len(valid_activities),
            'date_range': {
                'first': valid_activities['date'].min().strftime('%Y-%m-%d'),
                'last': valid_activities['date'].max().strftime('%Y-%m-%d')
            },
            'hr_efficiency': {
                'first': float(first_efficiency),
                'last': float(last_efficiency),
                'improvement_pct': float(improvement_pct),
                'trend_slope': float(slope),
                'trend_r_squared': float(r_value**2),
                'is_improving': slope < 0,  # Negative slope = improving
                'statistical_significance': p_value < 0.05
            },
            'avg_hr_trend': {
                'slope': float(hr_slope),
                'r_squared': float(hr_r**2),
                'first': float(valid_activities['avg_hr'].iloc[0]),
                'last': float(valid_activities['avg_hr'].iloc[-1]),
                'change': float(valid_activities['avg_hr'].iloc[-1] - valid_activities['avg_hr'].iloc[0])
            },
            'pace_trend': pace_trend,
            'activities': valid_activities[['activity_id', 'date', 'avg_hr', 'hr_efficiency']].to_dict('records')
        }

    def find_improvements(self, route_activities: pd.DataFrame) -> List[Dict]:
        """
        Identify specific improvements in the route

        Args:
            route_activities: DataFrame of activities on the same route

        Returns:
            List of improvement milestones
        """
        improvements = []

        if len(route_activities) < 2:
            return improvements

        route_activities = route_activities.sort_values('date')
        route_activities['hr_efficiency'] = route_activities.apply(
            self.calculate_hr_efficiency, axis=1
        )

        valid = route_activities.dropna(subset=['hr_efficiency'])

        if len(valid) < 2:
            return improvements

        # Find best efficiency so far
        valid['best_efficiency_so_far'] = valid['hr_efficiency'].cummin()

        # Identify new personal bests
        for i in range(1, len(valid)):
            current = valid.iloc[i]
            previous_best = valid.iloc[i-1]['best_efficiency_so_far']

            if current['hr_efficiency'] < previous_best:
                improvement_pct = ((previous_best - current['hr_efficiency']) / previous_best) * 100
                improvements.append({
                    'date': current['date'].strftime('%Y-%m-%d'),
                    'activity_id': current['activity_id'],
                    'hr_efficiency': float(current['hr_efficiency']),
                    'improvement_pct': float(improvement_pct),
                    'avg_hr': float(current['avg_hr']),
                    'description': f"New PR: {improvement_pct:.1f}% more efficient"
                })

        return improvements

    def compare_time_periods(self, route_activities: pd.DataFrame,
                           period_days: int = 90) -> Dict:
        """
        Compare fitness between time periods

        Args:
            route_activities: DataFrame of activities on the same route
            period_days: Days in each comparison period

        Returns:
            Dictionary with period comparison
        """
        if len(route_activities) < 4:
            return {'error': 'Need at least 4 activities for period comparison'}

        route_activities = route_activities.sort_values('date')
        route_activities['hr_efficiency'] = route_activities.apply(
            self.calculate_hr_efficiency, axis=1
        )

        valid = route_activities.dropna(subset=['hr_efficiency'])

        if len(valid) < 4:
            return {'error': 'Need at least 4 activities with HR data'}

        # Split into early and recent periods
        mid_point = len(valid) // 2
        early_period = valid.iloc[:mid_point]
        recent_period = valid.iloc[mid_point:]

        early_avg_hr = early_period['avg_hr'].mean()
        recent_avg_hr = recent_period['avg_hr'].mean()

        early_efficiency = early_period['hr_efficiency'].mean()
        recent_efficiency = recent_period['hr_efficiency'].mean()

        improvement_pct = ((early_efficiency - recent_efficiency) / early_efficiency) * 100
        hr_reduction = early_avg_hr - recent_avg_hr

        return {
            'early_period': {
                'dates': f"{early_period['date'].min().strftime('%Y-%m-%d')} to {early_period['date'].max().strftime('%Y-%m-%d')}",
                'activities': len(early_period),
                'avg_hr': float(early_avg_hr),
                'avg_efficiency': float(early_efficiency)
            },
            'recent_period': {
                'dates': f"{recent_period['date'].min().strftime('%Y-%m-%d')} to {recent_period['date'].max().strftime('%Y-%m-%d')}",
                'activities': len(recent_period),
                'avg_hr': float(recent_avg_hr),
                'avg_efficiency': float(recent_efficiency)
            },
            'comparison': {
                'efficiency_improvement_pct': float(improvement_pct),
                'hr_reduction': float(hr_reduction),
                'is_improving': improvement_pct > 0
            }
        }

    def generate_insights(self, route_groups: Dict[str, pd.DataFrame]) -> List[Dict]:
        """
        Generate insights across all route groups

        Args:
            route_groups: Dictionary of route names to activity DataFrames

        Returns:
            List of insight dictionaries
        """
        insights = []

        for route_name, activities in route_groups.items():
            if len(activities) < 3:
                continue

            analysis = self.analyze_route_progress(activities)

            if 'error' not in analysis:
                hr_eff = analysis['hr_efficiency']

                insight = {
                    'route': route_name,
                    'type': 'fitness_progress',
                    'activities_count': analysis['activities_count'],
                    'date_range': analysis['date_range'],
                    'is_improving': hr_eff['is_improving'],
                    'improvement_pct': hr_eff['improvement_pct'],
                    'statistical_significance': hr_eff['statistical_significance']
                }

                # Generate insight message
                if hr_eff['is_improving'] and hr_eff['statistical_significance']:
                    insight['message'] = (
                        f"Strong improvement on {route_name}: "
                        f"{abs(hr_eff['improvement_pct']):.1f}% more efficient "
                        f"over {analysis['activities_count']} runs"
                    )
                    insight['priority'] = 'high'
                elif hr_eff['is_improving']:
                    insight['message'] = (
                        f"Improving on {route_name}: "
                        f"{abs(hr_eff['improvement_pct']):.1f}% more efficient"
                    )
                    insight['priority'] = 'medium'
                else:
                    insight['message'] = (
                        f"No clear improvement on {route_name} yet. "
                        f"Keep training consistently!"
                    )
                    insight['priority'] = 'low'

                insights.append(insight)

        # Sort by priority and improvement
        priority_order = {'high': 0, 'medium': 1, 'low': 2}
        insights.sort(key=lambda x: (priority_order.get(x['priority'], 3),
                                     -abs(x['improvement_pct'])))

        return insights
