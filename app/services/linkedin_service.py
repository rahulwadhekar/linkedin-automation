from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError
import time
import random
import logging

from app.core.behavior_engine.engine import BehaviorEngine

logger = logging.getLogger(__name__)


# ---------------- HELPERS ---------------- #

def safe_goto(page, url, engine, retries=3):
    for attempt in range(retries):
        try:
            logger.info(f"🌐 Navigating: {url} | Attempt {attempt+1}")
            page.goto(url, wait_until="domcontentloaded", timeout=60000)

            # ✅ Behavior simulation
            engine.execute("click", page=page)

            return True

        except Exception as e:
            logger.warning(f"⚠️ Navigation failed: {e}")

            engine.execute("scroll", page=page)
            time.sleep(random.uniform(2, 5))

    return False


def force_scroll(page, engine):
    logger.info("🔄 Scrolling page...")
    for _ in range(random.randint(5, 10)):
        page.mouse.wheel(0, random.randint(1500, 3000))
        engine.execute("scroll", page=page)


def wait_for_results(page):
    try:
        page.wait_for_selector("div.entity-result", timeout=30000)
        logger.info("✅ Results loaded (primary)")
        return True
    except:
        logger.warning("⚠️ Primary selector failed, trying fallback")

        try:
            page.wait_for_selector("a[href*='/in/']", timeout=30000)
            logger.info("✅ Results loaded (fallback)")
            return True
        except:
            logger.error("❌ No results found")
            page.screenshot(path="debug.png")
            return False


def extract_profiles(page):
    try:
        links = page.eval_on_selector_all(
            "div.entity-result a.app-aware-link",
            "els => els.map(e => e.href)"
        )

        if not links:
            logger.warning("⚠️ Using fallback selector")
            links = page.eval_on_selector_all(
                "a[href*='/in/']",
                "els => els.map(e => e.href)"
            )

        logger.info(f"🔗 Raw links: {len(links)}")
        return links

    except Exception as e:
        logger.error(f"❌ Extract error: {e}")
        return []


# ---------------- MAIN FUNCTION ---------------- #

def fetch_linkedin_profiles(filter_url, session_json, account, session, db, user_id, max_limit=50):

    profiles = set()
    MAX_PROFILES = min(50, max_limit)

    # 🔥 INIT BEHAVIOR ENGINE
    engine = BehaviorEngine(db, user_id, account.id)

    try:
        with sync_playwright() as p:

            logger.info("🚀 Launching browser...")

            browser = p.chromium.launch(
                headless=True,
                proxy={"server": account.proxy} if account.proxy else None,
                args=[
                    "--disable-blink-features=AutomationControlled",
                    "--start-maximized"
                ]
            )

            context = browser.new_context(
                storage_state=session_json,
                user_agent=session.user_agent if hasattr(session, "user_agent") else None,
                viewport={"width": 1920, "height": 1080}
            )

            page = context.new_page()
            page.set_default_navigation_timeout(60000)

            # ---------------- LOGIN CHECK ---------------- #

            if not safe_goto(page, "https://www.linkedin.com/feed/", engine):
                logger.error("❌ Feed load failed")
                return []

            if "login" in page.url or "checkpoint" in page.url:
                logger.error("❌ Session expired")
                return {"error": "session_expired"}

            logger.info("✅ Session valid")

            # ---------------- OPEN SEARCH ---------------- #

            if not safe_goto(page, filter_url, engine):
                logger.error("❌ Search page failed")
                return []

            # ---------------- SCRAPING ---------------- #

            max_pages = random.randint(3, 6)

            for page_num in range(1, max_pages + 1):

                if len(profiles) >= MAX_PROFILES:
                    logger.info("🛑 Max profile limit reached")
                    break

                logger.info(f"\n📄 ===== PAGE {page_num} =====")

                try:
                    force_scroll(page, engine)

                    if not wait_for_results(page):
                        break

                except PlaywrightTimeoutError:
                    logger.error("❌ Timeout loading results")
                    break

                links = extract_profiles(page)

                page_added = 0

                for link in links:
                    try:
                        if link and "linkedin.com/in/" in link:

                            clean = link.split("?")[0].strip().rstrip("/")

                            if clean not in profiles:
                                profiles.add(clean)
                                page_added += 1

                        if len(profiles) >= MAX_PROFILES:
                            break

                    except:
                        continue

                logger.info(f"✨ Added: {page_added}")
                logger.info(f"📊 Total: {len(profiles)}")

                if page_added == 0:
                    logger.warning("⚠️ No new profiles, stopping")
                    break

                # 🔥 HUMAN DELAY VIA ENGINE
                engine.execute("scrape", page=page)

                # ---------------- PAGINATION ---------------- #

                try:
                    next_btn = page.locator("button.artdeco-pagination__button--next").first

                    if next_btn.is_visible() and next_btn.is_enabled():
                        logger.info("➡️ Next page")

                        engine.execute(
                            "click",
                            page=page,
                            data={"selector": "button.artdeco-pagination__button--next"}
                        )

                    else:
                        logger.info("❌ No more pages")
                        break

                except Exception as e:
                    logger.error(f"⚠️ Pagination error: {e}")
                    break

            context.close()
            browser.close()

    except Exception as e:
        logger.critical(f"🔥 Fatal error: {e}")
        return []

    logger.info(f"\n🎉 FINAL PROFILES: {len(profiles)}")

    return list(profiles)