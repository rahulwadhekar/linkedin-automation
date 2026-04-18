import random
from sqlalchemy.orm import Session
from app.models.behavior.behavior_profile import BehaviorProfile
import time


PROFILE_CACHE = {}
CACHE_TTL = 300  

# =============================
# 🔥 DEFAULT PROFILE GENERATOR
# =============================
def generate_profile():
    return {
        "speed": round(random.uniform(0.7, 1.3), 2),
        "activity_level": random.choice(["low", "medium", "high"]),
        "break_probability": round(random.uniform(0.1, 0.3), 2),

        # 🔥 limits
        "max_connect_per_week": random.randint(10, 20),
        "max_dm_per_day": random.randint(5, 15),
        "max_react_per_day": random.randint(10, 25),

        # 🔥 human traits
        "hesitation": round(random.uniform(0.2, 0.6), 2),
        "scroll_depth": random.choice(["low", "medium", "high"]),
    }


# =============================
# 🔥 GET PROFILE (MAIN)
# =============================
def get_profile(db: Session, user_id: int, account_id: int):

    key = f"{user_id}:{account_id}"

    if key in PROFILE_CACHE:
       profile,ts =PROFILE_CACHE[key]

       if time.time() - ts <CACHE_TTL:
           return profile
    
       

    profile = db.query(BehaviorProfile).filter_by(
        user_id=user_id,
        account_id=account_id
    ).first()

    # 🔥 If not exists → create new
    if not profile:
        data = generate_profile()

        profile = BehaviorProfile(
            user_id=user_id,
            account_id=account_id,
            speed=data["speed"],
            activity_level=data["activity_level"],
            break_probability=data["break_probability"],
            max_connect_per_week=data["max_connect_per_week"],
            max_dm_per_day=data["max_dm_per_day"],
            max_react_per_day=data["max_react_per_day"],
        )

        db.add(profile)
        db.commit()
        db.refresh(profile)

        PROFILE_CACHE[key] = profile

    result = {
           "speed": profile.speed,
           "activity_level": profile.activity_level,
           "break_probability": profile.break_probability,
           "max_connect_per_week": profile.max_connect_per_week,
           "max_dm_per_day": profile.max_dm_per_day,
           "max_react_per_day": profile.max_react_per_day,
           "hesitation": random.uniform(0.2, 0.6),
           "scroll_depth": random.choice(["low", "medium", "high"]),
         }
    PROFILE_CACHE[key] = (result, time.time())

    return result


# =============================
# 🔥 UPDATE PROFILE (LEARNING)
# =============================
def update_profile_based_on_behavior(
    db: Session,
    user_id: int,
    account_id: int,
    success_rate: float
):

    profile = db.query(BehaviorProfile).filter_by(
        user_id=user_id,
        account_id=account_id
    ).first()

    if not profile:
        return

    # 🔥 If failures high → slow down
    if success_rate < 0.7:
        profile.speed = min(profile.speed * 1.2, 2.0)
        profile.break_probability = min(profile.break_probability + 0.05, 0.5)

    # 🔥 If very successful → slightly faster
    elif success_rate > 0.9:
        profile.speed = max(profile.speed * 0.9, 0.5)

    db.commit()


# =============================
# 🔥 GET ACTIVITY MULTIPLIER
# =============================
def get_activity_multiplier(activity_level: str):

    mapping = {
        "low": 0.7,
        "medium": 1.0,
        "high": 1.3
    }

    return mapping.get(activity_level, 1.0)