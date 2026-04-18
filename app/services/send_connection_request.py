import logging
import random
import time

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from app.core.human_behavior import human_behavior, update_behavior

logger = logging.getLogger(__name__)

MESSAGES = [
    "Hi, let's connect! 😊",
    "Hey! Came across your profile, would love to connect.",
    "Hi, I found your profile interesting. Let's connect!",
    "Hello! Great to see your work, let's connect.",
    "Hi there! Would love to be part of your network.",
    "Hey! Let’s connect and grow our network.",
]


# ─────────────────────────────────────────────
# MAIN FUNCTION
# ─────────────────────────────────────────────
def send_connection_request(page, profile_url):

    logger.info(f"🚀 START connection | {profile_url}")

    try:
        # ── OPEN PROFILE ─────────────────────────
        try:
            page.goto(profile_url, timeout=60000)
        except PlaywrightTimeoutError:
            logger.error("❌ Page load timeout")
            return {"error": "timeout"}

        human_behavior("click")
        update_behavior("click", True)

        # ── SESSION CHECK ─────────────────────────
        if "login" in page.url or "checkpoint" in page.url:
            logger.error("❌ Session expired")
            update_behavior("connect", False)
            return {"error": "session_expired"}

        time.sleep(random.uniform(2, 5))

        # ── CHECK ALREADY CONNECTED ───────────────
        try:
            pending_btn = page.locator("button:has-text('Pending')").first
            message_btn = page.locator("button:has-text('Message')").first

            if pending_btn.is_visible():
                logger.info("⚠️ Already sent (Pending)")
                return {"status": "already_pending"}

            if message_btn.is_visible():
                logger.info("⚠️ Already connected")
                return {"status": "already_connected"}

        except Exception as e:
            logger.warning(f"⚠️ Connection status check failed: {e}")

        # ── CLICK CONNECT ─────────────────────────
        try:
            connect_btn = page.locator("button:has-text('Connect')").first

            if connect_btn.is_visible():
                connect_btn.click()
                logger.info("✅ Clicked Connect")

            else:
                logger.info("🔄 Trying More menu")

                more_btn = page.locator("button:has-text('More')").first

                if not more_btn.is_visible():
                    logger.error("❌ No Connect / More button found")
                    return {"error": "no_connect_button"}

                more_btn.click()
                human_behavior("click")

                connect_btn = page.locator("span:has-text('Connect')").first
                connect_btn.click()

                logger.info("✅ Connect from More")

            update_behavior("connect", True)

        except Exception as e:
            logger.error(f"❌ Connect click failed: {e}")
            return {"error": "connect_click_failed"}

        human_behavior("connect")
        time.sleep(random.uniform(2, 4))

        # ── HANDLE LIMIT POPUP ────────────────────
        try:
            limit_popup = page.locator("text=limit").first
            if limit_popup.is_visible():
                logger.error("🚫 LinkedIn limit reached")
                return {"error": "linkedin_limit"}
        except:
            pass

        # ── ADD NOTE ──────────────────────────────
        try:
            add_note_btn = page.locator("button:has-text('Add a note')").first

            if add_note_btn.is_visible():
                add_note_btn.click()
                human_behavior("click")

                textarea = page.locator("textarea")
                message = get_random_message()

                for char in message:
                    textarea.type(char)
                    time.sleep(random.uniform(0.02, 0.08))

                send_btn = page.locator("button:has-text('Send')").last
                send_btn.click()

                logger.info("📨 Sent with note")

            else:
                send_btn = page.locator("button:has-text('Send')").first
                send_btn.click()

                logger.info("📨 Sent without note")

        except Exception as e:
            logger.warning(f"⚠️ Note step failed: {e}")

        # ── FINAL DELAY ─────────────────────────
        delay = random.uniform(3, 8)
        time.sleep(delay)

        logger.info(f"✅ SUCCESS | {profile_url}")

        return {"status": "success"}

    except Exception as e:
        logger.error(f"🔥 FAILED | {profile_url} | {e}")
        update_behavior("connect", False)
        return {"error": "unknown_error"}


def get_random_message():
    return random.choice(MESSAGES)