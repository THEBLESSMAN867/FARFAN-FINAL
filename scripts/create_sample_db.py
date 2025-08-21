#!/usr/bin/env python3
"""
Script to create sample database for development and testing.
"""

import sqlite3
import os
from pathlib import Path

def create_sample_database():
    """Create sample SQLite database with test data."""
    
    # Ensure data directory exists
    data_dir = Path("data")
    data_dir.mkdir(exist_ok=True)
    
    db_path = data_dir / "dashboard.db"
    
    # Create connection
    conn = sqlite3.connect(db_path)
    
    try:
        # Read SQL script
        sql_file = Path("data") / "sample_data.sql"
        with open(sql_file, 'r') as f:
            sql_script = f.read()
        
        # Execute script
        conn.executescript(sql_script)
        conn.commit()
        
        print(f"Sample database created successfully at {db_path}")
        
        # Verify data
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM plans_metadata")
        plans_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM multi_criteria_scores")
        scores_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM evidence")
        evidence_count = cursor.fetchone()[0]
        
        print(f"Created with {plans_count} plans, {scores_count} scores, {evidence_count} evidence items")
        
    except Exception as e:
        print(f"Error creating database: {e}")
        
    finally:
        conn.close()

if __name__ == "__main__":
    create_sample_database()