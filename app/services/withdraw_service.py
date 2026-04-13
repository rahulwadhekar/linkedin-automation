from playwright.sync_api import sync_playwright
import logging
from app.core.human_behavior import human_behavior, update_behavior

logger = logging.getLogger(__name__)


def withdraw_connection(profile_url, profile_path="./linkedin_profile_user_2"):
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
                update_behavior("connect", False)
                browser.close()
                return False

            # ---------------- CHECK IF ALREADY CONNECTED ---------------- #
            try:
                # If "Message" button exists → already accepted
                message_btn = page.locator("button:has-text('Message')").first

                if message_btn.is_visible():
                    logger.info("✅ Already connected → skipping withdraw")
                    update_behavior("connect", True)
                    browser.close()
                    return False

            except:
                pass

            # ---------------- OPEN MORE MENU ---------------- #
            try:
                more_btn = page.locator("button:has-text('More')").first

                if not more_btn.is_visible():
                    logger.warning("⚠️ More button not found")
                    update_behavior("click", False)
                    browser.close()
                    return False

                human_behavior("scroll")
                more_btn.click()
                update_behavior("click", True)
                human_behavior("click")

            except Exception as e:
                logger.error(f"❌ Failed to open More menu: {e}")
                update_behavior("click", False)
                browser.close()
                return False

            # ---------------- CLICK WITHDRAW ---------------- #
            try:
                withdraw_btn = page.locator("span:has-text('Withdraw')").first

                if not withdraw_btn.is_visible():
                    logger.info("ℹ️ No pending request → skipping")
                    browser.close()
                    return False

                withdraw_btn.click()
                update_behavior("click", True)
                human_behavior("click")

            except Exception as e:
                logger.error(f"❌ Withdraw button not found: {e}")
                update_behavior("click", False)
                browser.close()
                return False

            # ---------------- CONFIRM ---------------- #
            try:
                confirm_btn = page.locator("button:has-text('Withdraw')").last
                confirm_btn.click()

                update_behavior("connect", True)
                human_behavior("connect")

                logger.info(f"🔁 Withdrawn request: {profile_url}")

            except Exception as e:
                logger.error(f"❌ Confirm withdraw failed: {e}")
                update_behavior("connect", False)
                browser.close()
                return False

            browser.close()
            return True

    except Exception as e:
        logger.error(f"🔥 Withdraw failed: {e}")
        update_behavior("connect", False)
        return False