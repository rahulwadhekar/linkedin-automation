import random
import time
import logging
from datetime import datetime, timedelta

from playwright.sync_api import sync_playwright
from app.core.human_behavior import human_behavior, update_behavior

logger = logging.getLogger(__name__)


# ---------------- MESSAGE TEMPLATES ---------------- #

DM_TEMPLATES = [
    "Hi, thanks for connecting! 😊",
    "Hey! Glad we connected. Looking forward to staying in touch.",
    "Hi there! Nice to connect with you.",
    "Hello! Thanks for connecting, excited to be in your network.",
    "Hey! Appreciate the connection 👍",
    "Hi! Great to connect with you here.",
    "Hello! Happy to connect and share ideas.",
    "Hey! Looking forward to learning from you.",
    "Hi, thanks for accepting the request!",
    "Hello! Glad to be part of your network."
]


def get_random_dm(name=None):
    msg = random.choice(DM_TEMPLATES)

    if name and random.random() < 0.3:
        return f"Hi {name}, {msg.lower()}"

    return msg


# ---------------- DM SENDER ---------------- #

def send_dm(profile_url, name=None, profile_path="./profiles/linkedin_profile_user_1"):
    try:
        message = get_random_dm(name)

        with sync_playwright() as p:

            browser = p.chromium.launch_persistent_context(
                user_data_dir=profile_path,
                headless=False
            )

            page = browser.new_page()

            logger.info(f"🌐 Opening profile: {profile_url}")
            page.goto(profile_url, timeout=60000)

            update_behavior("click", True)
            human_behavior("click")

            # ---------------- CHECK LOGIN ---------------- #
            if "login" in page.url:
                logger.error("❌ Session expired")
                update_behavior("message", False)
                browser.close()
                return False

            # ---------------- CHECK ACCEPTED ---------------- #
            try:
                message_btn = page.locator("button:has-text('Message')").first

                if message_btn.count() == 0 or not message_btn.is_visible():
                    logger.info("⏭️ Not connected → skipping DM")
                    browser.close()
                    return False

            except:
                logger.info("⏭️ Cannot verify connection → skipping")
                browser.close()
                return False

            # ---------------- OPEN CHAT ---------------- #
            message_btn.click()
            human_behavior("click")

            # ---------------- TYPE MESSAGE ---------------- #
            try:
                textarea = page.locator("div[contenteditable='true']").last

                textarea.click()
                human_behavior("click")

                logger.info(f"💬 Sending message: {message}")

                # 🔥 Fast realistic typing
                for char in message:
                    textarea.type(char)
                    time.sleep(random.uniform(0.02, 0.06))

                # ---------------- SEND ---------------- #
                send_btn = page.locator("button:has-text('Send')")

                if send_btn.count() > 0:
                    send_btn.last.click()

                    update_behavior("message", True)
                    human_behavior("message")

                    logger.info("📩 DM sent successfully")
                else:
                    logger.warning("⚠️ Send button not found")
                    update_behavior("message", False)
                    browser.close()
                    return False

            except Exception as e:
                logger.error(f"❌ Message send failed: {e}")
                update_behavior("message", False)
                browser.close()
                return False

            browser.close()
            return True

    except Exception as e:
        logger.error(f"🔥 DM failed: {e}")
        update_behavior("message", False)
        return False