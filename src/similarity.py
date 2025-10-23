"""
Run Similarity Module
Identifies similar runs based on distance, elevation, and route characteristics
"""
import numpy as np
import pandas as pd
from typing import List, Dict, Tuple
from sklearn.preprocessing import StandardScaler
from sklearn.metrics.pairwise import cosine_similarity
from math import radians, cos, sin, asin, sqrt


def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Calculate the great circle distance between two points on Earth

    Args:
        lat1, lon1: Coordinates of first point
        lat2, lon2: Coordinates of second point

    Returns:
        Distance in kilometers
    """
    # Convert to radians
    lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])

    # Haversine formula
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
    c = 2 * asin(sqrt(a))
    r = 6371  # Radius of Earth in kilometers
    return c * r


class RunSimilarityAnalyzer:
    """Analyzes and groups similar running activities"""

    def __init__(self, activities_df: pd.DataFrame):
        """
        Initialize the similarity analyzer

        Args:
            activities_df: DataFrame containing activity data
        """
        self.activities_df = activities_df.copy()
        self._preprocess_data()

    def _preprocess_data(self):
        """Preprocess activity data for similarity analysis"""
        # Remove activities with missing critical data
        required_cols = ['distance', 'elevation_gain', 'start_lat', 'start_lon']
        self.activities_df = self.activities_df.dropna(subset=required_cols)

        # Create feature columns
        if not self.activities_df.empty:
            # Normalize elevation per km
            self.activities_df['elevation_per_km'] = (
                self.activities_df['elevation_gain'] / self.activities_df['distance']
            )

            # Calculate pace (min/km)
            self.activities_df['pace'] = (
                self.activities_df['duration'] / 60 / self.activities_df['distance']
            )

    def find_similar_runs(self, activity_id: int, n_similar: int = 10,
                         distance_tolerance: float = 0.5,
                         elevation_tolerance: float = 50) -> pd.DataFrame:
        """
        Find runs similar to a given activity

        Args:
            activity_id: ID of the reference activity
            n_similar: Number of similar runs to return
            distance_tolerance: Distance tolerance in km (default 0.5km)
            elevation_tolerance: Elevation gain tolerance in meters (default 50m)

        Returns:
            DataFrame of similar activities sorted by similarity
        """
        # Get reference activity
        ref_activity = self.activities_df[
            self.activities_df['activity_id'] == activity_id
        ]

        if ref_activity.empty:
            print(f"Activity {activity_id} not found")
            return pd.DataFrame()

        ref = ref_activity.iloc[0]

        # Filter by distance and elevation
        candidates = self.activities_df[
            (abs(self.activities_df['distance'] - ref['distance']) <= distance_tolerance) &
            (abs(self.activities_df['elevation_gain'] - ref['elevation_gain']) <= elevation_tolerance) &
            (self.activities_df['activity_id'] != activity_id)
        ].copy()

        if candidates.empty:
            print("No similar runs found with current tolerance")
            return pd.DataFrame()

        # Calculate route similarity based on start location
        candidates['route_distance'] = candidates.apply(
            lambda row: haversine_distance(
                ref['start_lat'], ref['start_lon'],
                row['start_lat'], row['start_lon']
            ),
            axis=1
        )

        # Calculate overall similarity score
        # Lower score = more similar
        candidates['distance_diff'] = abs(candidates['distance'] - ref['distance'])
        candidates['elevation_diff'] = abs(candidates['elevation_gain'] - ref['elevation_gain'])

        # Normalize and combine scores (weighted)
        max_route_dist = candidates['route_distance'].max() if candidates['route_distance'].max() > 0 else 1
        max_dist_diff = candidates['distance_diff'].max() if candidates['distance_diff'].max() > 0 else 1
        max_elev_diff = candidates['elevation_diff'].max() if candidates['elevation_diff'].max() > 0 else 1

        candidates['similarity_score'] = (
            0.4 * (candidates['route_distance'] / max_route_dist) +
            0.3 * (candidates['distance_diff'] / max_dist_diff) +
            0.3 * (candidates['elevation_diff'] / max_elev_diff)
        )

        # Sort by similarity (lower is better)
        similar_runs = candidates.nsmallest(n_similar, 'similarity_score')

        return similar_runs

    def group_similar_runs(self, distance_tolerance: float = 0.5,
                          elevation_tolerance: float = 50,
                          route_radius: float = 1.0) -> Dict[str, List[int]]:
        """
        Group all runs into clusters of similar activities

        Args:
            distance_tolerance: Distance tolerance in km
            elevation_tolerance: Elevation gain tolerance in meters
            route_radius: Maximum route distance in km for grouping

        Returns:
            Dictionary mapping group IDs to lists of activity IDs
        """
        groups = {}
        processed = set()
        group_id = 0

        for idx, activity in self.activities_df.iterrows():
            activity_id = activity['activity_id']

            if activity_id in processed:
                continue

            # Find all similar runs to this activity
            similar = self.find_similar_runs(
                activity_id,
                n_similar=100,  # Get all potential matches
                distance_tolerance=distance_tolerance,
                elevation_tolerance=elevation_tolerance
            )

            # Filter by route radius (only if we have similar runs)
            if not similar.empty and 'route_distance' in similar.columns:
                similar = similar[similar['route_distance'] <= route_radius]

            if len(similar) > 0:
                group_name = f"group_{group_id}"
                group_activities = [activity_id] + similar['activity_id'].tolist()
                groups[group_name] = group_activities

                # Mark all activities in this group as processed
                processed.update(group_activities)
                group_id += 1
            else:
                # Single activity in its own group
                groups[f"group_{group_id}"] = [activity_id]
                processed.add(activity_id)
                group_id += 1

        return groups

    def get_route_groups(self, min_group_size: int = 3) -> Dict[str, pd.DataFrame]:
        """
        Get groups of runs on the same route (for trend analysis)

        Args:
            min_group_size: Minimum number of activities to form a group

        Returns:
            Dictionary mapping route names to DataFrames of activities
        """
        groups = self.group_similar_runs()
        route_groups = {}

        for group_name, activity_ids in groups.items():
            if len(activity_ids) >= min_group_size:
                group_df = self.activities_df[
                    self.activities_df['activity_id'].isin(activity_ids)
                ].sort_values('date')

                # Create a descriptive route name
                first_activity = group_df.iloc[0]
                route_name = f"{first_activity['distance']:.1f}km_" \
                           f"{first_activity['elevation_gain']:.0f}m_" \
                           f"route_{len(route_groups) + 1}"

                route_groups[route_name] = group_df

        return route_groups
