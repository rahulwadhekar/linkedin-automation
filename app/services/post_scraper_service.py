from playwright.sync_api import Page
import logging
import random
import time

from app.core.human_behavior import human_behavior, update_behavior

logger = logging.getLogger(__name__)

MAX_POSTS_PER_PROFILE = 2


# ---------------- SAFE NAVIGATION ---------------- #

def safe_goto(page: Page, url, retries=3):
    for attempt in range(retries):
        try:
            logger.info(f"🌐 Opening: {url} | Attempt {attempt+1}")

            page.goto(
                url,
                wait_until="domcontentloaded",
                timeout=45000
            )

            update_behavior("scrape", True)
            return True

        except Exception as e:
            logger.warning(f"⚠️ Attempt {attempt+1} failed: {e}")
            update_behavior("scrape", False)

            human_behavior("scroll")
            time.sleep(random.randint(2, 4))

    logger.error(f"❌ All retries failed for: {url}")
    return False


# ---------------- LOAD ACTIVITY PAGE ---------------- #

def load_activity_page(page: Page, profile_url):
    urls = [
        profile_url.rstrip("/") + "/recent-activity/shares/",
        profile_url.rstrip("/") + "/recent-activity/all/"
    ]

    for url in urls:
        if safe_goto(page, url):

            # 🔥 SESSION CHECK
            if "login" in page.url or "checkpoint" in page.url:
                return {"error": "session_expired"}

            try:
                page.wait_for_selector("div[data-urn*='activity']", timeout=8000)
                return True
            except:
                continue

    return False


# ---------------- EXTRACT POSTS ---------------- #

def extract_recent_posts(page: Page, profile_url, max_posts=1):

    posts = []

    try:
        result = load_activity_page(page, profile_url)

        # 🔥 SESSION EXPIRED HANDLING
        if isinstance(result, dict):
            return result

        if not result:
            return []

        human_behavior("scrape")

        # 🔥 SCROLL
        for _ in range(random.randint(3, 5)):
            page.mouse.wheel(0, random.randint(1500, 3000))
            human_behavior("scroll")

        # 🔥 SMALL DELAY (ANTI-DETECTION)
        time.sleep(random.randint(2, 5))

        try:
            page.wait_for_selector("div[data-urn*='activity']", timeout=10000)
        except:
            return []

        elements = page.locator("div[data-urn*='activity']")

        count = elements.count()

        if count == 0:
            return []

        # 🔥 MULTIPLE POSTS EXTRACTION
        for i in range(min(max_posts, count)):

            try:
                post = elements.nth(i)

                urn = post.get_attribute("data-urn")

                if urn and "activity:" in urn:
                    activity_id = urn.split(":")[-1]

                    post_url = f"https://www.linkedin.com/feed/update/urn:li:activity:{activity_id}"
                    posts.append(post_url)

                else:
                    # 🔥 FALLBACK
                    link = post.locator("a[href*='/feed/update/']").first

                    if link.count() > 0:
                        url = link.get_attribute("href")

                        if url:
                            clean_url = url.split("?")[0].strip().rstrip("/")
                            posts.append(clean_url)

            except Exception as e:
                logger.warning(f"⚠️ Error extracting post {i}: {e}")
                continue

        update_behavior("scrape", True)

    except Exception as e:
        logger.error(f"🔥 Scraper error: {e}")
        update_behavior("scrape", False)

    return posts


# ---------------- MAIN ENTRY ---------------- #

def scrape_posts_for_lead(page: Page, lead):

    try:
        result = extract_recent_posts(
            page,
            lead.linkedin_url,
            max_posts=MAX_POSTS_PER_PROFILE
        )

        # 🔥 SESSION EXPIRED PASS THROUGH
        if isinstance(result, dict):
            return result

        return result or []

    except Exception as e:
        logger.error(f"🔥 Error: {e}")
        return []