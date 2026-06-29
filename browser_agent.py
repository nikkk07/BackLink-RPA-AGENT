import asyncio
import sqlite3
import datetime
import os
import random
from urllib.parse import urlparse
from playwright.async_api import async_playwright
from ai_brain import analyze_page_elements
from email_handler import get_verification_link

# ──────────────────────────────────────────────
# CONSTANTS
# ──────────────────────────────────────────────
DB_NAME        = "backlink_automation.db"
SESSION_DIR    = "sessions"
EMAIL_ACCOUNT  = "weoneaviation0404@gmail.com"
EMAIL_APP_PASS = "WeOne@0404"
REG_USERNAME   = "weone_aviation"
REG_PASSWORD   = "WeOne@0404"
HEADLESS       = False  # Set True to run silently in background

os.makedirs(SESSION_DIR, exist_ok=True)


# ──────────────────────────────────────────────
# DATABASE HELPERS
# ──────────────────────────────────────────────
async def fetch_next_task():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('''
        SELECT id, target_url, username, password, keywords, content, backlink_destination
        FROM automation_tasks
        WHERE status = 'Pending'
        ORDER BY id ASC LIMIT 1
    ''')
    task = cursor.fetchone()
    if task:
        cursor.execute(
            "UPDATE automation_tasks SET status = 'Processing', last_updated = ? WHERE id = ?",
            (datetime.datetime.now(), task[0])
        )
        conn.commit()
    conn.close()
    return task


async def update_task_status(task_id, status_string):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE automation_tasks SET status = ?, last_updated = ? WHERE id = ?",
        (status_string, datetime.datetime.now(), task_id)
    )
    conn.commit()
    conn.close()
    print(f"[i] Task {task_id} → {status_string}")


def recover_orphaned_tasks():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT count(*) FROM automation_tasks WHERE status = 'Processing'")
    orphans = cursor.fetchone()[0]
    if orphans > 0:
        cursor.execute("UPDATE automation_tasks SET status = 'Pending' WHERE status = 'Processing'")
        conn.commit()
        print(f"[!] Recovered {orphans} orphaned tasks → Pending")
    conn.close()


# ──────────────────────────────────────────────
# BROWSER HELPERS
# ──────────────────────────────────────────────
def get_session_file(task_id):
    return os.path.join(SESSION_DIR, f"session_{task_id}.json")


async def human_delay(min_ms=800, max_ms=2200):
    await asyncio.sleep(random.uniform(min_ms / 1000, max_ms / 1000))


async def safe_fill(page, selector, value):
    try:
        await page.wait_for_selector(selector, timeout=5000)
        await page.click(selector)
        await human_delay(300, 700)
        await page.fill(selector, value)
        return True
    except Exception as e:
        print(f"[X] Fill failed for '{selector}': {e}")
        return False


async def safe_click(page, selector):
    try:
        await page.wait_for_selector(selector, timeout=5000)
        await human_delay(300, 700)
        await page.click(selector)
        return True
    except Exception as e:
        print(f"[X] Click failed for '{selector}': {e}")
        return False


# ──────────────────────────────────────────────
# PHASE 1 — FIND & CLICK REGISTER / LOGIN BUTTON
# ──────────────────────────────────────────────
async def find_and_click_register(page):
    """
    Tries common register/signup link patterns first.
    Falls back to AI Brain if nothing found.
    """
    print("[*] Searching for Register / Sign Up button...")

    # Common text patterns for register buttons
    register_texts = [
        "register", "sign up", "signup", "create account",
        "join", "get started", "join now", "new user"
    ]

    for text in register_texts:
        try:
            locator = page.get_by_role("link", name=text, exact=False)
            if await locator.count() > 0:
                await locator.first.click()
                await page.wait_for_load_state("domcontentloaded")
                print(f"[✓] Clicked register button (text match: '{text}')")
                return True
        except:
            pass

    # Try button role too
    for text in register_texts:
        try:
            locator = page.get_by_role("button", name=text, exact=False)
            if await locator.count() > 0:
                await locator.first.click()
                await page.wait_for_load_state("domcontentloaded")
                print(f"[✓] Clicked register button (button role: '{text}')")
                return True
        except:
            pass

    # AI Brain fallback — scan DOM for register link
    print("[*] Text match failed. Asking AI Brain to locate register button...")
    html = await page.content()
    selectors = analyze_page_elements(html, context_mode="find_register_button")
    reg_selector = selectors.get("register_button") or selectors.get("submit_button")
    if reg_selector:
        clicked = await safe_click(page, reg_selector)
        if clicked:
            await page.wait_for_load_state("domcontentloaded")
            print(f"[✓] AI clicked register button: {reg_selector}")
            return True

    print("[X] Could not find register button on this page.")
    return False


