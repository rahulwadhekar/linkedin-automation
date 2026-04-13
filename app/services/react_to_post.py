from playwright.sync_api import sync_playwright
import logging
import random
from app.core.human_behavior import human_behavior, update_behavior

logger = logging.getLogger(__name__)


REACTIONS = [
    "Like",
    "Celebrate",
    "Support",
    "Love",
    "Insightful",
    "Curious"
]


def react_to_post(post_url, profile_path="./linkedin_profile_user_2"):
    try:
        with sync_playwright() as p:

            browser = p.chromium.launch_persistent_context(
                user_data_dir=profile_path,
                headless=False
            )

            page = browser.new_page()

            logger.info(f"🌐 Opening post: {post_url}")
            page.goto(post_url, timeout=60000)

            update_behavior("click", True)
            human_behavior("click")

            # ---------------- CHECK LOGIN ---------------- #
            if "login" in page.url:
                logger.error("❌ Session expired")
                update_behavior("click", False)
                browser.close()
                return False

            # ---------------- SCROLL ---------------- #
            human_behavior("scroll")

            # ---------------- FIND LIKE BUTTON ---------------- #
            try:
                like_button = page.locator("button[aria-label*='Like']").first

                if not like_button.is_visible():
                    logger.info("ℹ️ Already reacted or button not found")
                    browser.close()
                    return False

                # 🔥 Random decision: simple like OR reaction
                if random.random() < 0.5:
                    # 👍 Simple Like
                    logger.info("👍 Performing simple Like")
                    like_button.click()

                else:
                    # 🔥 Reaction mode (hover + choose)
                    reaction = random.choice(REACTIONS)

                    logger.info(f"🔥 Reacting with: {reaction}")

                    # Hover to open reaction popup
                    like_button.hover()
                    human_behavior("scroll")

                    reaction_btn = page.locator(f"span:has-text('{reaction}')").first
                    reaction_btn.click()

                update_behavior("click", True)
                human_behavior("click")

                logger.info("✅ Reaction completed")

            except Exception as e:
                logger.error(f"❌ Reaction failed: {e}")
                update_behavior("click", False)
                browser.close()
                return False

            browser.close()
            return True

    except Exception as e:
        logger.error(f"🔥 Reaction error: {e}")
        update_behavior("click", False)
        return False