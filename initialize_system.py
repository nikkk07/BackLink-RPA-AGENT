import sqlite3
import os
import pandas as pd

DB_NAME = "backlink_automation.db"

def setup_database():
    """Creates the tracking database and schema if they don't exist."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    # Create table to monitor execution lifecycle for each target
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS automation_tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            serial_number TEXT,
            target_platform TEXT,
            target_url TEXT,
            keywords TEXT,
            content TEXT,
            backlink_destination TEXT,
            username TEXT,
            password TEXT,
            status TEXT DEFAULT 'Pending',
            verification_link TEXT,
            last_updated DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    conn.commit()
    conn.close()
    print(f"[✓] Database '{DB_NAME}' initialized successfully.")

if __name__ == "__main__":
    setup_database()