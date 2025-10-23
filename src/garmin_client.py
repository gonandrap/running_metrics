"""
Garmin Connect API Client
Handles authentication and data retrieval from Garmin Connect
"""
import os
import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Optional
from garminconnect import Garmin


class GarminClient:
    """Client for interacting with Garmin Connect API"""

    def __init__(self, email: str, password: str):
        """
        Initialize Garmin client with credentials

        Args:
            email: Garmin Connect email
            password: Garmin Connect password
        """
        self.email = email
        self.password = password
        self.client = None

    def login(self) -> bool:
        """
        Authenticate with Garmin Connect

        Returns:
            bool: True if login successful, False otherwise
        """
        try:
            self.client = Garmin(self.email, self.password)
            self.client.login()
            print("Successfully logged in to Garmin Connect")
            return True
        except Exception as e:
            print(f"Login failed: {e}")
            return False

    def get_activities(self, start_date: datetime, end_date: datetime,
                      activity_type: str = "running") -> List[Dict]:
        """
        Fetch activities within a date range

        Args:
            start_date: Start date for activity search
            end_date: End date for activity search
            activity_type: Type of activity (default: "running")

        Returns:
            List of activity dictionaries
        """
        if not self.client:
            raise RuntimeError("Client not logged in. Call login() first.")

        try:
            activities = []
            current_date = start_date

            # Garmin API returns activities in batches, so we iterate by date
            while current_date <= end_date:
                # Get activities for this date range
                day_activities = self.client.get_activities_by_date(
                    current_date.strftime("%Y-%m-%d"),
                    (current_date + timedelta(days=30)).strftime("%Y-%m-%d")
                )

                # Filter for running activities
                for activity in day_activities:
                    if activity.get('activityType', {}).get('typeKey', '').lower() == activity_type:
                        activities.append(activity)

                current_date += timedelta(days=31)

            print(f"Found {len(activities)} {activity_type} activities")
            return activities

        except Exception as e:
            print(f"Error fetching activities: {e}")
            return []

    def get_activity_details(self, activity_id: int) -> Optional[Dict]:
        """
        Get detailed information for a specific activity

        Args:
            activity_id: Garmin activity ID

        Returns:
            Activity details dictionary or None if error
        """
        if not self.client:
            raise RuntimeError("Client not logged in. Call login() first.")

        try:
            details = self.client.get_activity(activity_id)
            return details
        except Exception as e:
            print(f"Error fetching activity {activity_id}: {e}")
            return None

    def get_activity_hr_data(self, activity_id: int) -> Optional[Dict]:
        """
        Get heart rate data for a specific activity

        Args:
            activity_id: Garmin activity ID

        Returns:
            Heart rate data dictionary or None if error
        """
        if not self.client:
            raise RuntimeError("Client not logged in. Call login() first.")

        try:
            # Get detailed heart rate zones and stats
            hr_data = self.client.get_activity_hr_in_timezones(activity_id)
            return hr_data
        except Exception as e:
            print(f"Error fetching HR data for activity {activity_id}: {e}")
            return None

    def get_activity_splits(self, activity_id: int) -> Optional[List[Dict]]:
        """
        Get lap/split data for a specific activity

        Args:
            activity_id: Garmin activity ID

        Returns:
            List of split dictionaries or None if error
        """
        if not self.client:
            raise RuntimeError("Client not logged in. Call login() first.")

        try:
            splits = self.client.get_activity_splits(activity_id)
            return splits
        except Exception as e:
            print(f"Error fetching splits for activity {activity_id}: {e}")
            return None

    def download_activity_data(self, activity_id: int, output_dir: Path) -> Dict:
        """
        Download comprehensive data for an activity

        Args:
            activity_id: Garmin activity ID
            output_dir: Directory to save activity data

        Returns:
            Dictionary with all activity data
        """
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        activity_data = {
            'activity_id': activity_id,
            'details': self.get_activity_details(activity_id),
            'hr_data': self.get_activity_hr_data(activity_id),
            'splits': self.get_activity_splits(activity_id),
            'downloaded_at': datetime.now().isoformat()
        }

        # Save to JSON file
        output_file = output_dir / f"activity_{activity_id}.json"
        with open(output_file, 'w') as f:
            json.dump(activity_data, f, indent=2)

        print(f"Activity {activity_id} data saved to {output_file}")
        return activity_data
