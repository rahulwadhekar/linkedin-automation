from datetime import datetime
import random


# =============================
# 🔥 CHECK ACTIVE TIME
# =============================
def is_active_time(profile):

    now = datetime.now()
    hour = now.hour
    weekday = now.weekday()  # 0 = Monday, 6 = Sunday

    activity_level = profile.get("activity_level", "medium")

    # =============================
    # 🔥 BASE ACTIVE HOURS (HUMAN)
    # =============================
    if activity_level == "low":
        start, end = 10, 16

    elif activity_level == "high":
        start, end = 8, 22

    else:  # medium
        start, end = 9, 18

    # =============================
    # 🔥 WEEKEND BEHAVIOR
    # =============================
    if weekday >= 5:  # Saturday/Sunday

        # low activity users mostly inactive
        if activity_level == "low":
            return random.random() < 0.2

        # medium users less active
        if activity_level == "medium":
            return random.random() < 0.5

        # high users still active
        if activity_level == "high":
            return random.random() < 0.7

    # =============================
    # 🔥 WORKING HOURS CHECK
    # =============================
    if start <= hour <= end:

        # 🔥 Random inactivity (human breaks)
        if random.random() < 0.1:
            return False

        return True

    # =============================
    # 🔥 OUTSIDE HOURS (RARE ACTIVITY)
    # =============================
    if random.random() < 0.1:
        return True

    return False