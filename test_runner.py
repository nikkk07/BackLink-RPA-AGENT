import os
import sys
import sqlite3
import asyncio
import pandas as pd
from urllib.parse import urlparse

DB_NAME = "backlink_automation.db"


def setup_database():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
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


def find_data_file():
    priority_names = [
        "testing.xlsx", "testing.csv",
        "FlyStar work sheet.xlsx - Sheet1.csv",
        "FlyStar work sheet.xlsx"
    ]
    for name in priority_names:
        if os.path.exists(name):
            return name
    for file in os.listdir('.'):
        if file.endswith('.csv') or file.endswith('.xlsx') or file.endswith('.xls'):
            return file
    return None


def import_from_excel():
    data_file = find_data_file()
    if not data_file:
        print(f"\n[X] No .xlsx or .csv found in: {os.getcwd()}")
        return

    print(f"\n[*] Found data file: '{data_file}'. Attempting parsing...")
    try:
        if data_file.lower().endswith('.csv'):
            df = pd.read_csv(data_file, header=None, dtype=str)
        else:
            df = pd.read_excel(data_file, engine='openpyxl', header=None, dtype=str)
    except Exception as e:
        print(f"[X] Failed to read data file: {e}")
        return

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    new_records = 0

    print("[*] Scanning file for target URLs...")
    for idx, row in df.iterrows():
        target_url = None
        for cell_value in row.values:
            val_str = str(cell_value).strip()
            if val_str.startswith("http://") or val_str.startswith("https://"):
                target_url = val_str
                break
        if not target_url:
            continue
        try:
            parsed = urlparse(target_url)
            platform_name = parsed.netloc.replace("www.", "")
        except:
            platform_name = "Unknown Platform"

        serial   = str(idx + 1)
        username = "weone_aviation"
        password = "WeOne@0404"
        keywords = "Flight Training"
        content  = "Sample backlink content."
        our_url  = "https://flystaraviator.com"

        cursor.execute("SELECT id FROM automation_tasks WHERE target_url = ?", (target_url,))
        if not cursor.fetchone():
            cursor.execute('''
                INSERT INTO automation_tasks
                (serial_number, target_platform, target_url, keywords, content, backlink_destination, username, password)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (serial, platform_name, target_url, keywords, content, our_url, username, password))
            new_records += 1

    conn.commit()
    conn.close()
    if new_records > 0:
        print(f"[✓] Import complete! Added {new_records} new tasks.")
    else:
        print("[i] File parsed, but no *new* URLs were found (already in database).")


def view_database_queue():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT id, serial_number, target_platform, status FROM automation_tasks")
    rows = cursor.fetchall()
    conn.close()

    if not rows:
        print("\n[i] Database queue is empty. Run Option 1 first.")
        return

    print("\n" + "="*70)
    print(f"{'ID':<5} | {'S.No':<6} | {'Target Platform':<35} | {'State':<15}")
    print("="*70)
    for row in rows:
        print(f"{row[0]:<5} | {row[1]:<6} | {row[2][:35]:<35} | {row[3]:<15}")
    print("="*70)


async def test_single_row(task_id):
    """Runs the FULL pipeline on a single task."""
    from browser_agent import run_full_pipeline

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('''
        SELECT id, target_url, username, password, keywords, content, backlink_destination
        FROM automation_tasks WHERE id = ?
    ''', (task_id,))
    task = cursor.fetchone()
    conn.close()

    if not task:
        print(f"\n[X] Task ID {task_id} not found.")
        return

    # Reset status so pipeline processes it
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("UPDATE automation_tasks SET status = 'Pending' WHERE id = ?", (task_id,))
    conn.commit()
    conn.close()

    await run_full_pipeline(task)


def clear_database():
    if os.path.exists(DB_NAME):
        os.remove(DB_NAME)
        print("\n[✓] Database cleared.")
    else:
        print("\n[i] No database found.")


def show_menu():
    print("\n" + "#"*55)
    print("##      AUTONOMOUS SEO RPA AGENT TEST RUNNER       ##")
    print("#"*55)
    print("1. Initialize DB & Auto-Import URLs from Data Sheet")
    print("2. View Current Tasks Queue Status")
    print("3. Execute Single Target Full Pipeline Run")
    print("4. Reset Database (Wipe All Records)")
    print("5. Exit Test Runner")
    print("#"*55)


def main():
    setup_database()
    while True:
        show_menu()
        choice = input("Enter choice (1-5): ").strip()

        if choice == "1":
            import_from_excel()
        elif choice == "2":
            view_database_queue()
        elif choice == "3":
            view_database_queue()
            tid_input = input("\nEnter Task ID to run: ").strip()
            if tid_input.isdigit():
                asyncio.run(test_single_row(int(tid_input)))
            else:
                print("[X] Invalid Task ID.")
        elif choice == "4":
            confirm = input("Are you sure? (y/n): ").strip().lower()
            if confirm == 'y':
                clear_database()
                setup_database()
        elif choice == "5":
            print("\nExiting. Goodbye!")
            sys.exit(0)
        else:
            print("[X] Invalid choice.")


if __name__ == "__main__":
    main()