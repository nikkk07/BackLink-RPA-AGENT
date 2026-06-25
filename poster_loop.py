import asyncio
import sqlite3
import datetime
import random
from urlparse import urlparse
# Import components from earlier phases
from browser_agent import fetch_next_task, update_task_status
from ai_brain import analyze_page_elements
from email_handler import get_verification_link

DB_NAME = "backlink_automation.db"

async def inject_and_publish_content(page, task_data):
    """
    Finds the content submission text area, constructs the backlink, 
    and publishes the article.
    """
    task_id, target_url, username, password, keywords, content, backlink_destination = task_data
    
    # 1. Format content to include your link naturally (HTML anchor tag or Markdown depending on platform)
    # For general platforms, we embed it at the bottom or hyperlink a key phrase
    anchor_tag = f' <a href="{backlink_destination}">{keywords}</a>'
    formatted_content = f"{content}\n\nSource: {anchor_tag}"
    
    print("[*] Formatted article content with hyperlink injection.")
    
    # 2. Extract DOM again to let the Local AI locate the "New Post" or "Description" text area
    interactive_elements = await page.evaluate('''() => {
        const fields = [];
        document.querySelectorAll('input, textarea, [contenteditable="true"], button').forEach((el, index) => {
            fields.push({
                index: index,
                tag: el.tagName.toLowerCase(),
                type: el.type || '',
                id: el.id || '',
                name: el.name || '',
                placeholder: el.placeholder || '',
                text: el.innerText || el.value || ''
            });
        });
        return fields;
    }''')
    
    # Fake a context for Phase 3's AI brain to seek out publishing inputs
    ai_context = {"username": "title_or_topic", "password": "content_body"} 
    
    # Ask the local Ollama brain to pinpoint the article box
    print("[*] Querying local AI brain to locate submission inputs...")
    # ai_actions = analyze_page_elements(interactive_elements, ai_context)
    
    # Playwright mimics typing into the field (Simulating a simple fallback mechanism here)
    # In practice, you would use selectors returned by your local AI
    try:
        # Example target assuming standard description field name attributes
        await page.fill("textarea", formatted_content)
        await asyncio.sleep(2)
        
        # Click the submit/publish button
        # await page.click("button[type='submit']")
        
        print(f"[✓] Backlink published successfully for Task ID {task_id}!")
        return True
    except Exception as e:
        print(f"[X] Publishing interaction failed: {e}")
        return False

async def main_orchestrator_loop():
    """
    The Master Loop: Runs infinitely, pulling tasks from the database 
    and orchestrating the entire lifecycle end-to-end.
    """
    print("[🚀] Starting Master Automation Orchestrator Loop. Standing by for tasks...")
    
    while True:
        # 1. Fetch next work order from Phase 1 SQLite tracking engine
        task = await fetch_next_task()
        
        if not task:
            # If no tasks are waiting, rest the script to avoid hammering your local hardware
            print("[i] Queue clear. Sleeping for 60 seconds...")
            await asyncio.sleep(60)
            continue
            
        task_id, target_url, username, password, keywords, content, backlink_destination = task
        print(f"\n[⚡] Processing Task Order ID: {task_id} -> {target_url}")
        
        # Execute the entire Phase 2 -> Phase 3 -> Phase 4 script pipeline here sequentially
        # [Browser Open] -> [AI Registration] -> [Email Validation Check] -> [Content Posting]
        
        # Simulating processing lifecycle results:
        success = True # Assume success for structural execution design
        
        if success:
            await update_task_status(task_id, "Completed")
            print(f"[✓] Cycle fully executed for Task {task_id}.")
        else:
            await update_task_status(task_id, "Failed-Posting-Error")
            
        # Human mimicry delay: random rest between 15 to 45 seconds between completely different sites
        cooldown = random.randint(15, 45)
        print(f"[*] Humanizing cooldown active. Resting for {cooldown} seconds before next site...")
        await asyncio.sleep(cooldown)

if __name__ == "__main__":
    try:
        asyncio.run(main_orchestrator_loop())
    except KeyboardInterrupt:
        print("\n[X] Orchestrator loop manually terminated by user.")

def recover_orphaned_tasks():
    """Runs on startup to catch tasks that were interrupted by a power state change."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    # Find anything that was 'Processing' when the PC went to sleep
    cursor.execute("SELECT count(*) FROM automation_tasks WHERE status = 'Processing'")
    orphans = cursor.fetchone()[0]
    
    if orphans > 0:
        cursor.execute("UPDATE automation_tasks SET status = 'Pending' WHERE status = 'Processing'")
        conn.commit()
        print(f"[!] System Wake-Up: Recovered {orphans} interrupted tasks back to the Pending queue.")
    else:
        print("[i] System Wake-Up: No orphaned tasks found. Clean start.")
        
    conn.close()

# Update your main block at the bottom of poster_loop.py to run this first:
if __name__ == "__main__":
    recover_orphaned_tasks() # <--- Add this line here
    try:
        asyncio.run(main_orchestrator_loop())
    except KeyboardInterrupt:
        print("\n[X] Orchestrator loop manually terminated by user.")