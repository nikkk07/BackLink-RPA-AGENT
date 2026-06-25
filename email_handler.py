import imaplib
import email
import re
import time
import asyncio

def extract_urls(text_content):
    """Uses Regex to find all HTTP/HTTPS links inside the email body."""
    # Matches standard URL patterns
    url_pattern = r'https?://[^\s<>"]+|www\.[^\s<>"]+'
    return re.findall(url_pattern, text_content)

def get_verification_link(email_address, app_password, target_domain, imap_server="imap.gmail.com", max_attempts=12, delay=10):
    """
    Polls the email inbox looking for verification links from a specific domain.
    Loops for a designated time to account for network mail delivery lag.
    """
    print(f"[*] Connecting to mail server ({imap_server}) to fetch activation link...")
    
    for attempt in range(1, max_attempts + 1):
        print(f"[i] Checking inbox (Attempt {attempt}/{max_attempts})...")
        try:
            # 1. Establish secure IMAP connection
            mail = imaplib.IMAP4_SSL(imap_server)
            mail.login(email_address, app_password)
            mail.select("inbox")
            
            # 2. Search for UNREAD emails from the target website domain
            # Adjust the search criteria format if necessary
            search_criterion = f'(UNSEEN FROM "{target_domain}")'
            status, response_data = mail.search(None, search_criterion)
            
            email_ids = response_data[0].split()
            
            if email_ids:
                # Get the latest matching email
                latest_email_id = email_ids[-1]
                status, msg_data = mail.fetch(latest_email_id, '(RFC822)')
                
                raw_email = msg_data[0][1]
                msg = email.message_from_bytes(raw_email)
                
                # 3. Extract the body text from the email content payload
                body = ""
                if msg.is_multipart():
                    for part in msg.walk():
                        content_type = part.get_content_type()
                        if content_type == "text/plain" or content_type == "text/html":
                            body += part.get_payload(decode=True).decode(errors='ignore')
                else:
                    body = msg.get_payload(decode=True).decode(errors='ignore')
                
                # 4. Parse links out of the text
                links = extract_urls(body)
                
                # Mark the mail as read so we don't process it again next time
                mail.store(latest_email_id, '+FLAGS', '\\Seen')
                mail.logout()
                
                # Filter for common verification keywords in URLs
                for link in links:
                    if any(keyword in link.lower() for keyword in ["verify", "confirm", "activate", "validate", "register"]):
                        print(f"[✓] Verification Link Found: {link}")
                        return link
                        
                # Fallback: if no keyword matches but links exist, return the first link found
                if links:
                    print(f"[i] Found link without explicit keyword match: {links[0]}")
                    return links[0]
            
            mail.logout()
            
        except Exception as e:
            print(f"[X] Mailbox processing error: {e}")
            
        # Wait before checking the inbox again to let the web server deliver the mail
        time.sleep(delay)
        
    print("[X] Timeout: Failed to retrieve a verification email within the time limit.")
    return None

# Add this import to your main browser_agent.py orchestrator
from email_handler import get_verification_link

# ... [Inside the core execution flow, after the AI fills the form and clicks submit] ...

print("[*] Registration form submitted. Transitioning to Email Verification Lifecycle...")
await update_task_status(task_id, "Awaiting-Verification")

# Define email server credentials (can be added to your Input CSV file or environment variables)
EMAIL_ACCOUNT = "your_automation_master_email@gmail.com"
EMAIL_APP_PASSWORD = "abcd efgh ijkl mnop" # 16 character App Password

# Call the synchronous email logic inside an async safe executor thread
# Extracting domain name from target_url (e.g., extracts 'wordpress.com')
from urlparse import urlparse
parsed_uri = urlparse(target_url)
target_domain = '{uri.netloc}'.format(uri=parsed_uri).replace("www.", "")

verification_url = get_verification_link(
    email_address=EMAIL_ACCOUNT,
    app_password=EMAIL_APP_PASSWORD,
    target_domain=target_domain
)

if verification_url:
    print(f"[*] Command Engine routing browser to verification channel...")
    # Open a clean tab to complete the link verification step
    verification_page = await context.new_page()
    await verification_page.goto(verification_url)
    await asyncio.sleep(5) # Let the activation scripts trigger completely
    await verification_page.close()
    
    print("[✓] Account activated successfully.")
    await update_task_status(task_id, "Verified")
    
    # -------------------------------------------------------------
    # Next Stage: Proceed to log back into the account and paste the 
    # backlink article content.
    # -------------------------------------------------------------
else:
    print("[X] Verification routine failed. Terminating task workflow.")
    await update_task_status(task_id, "Failed-Verification-Timeout")