import sqlite3
import pandas as pd

DB_NAME = "backlink_automation.db"

def import_from_csv(csv_filepath):
    """Reads input sheet and safely inserts new tasks into the SQLite tracking engine."""
    # 1. Load the data sheet
    try:
        df = pd.read_csv(csv_filepath)
    except FileNotFoundError:
        print(f"[X] Error: The file at {csv_filepath} was not found.")
        return

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    new_records = 0
    
    # 2. Loop through the rows matching your explicit schema
    for _, row in df.iterrows():
        serial = str(row.get('Serial Number', ''))
        website = str(row.get('Website', ''))
        url_for_backlinks = str(row.get('Website URL (for BackLinks)', ''))
        keywords = str(row.get('Targeted Keywords ( Topic )', ''))
        content = str(row.get('Content ( or Description )', ''))
        our_url = str(row.get('Our Website URL', ''))
        username = str(row.get('Username', ''))
        password = str(row.get('Password', ''))
        
        # Check if this exact target URL and username combination already exists
        cursor.execute(
            "SELECT id FROM automation_tasks WHERE target_url = ? AND username = ?", 
            (url_for_backlinks, username)
        )
        exists = cursor.fetchone()
        
        if not exists:
            cursor.execute('''
                INSERT INTO automation_tasks 
                (serial_number, target_platform, target_url, keywords, content, backlink_destination, username, password)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (serial, website, url_for_backlinks, keywords, content, our_url, username, password))
            new_records += 1
            
    conn.commit()
    conn.close()
    print(f"[✓] Data sync complete. Added {new_records} new tasks to the queue.")

# To test this out, create a sample template.csv file with your columns matching exactly.
if __name__ == "__main__":
    # Create dummy template for verification if it doesn't exist
    template_file = "tasks_template.csv"
    columns = [
        "Serial Number", "Website", "Targeted Keywords ( Topic )", 
        "Content ( or Description )", "Website URL ( for BackLinks )", 
        "Username", "Password", "Our Website URL"
    ]
    
    df_template = pd.DataFrame(columns=columns)
    df_template.to_csv(template_file, index=False)
    print(f"[i] Generated sample template file: '{template_file}'. Fill it out and pass it to the importer.")