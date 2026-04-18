from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError
import time
import random
import logging
from app.core.human_behavior import human_behavior, update_behavior

# ---------------- CONFIG ---------------- #


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)

# ---------------- HELPERS ---------------- #

def safe_goto(page, url, retries=3):
    for attempt in range(retries):
        try:
            logging.info(f"🌐 Navigating to: {url} (Attempt {attempt+1})")
            page.goto(url, wait_until="domcontentloaded", timeout=60000)
            update_behavior("click", True)
            human_behavior("click")
            return True
        except Exception as e:
            logging.warning(f"⚠️ Navigation failed: {e}")
            update_behavior("click", False)
            human_behavior("scroll")
    return False


def force_scroll(page):
    logging.info("🔄 Forcing scroll to load results...")
    for _ in range(random.randint(5, 10)):
        page.mouse.wheel(0, 2000)
        human_behavior("scroll")


def wait_for_results(page):
    try:
        page.wait_for_selector("div.entity-result", timeout=30000)
        logging.info("✅ Results loaded (primary)")
        return True
    except:
        logging.warning("⚠️ Primary selector failed, trying fallback")

        try:
            page.wait_for_selector("a[href*='/in/']", timeout=30000)
            logging.info("✅ Results loaded (fallback)")
            return True
        except:
            logging.error("❌ No results found")
            page.screenshot(path="debug.png")
            update_behavior("scrape", False)
            return False


def extract_profiles(page):
    try:
        links = page.eval_on_selector_all(
            "div.entity-result a.app-aware-link",
            "els => els.map(e => e.href)"
        )

        if not links:
            logging.warning("⚠️ Using fallback selector")
            links = page.eval_on_selector_all(
                "a[href*='/in/']",
                "els => els.map(e => e.href)"
            )

        logging.info(f"🔗 Raw links found: {len(links)}")
        update_behavior("scrape", True)
        return links

    except Exception as e:
        logging.error(f"❌ Error extracting links: {e}")
        update_behavior("scrape", False)
        return []


# ---------------- MAIN FUNCTION ---------------- #

def fetch_linkedin_profiles(filter_url, session_json, account, session, max_limit=50):
    profiles = set()
    MAX_PROFILES = min(50, max_limit)

    try:
        with sync_playwright() as p:

            logging.info("🚀 Launching browser...")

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

            # 🔥 Check login
            if not safe_goto(page, "https://www.linkedin.com/feed/"):
                return []

            if "login" in page.url or "checkpoint" in page.url:
                logging.error("❌ Session expired")
                return {"error": "session_expired"}

            logging.info("✅ Logged in via session")
            human_behavior("scroll")

            # 🔥 Open search page
            if not safe_goto(page, filter_url):
                logging.error("❌ Failed to open search page")
                return []

            human_behavior("scroll")

            # ---------------- SCRAPING ---------------- #

            max_pages = random.randint(3, 6)

            for page_num in range(1, max_pages + 1):

                # 🔥 HARD LIMIT CHECK
                if len(profiles) >= MAX_PROFILES:
                    logging.info("🛑 Safe profile limit reached")
                    break

                logging.info(f"\n📄 ===== PAGE {page_num} =====")

                try:
                    force_scroll(page)

                    if not wait_for_results(page):
                        break

                except PlaywrightTimeoutError:
                    logging.error("❌ Timeout while loading results")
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

                        # 🔥 STOP IF LIMIT REACHED
                        if len(profiles) >= MAX_PROFILES:
                            break

                    except:
                        continue

                logging.info(f"✨ Added this page: {page_added}")
                logging.info(f"📊 Total profiles: {len(profiles)}")

                # 🔥 STOP if no new data
                if page_added == 0:
                    logging.warning("⚠️ No new profiles found, stopping early")
                    break

                # 🔥 HUMAN DELAY
                time.sleep(random.randint(5, 15))

                # ---------------- PAGINATION ---------------- #

                try:
                    next_btn = page.locator(
                        "button.artdeco-pagination__button--next"
                    ).first

                    if next_btn.is_visible() and next_btn.is_enabled():
                        logging.info("➡️ Moving to next page")

                        if random.random() < 0.7:
                            human_behavior("scroll")
                        else:
                            human_behavior("click")

                        next_btn.click()
                        update_behavior("click", True)
                        human_behavior("click")

                    else:
                        logging.info("❌ No more pages")
                        break

                except Exception as e:
                    logging.error(f"⚠️ Pagination error: {e}")
                    update_behavior("click", False)
                    break

            context.close()
            browser.close()

    except Exception as e:
        logging.critical(f"🔥 Fatal error: {e}")
        return []

    logging.info(f"\n🎉 FINAL TOTAL PROFILES: {len(profiles)}")

    return list(profiles)