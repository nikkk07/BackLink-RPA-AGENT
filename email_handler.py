import imaplib
import email
import re
import time


def extract_urls(text_content):
    url_pattern = r'https?://[^\s<>"]+|www\.[^\s<>"]+'
    return re.findall(url_pattern, text_content)


def get_verification_link(email_address, app_password, target_domain,
                           imap_server="imap.gmail.com", max_attempts=12, delay=10):
    print(f"[*] Polling inbox for verification email from: {target_domain}")

    for attempt in range(1, max_attempts + 1):
        print(f"[i] Inbox check attempt {attempt}/{max_attempts}...")
        try:
            mail = imaplib.IMAP4_SSL(imap_server)
            mail.login(email_address, app_password)
            mail.select("inbox")

            search_criterion = f'(UNSEEN FROM "{target_domain}")'
            status, response_data = mail.search(None, search_criterion)
            email_ids = response_data[0].split()

            if email_ids:
                latest_id = email_ids[-1]
                status, msg_data = mail.fetch(latest_id, '(RFC822)')
                raw_email = msg_data[0][1]
                msg = email.message_from_bytes(raw_email)

                body = ""
                if msg.is_multipart():
                    for part in msg.walk():
                        ct = part.get_content_type()
                        if ct in ("text/plain", "text/html"):
                            body += part.get_payload(decode=True).decode(errors='ignore')
                else:
                    body = msg.get_payload(decode=True).decode(errors='ignore')

                links = extract_urls(body)
                mail.store(latest_id, '+FLAGS', '\\Seen')
                mail.logout()

                # Priority: verification keyword match
                for link in links:
                    if any(kw in link.lower() for kw in ["verify", "confirm", "activate", "validate", "register"]):
                        print(f"[✓] Verification link: {link}")
                        return link

                # Fallback: first link found
                if links:
                    print(f"[i] No keyword match, using first link: {links[0]}")
                    return links[0]

            mail.logout()

        except Exception as e:
            print(f"[X] Mail error: {e}")

        time.sleep(delay)

    print("[X] Verification email not received within time limit.")
    return None