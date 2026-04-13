from playwright.sync_api import sync_playwright
import logging
import random
from app.core.human_behavior import human_behavior, update_behavior
from datetime import datetime, timedelta
from app.models.lead import Lead
logger = logging.getLogger(__name__)
import time


MESSAGES = [
    "Hi, let's connect! 😊",
    "Hey! Came across your profile, would love to connect.",
    "Hi, I found your profile interesting. Let's connect!",
    "Hello! Great to see your work, let's connect.",
    "Hi there! Would love to be part of your network.",
    "Hey! Let’s connect and grow our network.",
    "Hi! I’d love to connect with you.",
    "Hello! Looking forward to connecting with you.",
    "Hi, your profile caught my attention. Let's connect!",
    "Hey! I think we can connect and share ideas.",
    "Hi, happy to connect with like-minded professionals!",
    "Hello! Let’s connect and stay in touch.",
    "Hi! Would be great to connect with you.",
    "Hey, let's build a professional connection!",
    "Hi, I’d love to expand my network with you.",
    "Hello! Great profile, let's connect!",
    "Hi! Looking forward to connecting.",
    "Hey! Let’s stay connected.",
    "Hi, nice to meet you here. Let's connect!",
    "Hello! I’d love to connect and learn from you."
]


def send_connection_request(profile_url, profile_path="./linkedin_profile_user_2"):
    try:
        with sync_playwright() as p:

            browser = p.chromium.launch_persistent_context(
                user_data_dir=profile_path,
                headless=True,
                args=["--disable-blink-features=AutomationControlled"]
            )

            page = browser.new_page()

            logger.info(f"🌐 Opening profile: {profile_url}")
            page.goto(profile_url, timeout=60000)

            update_behavior("click", True)
            human_behavior("click")   # ✅ instead of human_delay

            # ---------------- CHECK LOGIN ---------------- #
            if "login" in page.url:
                logger.error("❌ Session expired")
                update_behavior("connect", False)
                browser.close()
                return False

            # ---------------- CLICK CONNECT ---------------- #

            try:
                connect_btn = page.locator("button:has-text('Connect')").first

                if connect_btn.is_visible():
                    human_behavior("scroll")   # thinking
                    connect_btn.click()
                    update_behavior("connect", True)
                    logger.info("✅ Clicked Connect")

                else:
                    more_btn = page.locator("button:has-text('More')").first
                    more_btn.click()
                    human_behavior("click")

                    connect_btn = page.locator("span:has-text('Connect')").first
                    connect_btn.click()
                    update_behavior("connect", True)

                    logger.info("✅ Clicked Connect from More menu")

            except Exception as e:
                logger.error(f"❌ Connect button not found: {e}")
                update_behavior("connect", False)
                browser.close()
                return False

            human_behavior("connect")

            # ---------------- ADD NOTE (OPTIONAL) ---------------- #

            try:
                add_note_btn = page.locator("button:has-text('Add a note')").first

                if add_note_btn.is_visible():
                    add_note_btn.click()
                    human_behavior("click")

                    textarea = page.locator("textarea")

                    message = get_random_message()

                    # 🔥 Simulate typing
                    for char in message:
                     textarea.type(char)
                     time.sleep(random.uniform(0.02, 0.08))
                    logger.info(f"📝 Added note: {message}")
                    human_behavior("message")

                    send_btn = page.locator("button:has-text('Send')").last
                    send_btn.click()

                    update_behavior("message", True)
                    logger.info("📨 Request sent with note")

                else:
                    send_btn = page.locator("button:has-text('Send')").first
                    send_btn.click()

                    update_behavior("connect", True)
                    logger.info("📨 Request sent without note")

            except Exception as e:
                logger.warning(f"⚠️ Note/send fallback: {e}")
                update_behavior("message", False)

            human_behavior("connect")

            browser.close()
            return True

    except Exception as e:
        logger.error(f"🔥 Failed to send request: {e}")
        update_behavior("connect", False)
        return False
    




def get_pending_old_requests(db):
    seven_days_ago = datetime.utcnow() - timedelta(days=7)

    return db.query(Lead).filter(
        Lead.connection_status == "pending",
        Lead.connection_sent == True,
        Lead.connection_sent_at <= seven_days_ago
    ).all()    


def get_random_message():
    return random.choice(MESSAGES)