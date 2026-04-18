import time
import logging
from sqlalchemy.orm import Session

from app.core.behavior_engine.delay_engine import get_delay
from app.core.behavior_engine.action_flow import get_flow
from app.core.behavior_engine.risk_controller import can_execute, update_risk
from app.core.behavior_engine.learning_engine import update_stats
from app.core.behavior_engine.profile_manager import get_profile
from app.core.behavior_engine.scheduler import is_active_time
from app.core.behavior_engine.typing_simulator import type_like_human
from app.core.behavior_engine.mouse_simulator import move_mouse_like_human
from app.models.behavior.action_log import ActionLog
from app.core.behavior_engine.summary_updater import update_summary

logger = logging.getLogger(__name__)
MAX_RETRY = 2


class BehaviorEngine:

    def __init__(self, db: Session, user_id: int, account_id: int):
        self.db = db
        self.user_id = user_id
        self.account_id = account_id
        self.profile = get_profile(db, user_id, account_id)

        self.last_action = None
        self.session_actions = 0

    def execute(self, action: str, page=None, data=None) -> bool:

        if self.session_actions > 30:
            logger.info("🛑 Session limit reached")
            return False

        if not is_active_time(self.profile):
            return False

        if not can_execute(self.db, self.user_id, self.account_id, action):
            return False

        flow = get_flow(action, self.profile, self.last_action)

        logs_batch = []

        for step in flow:

            delay = get_delay(
                self.db,
                self.user_id,
                self.account_id,
                step,
                self.profile
            )
            time.sleep(delay)

            if page:
                move_mouse_like_human(
                    page,
                    selector=data.get("selector") if data else None,
                    profile=self.profile
                )

            success = False  # ✅ FIX

            # 🔥 RETRY LOOP (CLEAN)
            for attempt in range(MAX_RETRY):

                try:
                    if step == "scroll" and page:
                        page.mouse.wheel(0, 1500)

                    elif step == "view":
                        time.sleep(2)

                    elif step == "type" and page and data:
                        type_like_human(
                            page,
                            data.get("selector"),
                            data.get("text"),
                            self.profile
                        )

                    elif step == "click" and page and data:
                        page.click(data.get("selector"))

                    elif step == "connect" and page and data:
                        page.click(data.get("connect_selector"))

                    elif step == "send" and page and data:
                        page.click(data.get("send_selector"))

                    elif step == "exit":
                        success = True
                        break

                    # ✅ if no exception → success
                    success = True
                    break

                except Exception as e:
                    logger.error(f"Retry {attempt+1} failed for {step}: {e}")
                    time.sleep(1)

            if not success:
                logger.error(f"❌ Step permanently failed: {step}")

            # 🔥 LOG
            logs_batch.append(ActionLog(
                user_id=self.user_id,
                account_id=self.account_id,
                action=step,
                status="success" if success else "fail"
            ))

            # 🔥 LEARNING
            update_stats(
                self.db,
                self.user_id,
                self.account_id,
                step,
                success
            )

            # 🔥 SUMMARY
            update_summary(
                self.db,
                self.user_id,
                self.account_id,
                step
            )

            # 🔥 RISK
            risk_score = update_risk(
                self.db,
                self.user_id,
                self.account_id,
                step,
                success
            )

            if risk_score >= 70:
                logger.warning("🔥 High risk → cooldown")
                break

            self.last_action = step
            self.session_actions += 1

        # 🔥 SINGLE COMMIT
        if logs_batch:
            self.db.add_all(logs_batch)
            self.db.commit()

        return True