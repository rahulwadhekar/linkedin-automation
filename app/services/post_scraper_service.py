from playwright.sync_api import Page
import logging
import random
import time

from app.core.human_behavior import human_behavior, update_behavior

logger = logging.getLogger(__name__)


# ---------------- SAFE NAVIGATION ---------------- #

def safe_goto(page: Page, url, retries=3):
    for attempt in range(retries):
        try:
            logger.info("🌐 [NAV] Opening URL: %s | Attempt: %d", url, attempt + 1)

            page.goto(
                url,
                wait_until="domcontentloaded",
                timeout=45000
            )

            logger.info("✅ [NAV] Loaded URL: %s", page.url)

            update_behavior("scrape", True)
            return True

        except Exception as e:
            logger.warning("⚠️ [NAV] Attempt %d failed: %s", attempt + 1, e)

            update_behavior("scrape", False)
            human_behavior("scroll")
            time.sleep(random.randint(2, 4))

    logger.error("❌ [NAV] All retries failed for URL: %s", url)
    return False


# ---------------- LOAD ACTIVITY PAGE (WITH FALLBACK) ---------------- #

def load_activity_page(page: Page, profile_url):
    urls = [
        profile_url.rstrip("/") + "/recent-activity/shares/",
        profile_url.rstrip("/") + "/recent-activity/all/"
    ]

    for url in urls:
        logger.info("🔁 [TRY] Attempting activity URL: %s", url)

        if safe_goto(page, url):

            # check login
            if "login" in page.url:
                logger.warning("❌ [AUTH] Session expired")
                return False

            try:
                page.wait_for_selector("div[data-urn*='activity']", timeout=8000)
                logger.info("✅ [LOAD] Posts found on: %s", url)
                return True
            except:
                logger.warning("⚠️ [LOAD] No posts on: %s", url)
                continue

    logger.error("❌ [LOAD] Failed to load any activity page")
    return False


# ---------------- EXTRACT MOST RECENT POST ---------------- #

def extract_recent_posts(page: Page, profile_url, max_posts=1):
    posts = []

    try:
        logger.info("🚀 [SCRAPER] Start extracting posts for: %s", profile_url)

        # 🔥 LOAD PAGE WITH FALLBACK
        if not load_activity_page(page, profile_url):
            update_behavior("scrape", False)
            return []

        # 🔥 HUMAN THINK TIME
        human_behavior("scrape")

        # 🔥 SCROLL
        scroll_times = random.randint(4, 6)
        logger.info("🔄 [SCROLL] Planned scrolls: %d", scroll_times)

        for i in range(scroll_times):
            scroll_value = random.randint(1500, 3500)

            logger.info("🔄 [SCROLL] Step %d → %d px", i + 1, scroll_value)

            page.mouse.wheel(0, scroll_value)
            human_behavior("scroll")

        # 🔥 WAIT FOR POSTS
        try:
            page.wait_for_selector("div[data-urn*='activity']", timeout=15000)
        except Exception as e:
            logger.warning("⚠️ [WAIT] No posts detected: %s", e)
            update_behavior("scrape", False)
            return []

        elements = page.locator("div[data-urn*='activity']")
        count = elements.count()

        logger.info("🔗 [DATA] Post containers found: %d", count)

        if count == 0:
            update_behavior("scrape", False)
            return []

        # 🔥 MOST RECENT POST ONLY
        post = elements.nth(0)

        if not post.is_visible():
            logger.warning("⚠️ [VISIBILITY] First post not visible")
            update_behavior("scrape", False)
            return []

        # 🔥 PRIMARY METHOD → URN
        urn = post.get_attribute("data-urn")
        logger.info("🔍 [DEBUG] URN: %s", urn)

        if urn and "activity:" in urn:
            activity_id = urn.split(":")[-1]

            post_url = f"https://www.linkedin.com/feed/update/urn:li:activity:{activity_id}"

            logger.info("✅ [SUCCESS] Post URL: %s", post_url)

            posts.append(post_url)
            update_behavior("scrape", True)

        else:
            # 🔥 FALLBACK METHOD
            logger.warning("⚠️ [FALLBACK] Using anchor extraction")

            link = post.locator("a[href*='/feed/update/']").first

            if link.count() > 0:
                url = link.get_attribute("href")

                if url:
                    clean = url.split("?")[0].strip().rstrip("/")

                    logger.info("✅ [SUCCESS] Fallback URL: %s", clean)

                    posts.append(clean)
                    update_behavior("scrape", True)
                else:
                    logger.error("❌ [FAIL] Empty href")
                    update_behavior("scrape", False)

            else:
                logger.error("❌ [FAIL] No anchor found")
                update_behavior("scrape", False)

    except Exception as e:
        logger.error("🔥 [SCRAPER ERROR] %s", e)
        update_behavior("scrape", False)

    logger.info("🎯 [FINAL] Extracted posts count: %d", len(posts))
    return posts


# ---------------- SCRAPE ENTRY ---------------- #

def scrape_posts_for_lead(page: Page, lead):
    try:
        logger.info("🚀 [START] Lead: %s", lead.linkedin_url)

        posts = extract_recent_posts(page, lead.linkedin_url, max_posts=1)

        if posts:
            logger.info("🎉 [DONE] Post extracted: %s", posts[0])
        else:
            logger.warning("⚠️ [DONE] No post extracted")

        return posts

    except Exception as e:
        logger.error("🔥 [SCRAPE ERROR] %s", e)
        update_behavior("scrape", False)
        return []