# ──────────────────────────────────────────────
# PHASE 2 — FILL REGISTRATION FORM
# ──────────────────────────────────────────────
async def fill_registration_form(page, email, username, password):
    print("[*] Capturing registration form DOM for AI analysis...")
    html = await page.content()
    selectors = analyze_page_elements(html, context_mode="register")
    print(f"[✓] AI Selectors: {selectors}")

    filled = 0

    # Fill username / email fields
    username_sel = selectors.get("username_field")
    password_sel = selectors.get("password_field")
    submit_sel   = selectors.get("submit_button")

    # Try to fill email field separately if present
    email_patterns = ['input[type="email"]', 'input[name*="email"]', 'input[id*="email"]']
    for ep in email_patterns:
        try:
            if await page.locator(ep).count() > 0:
                await safe_fill(page, ep, email)
                filled += 1
                break
        except:
            pass

    if username_sel:
        ok = await safe_fill(page, username_sel, username)
        if ok:
            filled += 1

    if password_sel:
        ok = await safe_fill(page, password_sel, password)
        if ok:
            filled += 1
        # Fill confirm password if present
        confirm_patterns = [
            'input[name*="confirm"]', 'input[name*="password2"]',
            'input[id*="confirm"]', 'input[name*="repeat"]'
        ]
        for cp in confirm_patterns:
            try:
                if await page.locator(cp).count() > 0:
                    await safe_fill(page, cp, password)
                    break
            except:
                pass

    if filled == 0:
        print("[X] AI could not locate any fillable fields on registration form.")
        return False

    await human_delay(1000, 2000)

    # Submit
    if submit_sel:
        await safe_click(page, submit_sel)
    else:
        # Fallback submit patterns
        for fb in ['button[type="submit"]', 'input[type="submit"]', 'button:has-text("Register")', 'button:has-text("Sign Up")']:
            try:
                if await page.locator(fb).count() > 0:
                    await page.locator(fb).first.click()
                    break
            except:
                pass

    await page.wait_for_load_state("domcontentloaded")
    print("[✓] Registration form submitted.")
    return True


# ──────────────────────────────────────────────
# PHASE 3 — EMAIL VERIFICATION
# ──────────────────────────────────────────────
async def handle_email_verification(context, task_id, target_url):
    print("[*] Checking if email verification is required...")
    await update_task_status(task_id, "Awaiting-Verification")

    parsed = urlparse(target_url)
    target_domain = parsed.netloc.replace("www.", "")

    verification_url = await asyncio.get_event_loop().run_in_executor(
        None,
        lambda: get_verification_link(
            email_address=EMAIL_ACCOUNT,
            app_password=EMAIL_APP_PASS,
            target_domain=target_domain,
            max_attempts=12,
            delay=10
        )
    )

    if verification_url:
        print(f"[✓] Verification link found. Opening...")
        v_page = await context.new_page()
        await v_page.goto(verification_url, timeout=30000)
        await asyncio.sleep(5)
        await v_page.close()
        await update_task_status(task_id, "Verified")
        print("[✓] Account verified successfully.")
        return True
    else:
        print("[i] No verification email found — either not required or already verified.")
        return True  # Continue anyway; some sites don't need it


# ──────────────────────────────────────────────
# PHASE 4 — LOGIN AFTER REGISTRATION
# ──────────────────────────────────────────────
async def login_after_registration(page, target_url, email, password):
    print("[*] Attempting login after registration...")

    # First look for login link on current page
    login_texts = ["login", "log in", "sign in", "signin"]
    for text in login_texts:
        try:
            locator = page.get_by_role("link", name=text, exact=False)
            if await locator.count() > 0:
                await locator.first.click()
                await page.wait_for_load_state("domcontentloaded")
                break
        except:
            pass

    await human_delay(1000, 2000)
    html = await page.content()
    selectors = analyze_page_elements(html, context_mode="login")
    print(f"[✓] Login selectors: {selectors}")

    username_sel = selectors.get("username_field")
    password_sel = selectors.get("password_field")
    submit_sel   = selectors.get("submit_button")

    if username_sel:
        await safe_fill(page, username_sel, email)
    if password_sel:
        await safe_fill(page, password_sel, password)

    await human_delay(800, 1500)

    if submit_sel:
        await safe_click(page, submit_sel)
    else:
        for fb in ['button[type="submit"]', 'input[type="submit"]', 'button:has-text("Login")', 'button:has-text("Sign In")']:
            try:
                if await page.locator(fb).count() > 0:
                    await page.locator(fb).first.click()
                    break
            except:
                pass

    await page.wait_for_load_state("domcontentloaded")
    print("[✓] Login submitted.")
    return True


