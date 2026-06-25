import asyncio
import sqlite3
import datetime
from playwright.async_api import async_playwright

DB_NAME = "backlink_automation.db"

async def fetch_next_task():
    """Queries the database for the next pending task and reserves it."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    # Select the oldest pending task
    cursor.execute('''
        SELECT id, target_url, username, password, keywords, content, backlink_destination 
        FROM automation_tasks 
        WHERE status = 'Pending' 
        ORDER BY id ASC LIMIT 1
    ''')
    task = cursor.fetchone()
    
    if task:
        task_id = task[0]
        # Change status to 'Processing' immediately to lock the row
        cursor.execute(
            "UPDATE automation_tasks SET status = 'Processing', last_updated = ? WHERE id = ?", 
            (datetime.datetime.now(), task_id)
        )
        conn.commit()
    
    conn.close()
    return task

async def update_task_status(task_id, status_string):
    """Updates the task status when a phase finishes or fails."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE automation_tasks SET status = ?, last_updated = ? WHERE id = ?", 
        (status_string, datetime.datetime.now(), task_id)
    )
    conn.commit()
    conn.close()
    print(f"[i] Task ID {task_id} status updated to: {status_string}")

async def run_browser_agent():
    # 1. Fetch data from Phase 1 database
    task = await fetch_next_task()
    if not task:
        print("[i] No pending tasks found in the database queue.")
        return

    task_id, target_url, username, password, keywords, content, backlink_destination = task
    print(f"[*] Starting Automation Engine for Target: {target_url}")

    # 2. Launch Playwright
    async with async_playwright() as p:
        # Launching Chromium. 'headless=False' allows you to watch the AI work visually.
        browser = await p.chromium.launch(
            headless=False, 
            args=[
                "--disable-blink-features=AutomationControlled", # Hides the automation flag
                "--no-sandbox"
            ]
        )
        
        # 3. Create a browser context with realistic fingerprints
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            viewport={"width": 1280, "height": 720},
            device_scale_factor=1,
            is_mobile=False,
            has_touch=False
        )
        
        page = await context.new_page()
        
        try:
            # 4. Navigate to the registration or target page
            print(f"[*] Navigating to {target_url}...")
            # 30-second timeout to prevent the script from hanging forever
            response = await page.goto(target_url, timeout=30000, wait_until="domcontentloaded")
            
            if response.status >= 400:
                print(f"[X] HTTP Error {response.status} encountered.")
                await update_task_status(task_id, f"Failed-HTTP-{response.status}")
                await browser.close()
                return

            print("[✓] Page loaded successfully.")
            
            # -------------------------------------------------------------
            # PLACEHOLDER: Phase 3 / Phase 4 logic goes here.
            # This is where the AI takes over to analyze the page structure,
            # fill fields, bypass CAPTCHAs, and click submit.
            # -------------------------------------------------------------
            
            # Temporary pause so you can inspect the loaded page before it auto-closes
            await asyncio.sleep(5) 
            
            # For now, update state to show navigation succeeded
            await update_task_status(task_id, "Awaiting-AI-Analysis")

        except Exception as e:
            print(f"[X] An error occurred during execution: {str(e)}")
            await update_task_status(task_id, f"Failed-Timeout/Crash")
        
        finally:
            print("[*] Closing browser session.")
            await browser.close()

if __name__ == "__main__":
    # Run the async loop
    asyncio.run(run_browser_agent())


import os

SESSION_FILE = "browser_state.json"

# ... [Inside run_browser_agent()] ...

# 1. Check if we have a saved session from before the PC slept
if os.path.exists(SESSION_FILE):
    print("[*] Loading previous browser session cookies...")
    context = await browser.new_context(
        storage_state=SESSION_FILE,
        user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36...",
        # ... other settings
    )
else:
    print("[*] No saved session found. Starting fresh.")
    context = await browser.new_context(
        user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36...",
        # ... other settings
    )

page = await context.new_page()

# ... [Run your site navigation and login/registration here] ...

# 2. IMPORTANT: After successfully logging in or verifying, SAVE the state
await context.storage_state(path=SESSION_FILE)
print("[✓] Browser cookies saved to disk. Safe to sleep/restart.")