import asyncio
import sqlite3
import random
from browser_agent import fetch_next_task, update_task_status, run_full_pipeline, recover_orphaned_tasks

DB_NAME = "backlink_automation.db"


async def main_orchestrator_loop():
    print("[🚀] Master Orchestrator started. Waiting for tasks...")

    while True:
        task = await fetch_next_task()

        if not task:
            print("[i] Queue empty. Sleeping 60 seconds...")
            await asyncio.sleep(60)
            continue

        task_id = task[0]
        target_url = task[1]
        print(f"\n[⚡] Processing Task {task_id} → {target_url}")

        success = await run_full_pipeline(task)

        if success:
            print(f"[✓] Task {task_id} done.")
        else:
            print(f"[X] Task {task_id} failed. Check status in DB.")

        cooldown = random.randint(15, 45)
        print(f"[*] Cooldown: {cooldown}s before next task...")
        await asyncio.sleep(cooldown)


if __name__ == "__main__":
    recover_orphaned_tasks()
    try:
        asyncio.run(main_orchestrator_loop())
    except KeyboardInterrupt:
        print("\n[X] Orchestrator stopped by user.")