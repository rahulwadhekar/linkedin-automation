import random
import time
import logging
from app.core.human_behavior import human_behavior, update_behavior

logger = logging.getLogger(__name__)

DM_TEMPLATES = [
    "Hi, thanks for connecting! 😊",
    "Hey! Glad we connected. Looking forward to staying in touch.",
    "Hi there! Nice to connect with you.",
    "Hello! Thanks for connecting, excited to be in your network.",
]


def get_random_dm(name=None):
    msg = random.choice(DM_TEMPLATES)

    if name and random.random() < 0.3:
        return f"Hi {name}, {msg.lower()}"

    return msg


# 🔥 UPDATED → NOW TAKES PAGE (NO BROWSER INSIDE)
def send_dm(page, profile_url, name=None):
    try:
        message = get_random_dm(name)

        logger.info(f"🌐 Opening profile: {profile_url}")
        page.goto(profile_url, timeout=60000)

        human_behavior("click")

        # 🔥 SESSION CHECK
        if "login" in page.url or "checkpoint" in page.url:
            logger.error("❌ Session expired")
            return {"error": "session_expired"}

        # 🔥 CHECK CONNECTION
        message_btn = page.locator("button:has-text('Message')").first

        if message_btn.count() == 0 or not message_btn.is_visible():
            logger.info("⏭️ Not connected → skipping DM")
            return False

        message_btn.click()
        human_behavior("click")

        textarea = page.locator("div[contenteditable='true']").last

        textarea.click()
        human_behavior("click")

        logger.info(f"💬 Sending: {message}")

        for char in message:
            textarea.type(char)
            time.sleep(random.uniform(0.02, 0.06))

        send_btn = page.locator("button:has-text('Send')")

        if send_btn.count() > 0:
            send_btn.last.click()
            human_behavior("message")
            logger.info("📩 DM sent")
            return True

        return False

    except Exception as e:
        logger.error(f"🔥 DM failed: {e}")
        return False