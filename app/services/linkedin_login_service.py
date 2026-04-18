import json
import logging
from playwright.sync_api import sync_playwright
from app.db.session import SessionLocal
from app.services.session_service import save_session
from app.models.linkedIn_account import LinkedInAccount
from app.models.session import Session

logger = logging.getLogger(__name__)


def login_and_save_session(user_id: int, account_id: int):

    db = SessionLocal()

    try:
        # 🔥 GET ACCOUNT
        account = db.query(LinkedInAccount).filter(
            LinkedInAccount.id == account_id
        ).first()

        if not account:
            logger.error("❌ Account not found")
            return {"error": "account_not_found"}

        # ✅ DEFINE USER AGENT (FIXED)
        USER_AGENT = (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        )

        with sync_playwright() as p:

            # ✅ OPTIONAL PROXY (SAFE)
            launch_options = {
                "headless": False,
                "args": [
                    "--start-maximized",
                    "--disable-blink-features=AutomationControlled"
                ]
            }

            if account.proxy:
                launch_options["proxy"] = {"server": account.proxy}
                logger.info(f"🌐 Using proxy: {account.proxy}")
            else:
                logger.info("🌐 No proxy used")

            browser = p.chromium.launch(**launch_options)

            context = browser.new_context(
                viewport=None,
                user_agent=USER_AGENT
            )

            page = context.new_page()

            logger.info("🌐 Opening LinkedIn login page...")
            page.goto("https://www.linkedin.com/login")

            logger.info("👉 Please login manually in the opened browser...")

            # 🔥 AUTO LOGIN DETECTION (5 min)
            logged_in = False

            for _ in range(300):

                try:
                    current_url = page.url

                    if (
                        "/feed" in current_url or
                        page.locator("input[placeholder='Search']").count() > 0 or
                        page.locator("img[alt*='profile']").count() > 0
                    ):
                        logged_in = True
                        logger.info("✅ Login detected automatically")
                        break

                except Exception:
                    pass

                page.wait_for_timeout(1000)

            if not logged_in:
                logger.error("❌ Login not completed in time")
                browser.close()
                return {"error": "login_timeout"}

            # 🔥 VALIDATE SESSION
            logger.info("🔍 Validating session...")
            page.goto("https://www.linkedin.com/feed")

            if "login" in page.url:
                logger.error("❌ Session invalid after login")
                browser.close()
                return {"error": "login_failed"}

            logger.info("✅ Session is valid")

            # 🔥 WAIT FOR COOKIES
            page.wait_for_timeout(5000)

            # 🔥 SAVE SESSION
            session_dict = context.storage_state()
            session_json_str = json.dumps(session_dict)

            save_session(
                db,
                user_id=user_id,
                account_id=account_id,
                session_json=session_json_str
            )

            # 🔥 UPDATE SESSION RECORD
            session = db.query(Session).filter(
                Session.account_id == account_id
            ).first()

            if session:
                session.status = "active"
                session.user_agent = USER_AGENT   # ✅ FIXED
                session.ip_address = account.proxy
                db.commit()

            logger.info(f"✅ Session saved successfully | account={account_id}")

            browser.close()

    except Exception as e:
        logger.error(f"🔥 Login error: {e}")
        db.rollback()
        return {"error": "login_failed"}

    finally:
        db.close()

    return {"message": "login_success"}