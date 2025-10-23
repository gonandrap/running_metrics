"""
Data Store Module
Manages storage and retrieval of running activity data
"""
import json
import sqlite3
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Optional
import pandas as pd


class ActivityStore:
    """Manages storage and retrieval of running activities"""

    def __init__(self, db_path: str = "data/activities.db"):
        """
        Initialize the activity store

        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_database()

    def _init_database(self):
        """Initialize the database schema"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Create activities table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS activities (
                activity_id INTEGER PRIMARY KEY,
                date TEXT NOT NULL,
                distance REAL,
                duration INTEGER,
                avg_hr REAL,
                max_hr INTEGER,
                avg_pace REAL,
                elevation_gain REAL,
                elevation_loss REAL,
                calories INTEGER,
                avg_cadence REAL,
                start_lat REAL,
                start_lon REAL,
                activity_name TEXT,
                raw_data TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Create splits table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS splits (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                activity_id INTEGER,
                split_number INTEGER,
                distance REAL,
                duration INTEGER,
                avg_hr REAL,
                avg_pace REAL,
                elevation_gain REAL,
                FOREIGN KEY (activity_id) REFERENCES activities(activity_id)
            )
        """)

        conn.commit()
        conn.close()

    def save_activity(self, activity_data: Dict) -> bool:
        """
        Save an activity to the database

        Args:
            activity_data: Dictionary containing activity information

        Returns:
            bool: True if saved successfully
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            details = activity_data.get('details', {})
            summary = details.get('summaryDTO', {})
            activity_id = details.get('activityId') or activity_data.get('activity_id')

            # Extract key metrics from summaryDTO
            cursor.execute("""
                INSERT OR REPLACE INTO activities (
                    activity_id, date, distance, duration, avg_hr, max_hr,
                    avg_pace, elevation_gain, elevation_loss, calories,
                    avg_cadence, start_lat, start_lon, activity_name, raw_data
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                activity_id,
                summary.get('startTimeLocal', summary.get('startTimeGMT')),
                summary.get('distance', 0) / 1000,  # Convert to km
                summary.get('duration', summary.get('movingDuration', 0)),
                summary.get('averageHR'),
                summary.get('maxHR'),
                summary.get('averageSpeed'),  # m/s
                summary.get('elevationGain'),
                summary.get('elevationLoss'),
                summary.get('calories'),
                summary.get('averageRunningCadenceInStepsPerMinute'),
                summary.get('startLatitude'),
                summary.get('startLongitude'),
                details.get('activityName'),
                json.dumps(activity_data)
            ))

            # Save splits if available (laps from Garmin API)
            splits_data = activity_data.get('splits', {})
            if isinstance(splits_data, dict):
                laps = splits_data.get('lapDTOs', [])
            else:
                laps = []

            if laps:
                for i, lap in enumerate(laps):
                    cursor.execute("""
                        INSERT OR REPLACE INTO splits (
                            activity_id, split_number, distance, duration,
                            avg_hr, avg_pace, elevation_gain
                        ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    """, (
                        activity_id,
                        i + 1,
                        lap.get('distance', 0) / 1000,
                        lap.get('duration', 0),
                        lap.get('averageHR'),
                        lap.get('averageSpeed'),
                        lap.get('elevationGain')
                    ))

            conn.commit()
            conn.close()
            return True

        except Exception as e:
            print(f"Error saving activity: {e}")
            return False

    def get_all_activities(self) -> pd.DataFrame:
        """
        Retrieve all activities as a DataFrame

        Returns:
            pandas DataFrame with all activities
        """
        conn = sqlite3.connect(self.db_path)
        df = pd.read_sql_query("SELECT * FROM activities ORDER BY date DESC", conn)
        conn.close()

        # Convert date strings to datetime objects
        if not df.empty and 'date' in df.columns:
            df['date'] = pd.to_datetime(df['date'])

        return df

    def get_activity(self, activity_id: int) -> Optional[Dict]:
        """
        Get a specific activity by ID

        Args:
            activity_id: Activity ID

        Returns:
            Activity dictionary or None
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT raw_data FROM activities WHERE activity_id = ?", (activity_id,))
        result = cursor.fetchone()
        conn.close()

        if result:
            return json.loads(result[0])
        return None

    def get_activities_by_date_range(self, start_date: str, end_date: str) -> pd.DataFrame:
        """
        Get activities within a date range

        Args:
            start_date: Start date (YYYY-MM-DD)
            end_date: End date (YYYY-MM-DD)

        Returns:
            pandas DataFrame with activities in range
        """
        conn = sqlite3.connect(self.db_path)
        query = """
            SELECT * FROM activities
            WHERE date BETWEEN ? AND ?
            ORDER BY date DESC
        """
        df = pd.read_sql_query(query, conn, params=(start_date, end_date))
        conn.close()

        # Convert date strings to datetime objects
        if not df.empty and 'date' in df.columns:
            df['date'] = pd.to_datetime(df['date'])

        return df

    def get_activities_summary(self) -> Dict:
        """
        Get summary statistics of all activities

        Returns:
            Dictionary with summary stats
        """
        df = self.get_all_activities()

        if df.empty:
            return {
                'total_activities': 0,
                'total_distance': 0,
                'total_duration': 0,
                'avg_distance': 0,
                'avg_duration': 0
            }

        return {
            'total_activities': len(df),
            'total_distance': df['distance'].sum(),
            'total_duration': df['duration'].sum() / 3600,  # Convert to hours
            'avg_distance': df['distance'].mean(),
            'avg_duration': df['duration'].mean() / 60,  # Convert to minutes
            'avg_hr': df['avg_hr'].mean(),
            'date_range': {
                'first': df['date'].min(),
                'last': df['date'].max()
            }
        }
