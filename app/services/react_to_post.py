# from playwright.sync_api import Page
# import logging
# import random
# import time
# from app.core.human_behavior import human_behavior, update_behavior

# logger = logging.getLogger(__name__)

# REACTIONS = [
#     "Like", "Celebrate", "Support",
#     "Love", "Insightful", "Curious"
# ]


# # ---------------- SAFE CLICK ---------------- #

# def safe_click(locator, name="element", retries=2):
#     for attempt in range(retries):
#         try:
#             locator.wait_for(state="visible", timeout=5000)
#             locator.click()
#             logger.info("✅ Clicked: %s", name)
#             return True
#         except Exception as e:
#             logger.warning("⚠️ Retry %d failed for %s: %s", attempt+1, name, e)
#             time.sleep(1)

#     return False


# # ---------------- SINGLE POST REACTION ---------------- #

# def react_to_post(page: Page, post_url):
#     try:
#         logger.info("🌐 [POST] Opening: %s", post_url)

#         page.goto(post_url, timeout=60000)

#         human_behavior("click")

#         # 🔥 LOGIN CHECK
#         if "login" in page.url:
#             logger.warning("❌ [AUTH] Session expired")
#             update_behavior("click", False)
#             return False

#         page.wait_for_timeout(random.randint(2000, 4000))

#         # 🔥 SCROLL
#         scroll_value = random.randint(1500, 3000)
#         logger.info("🔄 [SCROLL] %d px", scroll_value)

#         page.mouse.wheel(0, scroll_value)
#         human_behavior("scroll")

#         # 🔥 MULTI SELECTOR (VERY IMPORTANT)
#         like_button = page.locator(
#             "button[aria-label*='Like'], button[aria-label*='React']"
#         ).first

#         if like_button.count() == 0:
#             logger.warning("⚠️ [UI] Like button not found")
#             update_behavior("click", False)
#             return False

#         # 🔥 CHECK IF ALREADY REACTED
#         try:
#             aria_pressed = like_button.get_attribute("aria-pressed")

#             if aria_pressed == "true":
#                 logger.info("⚠️ Already reacted, skipping")
#                 update_behavior("click", True)
#                 return True

#         except Exception as e:
#             logger.warning("⚠️ Could not check reaction state: %s", e)

#         # 🔥 RANDOM REACTION
#         if random.random() < 0.5:
#             success = safe_click(like_button, "Like Button")

#             if success:
#                 logger.info("👍 [ACTION] Liked")
#                 update_behavior("click", True)
#                 return True

#         else:
#             reaction = random.choice(REACTIONS)
#             logger.info("🎯 [ACTION] Trying reaction: %s", reaction)

#             # 🔥 HOVER WITH RETRY
#             like_button.hover()
#             page.wait_for_timeout(1200)

#             if page.locator("div[role='tooltip']").count() == 0:
#                 logger.info("🔁 Retrying hover for reaction panel")
#                 like_button.hover()
#                 page.wait_for_timeout(1000)

#             human_behavior("scroll")

#             reaction_btn = page.locator(f"span:has-text('{reaction}')").first

#             if reaction_btn.count() > 0:
#                 success = safe_click(reaction_btn, f"{reaction} Button")

#                 if success:
#                     if reaction == "Like":
#                         logger.info("👍 [ACTION] Liked")
#                     else:
#                         logger.info("❤️ [ACTION] Reacted: %s", reaction)

#                     update_behavior("click", True)
#                     return True

#             # 🔥 FALLBACK LIKE
#             logger.info("🔁 [FALLBACK] Clicking Like")
#             success = safe_click(like_button, "Fallback Like")

#             if success:
#                 update_behavior("click", True)
#                 return True

#         update_behavior("click", False)
#         return False

#     except Exception as e:
#         logger.error("🔥 [ERROR] Reaction failed: %s", e)
#         update_behavior("click", False)
#         return False


# # ---------------- MULTIPLE POSTS ---------------- #

# def react_to_multiple_posts(post_urls, page: Page):

#     success_any = False

#     try:
#         for idx, post_url in enumerate(post_urls):

#             logger.info("🚀 [BULK] Processing %d/%d", idx+1, len(post_urls))

#             success = react_to_post(page, post_url)

#             if success:
#                 success_any = True

#             # 🔥 HUMAN DELAY
#             delay = random.randint(10, 25)
#             logger.info("⏳ [DELAY] Sleeping %d sec", delay)

#             time.sleep(delay)

#     except Exception as e:
#         logger.error("🔥 [BULK ERROR] %s", e)

#     return success_any


from playwright.sync_api import Page
import logging
import random
import time
from app.core.human_behavior import human_behavior, update_behavior

logger = logging.getLogger(__name__)

REACTIONS = [
    "Like", "Celebrate", "Support",
    "Love", "Insightful", "Curious"
]


def safe_click(locator, name="element", retries=2):
    for attempt in range(retries):
        try:
            locator.wait_for(state="visible", timeout=5000)
            locator.click()
            logger.info("✅ Clicked: %s", name)
            return True
        except Exception as e:
            logger.warning("⚠️ Retry %d failed for %s: %s", attempt+1, name, e)
            time.sleep(1)
    return False


def react_to_post(page: Page, post_url):
    try:
        logger.info("🌐 [POST] Opening: %s", post_url)

        page.goto(post_url, timeout=60000)
        human_behavior("click")

        # 🔥 SESSION CHECK
        if "login" in page.url or "checkpoint" in page.url:
            logger.warning("❌ [AUTH] Session expired")
            update_behavior("click", False)
            return {"error": "session_expired"}

        page.wait_for_timeout(random.randint(2000, 4000))

        page.mouse.wheel(0, random.randint(1500, 3000))
        human_behavior("scroll")

        like_button = page.locator(
            "button[aria-label*='Like'], button[aria-label*='React']"
        ).first

        if like_button.count() == 0:
            logger.warning("⚠️ Like button not found")
            return False

        # Already reacted check
        try:
            if like_button.get_attribute("aria-pressed") == "true":
                logger.info("⚠️ Already reacted")
                return True
        except:
            pass

        # Random reaction
        if random.random() < 0.5:
            if safe_click(like_button, "Like Button"):
                update_behavior("click", True)
                return True
        else:
            reaction = random.choice(REACTIONS)

            like_button.hover()
            page.wait_for_timeout(1000)

            reaction_btn = page.locator(f"span:has-text('{reaction}')").first

            if reaction_btn.count() > 0:
                if safe_click(reaction_btn, reaction):
                    update_behavior("click", True)
                    return True

            # fallback
            if safe_click(like_button, "Fallback Like"):
                return True

        return False

    except Exception as e:
        logger.error("🔥 Reaction failed: %s", e)
        return False


def react_to_multiple_posts(post_urls, page: Page):

    success_count = 0

    for idx, post_url in enumerate(post_urls):
        logger.info("🚀 Processing %d/%d", idx+1, len(post_urls))

        result = react_to_post(page, post_url)

        if isinstance(result, dict) and result.get("error") == "session_expired":
            return {"error": "session_expired"}

        if result:
            success_count += 1

        time.sleep(random.randint(10, 25))

    return success_count