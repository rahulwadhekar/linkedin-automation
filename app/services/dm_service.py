from playwright.sync_api import sync_playwright
import logging
from app.core.human_behavior import human_behavior, update_behavior

logger = logging.getLogger(__name__)


def send_dm(profile_url, message, profile_path="./linkedin_profile_user_2"):
    try:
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

                if not message_btn.is_visible():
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

                # 🔥 simulate typing
                for char in message:
                    textarea.type(char)
                    human_behavior("scroll")

                # ---------------- SEND ---------------- #
                send_btn = page.locator("button:has-text('Send')").last
                send_btn.click()

                update_behavior("message", True)
                human_behavior("message")

                logger.info("📩 DM sent successfully")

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