# ──────────────────────────────────────────────
# PHASE 5 — POST CONTENT WITH BACKLINK
# ──────────────────────────────────────────────
async def post_content(page, keywords, content, backlink_destination):
    print("[*] Looking for content submission area...")

    # Format content with backlink
    formatted_content = f"{content}\n\nRead more: {backlink_destination}"
    formatted_title   = keywords

    html = await page.content()
    selectors = analyze_page_elements(html, context_mode="post_content")
    print(f"[✓] Post selectors: {selectors}")

    # Try to find a "New Post" or "Write" button first
    new_post_texts = ["new post", "write", "add post", "create post", "submit", "contribute", "add article"]
    for text in new_post_texts:
        try:
            locator = page.get_by_role("link", name=text, exact=False)
            if await locator.count() > 0:
                await locator.first.click()
                await page.wait_for_load_state("domcontentloaded")
                await human_delay(1000, 2000)
                html = await page.content()
                selectors = analyze_page_elements(html, context_mode="post_content")
                break
        except:
            pass

    # Fill title if present
    title_patterns = [
        'input[name*="title"]', 'input[id*="title"]',
        'input[placeholder*="title"]', 'input[placeholder*="Title"]'
    ]
    for tp in title_patterns:
        try:
            if await page.locator(tp).count() > 0:
                await safe_fill(page, tp, formatted_title)
                break
        except:
            pass

    # Fill content / description area
    username_sel = selectors.get("username_field")  # AI maps content area here sometimes
    content_filled = False

    content_patterns = [
        'textarea', '[contenteditable="true"]',
        'textarea[name*="content"]', 'textarea[name*="body"]',
        'textarea[name*="description"]', 'textarea[id*="content"]'
    ]
    for cp in content_patterns:
        try:
            if await page.locator(cp).count() > 0:
                await safe_fill(page, cp, formatted_content)
                content_filled = True
                break
        except:
            pass

    if not content_filled and username_sel:
        await safe_fill(page, username_sel, formatted_content)
        content_filled = True

    if not content_filled:
        print("[X] Could not find content submission area.")
        return False

    await human_delay(1500, 3000)

    # Submit post
    submit_sel = selectors.get("submit_button")
    if submit_sel:
        await safe_click(page, submit_sel)
    else:
        for fb in ['button[type="submit"]', 'input[type="submit"]', 'button:has-text("Post")', 'button:has-text("Submit")', 'button:has-text("Publish")']:
            try:
                if await page.locator(fb).count() > 0:
                    await page.locator(fb).first.click()
                    break
            except:
                pass

    await page.wait_for_load_state("domcontentloaded")
    print("[✓] Content posted with backlink.")
    return True


# ──────────────────────────────────────────────
# MAIN ENGINE — FULL PIPELINE
# ──────────────────────────────────────────────
async def run_full_pipeline(task):
    task_id, target_url, username, password, keywords, content, backlink_destination = task

    # Override with constants
    username = REG_USERNAME
    password = REG_PASSWORD

    print(f"\n[⚡] Task {task_id} → {target_url}")

    session_file = get_session_file(task_id)

    async with async_playwright() as p:
        browser = await p.chromium.launch(
            headless=HEADLESS,
            args=["--disable-blink-features=AutomationControlled", "--no-sandbox"]
        )

        # Load saved session if exists (skip re-registration)
        if os.path.exists(session_file):
            print("[*] Saved session found. Resuming...")
            context = await browser.new_context(
                storage_state=session_file,
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                viewport={"width": 1280, "height": 720}
            )
        else:
            context = await browser.new_context(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                viewport={"width": 1280, "height": 720},
                device_scale_factor=1,
                is_mobile=False,
                has_touch=False
            )

        page = await context.new_page()

        try:
            # ── STEP 1: Navigate ──
            print(f"[*] Navigating to {target_url}...")
            response = await page.goto(target_url, timeout=30000, wait_until="domcontentloaded")

            if response and response.status >= 400:
                print(f"[X] HTTP {response.status}")
                await update_task_status(task_id, f"Failed-HTTP-{response.status}")
                return False

            print("[✓] Page loaded.")
            await human_delay(1500, 3000)

            if not os.path.exists(session_file):
                # ── STEP 2: Find & Click Register ──
                clicked = await find_and_click_register(page)
                if not clicked:
                    await update_task_status(task_id, "Failed-No-Register-Button")
                    return False

                await human_delay(1500, 2500)

                # ── STEP 3: Fill Registration Form ──
                filled = await fill_registration_form(page, EMAIL_ACCOUNT, username, password)
                if not filled:
                    await update_task_status(task_id, "Failed-Registration-Form")
                    return False

                await update_task_status(task_id, "Registered")
                await human_delay(2000, 4000)

                # ── STEP 4: Email Verification ──
                await handle_email_verification(context, task_id, target_url)
                await human_delay(2000, 3000)

                # ── STEP 5: Login ──
                await page.goto(target_url, timeout=30000, wait_until="domcontentloaded")
                await human_delay(1500, 2500)
                await login_after_registration(page, EMAIL_ACCOUNT, password)
                await human_delay(2000, 3000)

                # Save session so we don't re-register next time
                await context.storage_state(path=session_file)
                print("[✓] Session saved.")

            # ── STEP 6: Post Content ──
            posted = await post_content(page, keywords, content, backlink_destination)
            if not posted:
                await update_task_status(task_id, "Failed-Posting")
                return False

            await update_task_status(task_id, "Completed")
            print(f"[✓] Task {task_id} completed successfully!")
            return True

        except Exception as e:
            print(f"[X] Pipeline error: {e}")
            await update_task_status(task_id, "Failed-Crash")
            return False

        finally:
            await browser.close()


async def run_browser_agent():
    task = await fetch_next_task()
    if not task:
        print("[i] No pending tasks.")
        return
    await run_full_pipeline(task)


if __name__ == "__main__":
    recover_orphaned_tasks()
    asyncio.run(run_browser_agent())