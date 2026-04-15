from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError
import time
import random
import logging
from app.core.human_behavior import human_behavior,update_behavior

# ---------------- LOGGING CONFIG ---------------- #

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)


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
    """Force LinkedIn lazy loading"""
    logging.info("🔄 Forcing scroll to load results...")
    for _ in range(random.randint(5, 10)):
        page.mouse.wheel(0, 2000)
        human_behavior("scroll")   # ✅ instead of time.sleep(1)


def wait_for_results(page):
    """Robust wait with fallback"""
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
            logging.error("📸 Screenshot saved: debug.png")
            update_behavior("scrape", False)
            return False


def extract_profiles(page):
    """Extract profile links safely"""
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


def fetch_linkedin_profiles(filter_url, profile_path):

    profiles = set()

    try:
        with sync_playwright() as p:

            logging.info("🚀 Launching browser...")

            browser = p.chromium.launch_persistent_context(
                user_data_dir=profile_path,
                headless=False,
                args=[
                    "--disable-blink-features=AutomationControlled",
                    "--start-maximized"
                ],
                viewport={"width": 1920, "height": 1080}
            )

            page = browser.new_page()
            page.set_default_navigation_timeout(60000)

            # ---------------- LOGIN ---------------- #

            logging.info("🌐 Opening LinkedIn feed...")
            if not safe_goto(page, "https://www.linkedin.com/feed/"):
                return []

            if "login" in page.url or "checkpoint" in page.url:
                logging.warning("❌ Login required")
                input("👉 Login manually then press ENTER...")
                human_behavior("scroll")  # wait after login
                update_behavior("click", True)  # Assume login success for now

                try:
                    page.wait_for_url("https://www.linkedin.com/*", timeout=60000)
                    human_behavior("click")
                except PlaywrightTimeoutError:
                    logging.error("❌ Login timeout")
                    update_behavior("click", False)
                    return []

            logging.info("✅ Logged in successfully")
            human_behavior("scroll")

            # ---------------- SEARCH PAGE ---------------- #

            if not safe_goto(page, filter_url):
                logging.error("❌ Failed to open search page")
                return []
            human_behavior("scroll")   # ✅ ADD HERE

            # ---------------- SCRAPING ---------------- #
            max_pages = random.randint(3, 6)


            for page_num in range(1, max_pages+1):

                logging.info(f"\n📄 ===== PAGE {page_num} =====")

                try:
                    # Scroll for lazy load
                    force_scroll(page)

                    # Wait results
                    if not wait_for_results(page):
                        human_behavior("scroll")
                        break
                    
                    human_behavior("scroll")


                except PlaywrightTimeoutError:
                    logging.error("❌ Timeout while loading results")
                    break

                # Extract
                human_behavior("scroll")
                links = extract_profiles(page)
                human_behavior("scrape")

                page_added = 0

                for link in links:
                    try:
                        if link and "linkedin.com/in/" in link:
                            clean = link.split("?")[0].strip()

                            if clean.endswith("/"):
                                clean = clean[:-1]

                            if clean not in profiles:
                                profiles.add(clean)
                                page_added += 1
                    except:
                        continue

                logging.info(f"✨ Added this page: {page_added}")
                logging.info(f"📊 Total profiles: {len(profiles)}")

                # ---------------- PAGINATION ---------------- #
                r = random.random()

                if r < 0.03:
                    logging.info("🛑 Long session break...")
                    time.sleep(random.randint(243, 721))
                    human_behavior("scroll")

                elif r < 0.15:
                    logging.info("☕ Taking short break...")
                    time.sleep(random.randint(45, 150))
                    human_behavior("scroll")

                try:
                    next_btn = page.locator(
                        "button.artdeco-pagination__button--next"
                    ).first

                    if next_btn.is_visible() and next_btn.is_enabled():
                        logging.info("➡️ Moving to next page")

                        if random.random() < 0.7:
                           human_behavior("scroll")
                        else:
                           human_behavior("click")   # user thinking before clicking

                        next_btn.click()
                        update_behavior("click", True)
                        human_behavior("click")   # ✅ BEST PLACE

                    else:
                        logging.info("❌ No more pages")
                        break

                except Exception as e:
                    logging.error(f"⚠️ Pagination error: {e}")
                    update_behavior("click", False)
                    break

            browser.close()

    except Exception as e:
        logging.critical(f"🔥 Fatal error: {e}")
        return []

    logging.info(f"\n🎉 FINAL TOTAL PROFILES: {len(profiles)}")

    return list(profiles)

