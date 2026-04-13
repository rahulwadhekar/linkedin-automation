import time
import random
from datetime import datetime
from app.core.behavior_memory import behavior_stats
BEHAVIOR_MODE = "fast"


# 🔹 Action-based delay profiles (expanded ranges)
ACTION_PROFILES = {
    "connect": (10, 25),   # was 18–60
    "message": (15, 40),
    "email": (5, 15),
    "scroll": (0.5, 3),
    "click": (0.3, 1.5),
    "scrape": (2, 8),
}

def adaptive_delay(action_type):
    stats = behavior_stats[action_type]

    success = stats["success"]
    fail = stats["fail"]

    base_min, base_max = ACTION_PROFILES.get(action_type, (2, 5))

    # 🔥 If failures increase → slow down
    if fail > success:
        multiplier = random.uniform(1.5, 2.5)

    # 🔥 If success high → speed up slightly
    elif success > 5 and fail == 0:
        multiplier = random.uniform(0.7, 1.2)

    else:
        multiplier = random.uniform(1.0, 1.8)

    delay = random.uniform(base_min, base_max) * multiplier

    return delay





def human_delay(action_type="default"):
    delay = adaptive_delay(action_type)

    print(f"⏳ [{action_type}] Sleeping {round(delay, 2)} sec")
    time.sleep(delay)


def simulate_typing(text="Hello"):
    """
    Human typing with mistakes + pauses
    """
    for char in text:
        print(char, end="", flush=True)

        # Random typing speed
        time.sleep(random.uniform(0.03, 0.25))

        # 🔥 Occasional pause while typing
        if random.random() < 0.1:
            pause = random.uniform(0.3, 1.2)
            time.sleep(pause)

    # 🔥 Thinking after typing
    time.sleep(random.uniform(0.5, 2))
    print()


def random_micro_pause():
    if BEHAVIOR_MODE == "fast":
        probability = 0.1
        delay_range = (0.5, 2)
    else:
        probability = random.uniform(0.2, 0.5)
        delay_range = (1, 8)

    if random.random() < probability:
        delay = random.uniform(*delay_range)
        time.sleep(delay)

def session_break():
    r = random.random()

    if BEHAVIOR_MODE == "fast":
        # 🔥 VERY SHORT BREAKS
        if r < 0.02:
            delay = random.randint(10, 30)
            print(f"⚡ Short break {delay}s")
            time.sleep(delay)

    else:  # SAFE MODE
        if r < 0.03:
            delay = random.randint(300, 900)
            print(f"🛑 Long break {delay}s")
            time.sleep(delay)

        elif r < 0.12:
            delay = random.randint(60, 240)
            print(f"☕ Medium break {delay}s")
            time.sleep(delay)


def jitter_mouse_behavior():
    """
    Thinking + hesitation + randomness
    """
    if random.random() < random.uniform(0.3, 0.6):
        delay = random.uniform(0.5, 4)
        print(f"🖱️ Hesitation {round(delay,2)} sec")
        time.sleep(delay)


def time_based_behavior():
    """
    Adjust behavior based on time of day
    """
    hour = datetime.now().hour

    # Night → slower
    if 0 <= hour <= 6:
        time.sleep(random.uniform(5, 15))

    # Morning → medium
    elif 7 <= hour <= 12:
        time.sleep(random.uniform(1, 5))

    # Evening → active but random
    else:
        time.sleep(random.uniform(2, 8))


def human_behavior(action_type="default"):
    global BEHAVIOR_MODE

    # 🔥 AUTO MODE SWITCH
    if action_type in ["connect", "message", "email"] or is_risky(action_type):
      BEHAVIOR_MODE = "safe"
    else:
      BEHAVIOR_MODE = "fast"

    # 🔹 Time-based slowdown
    if random.random() < 0.2:
        time_based_behavior()

    # 🔹 Pre-action hesitation
    jitter_mouse_behavior()

    # 🔹 Main delay
    human_delay(action_type)

    # 🔹 Micro pause
    random_micro_pause()

    # 🔹 Session break
    session_break()



def update_behavior(action_type, success=True):
    if success:
        behavior_stats[action_type]["success"] += 1
    else:
        behavior_stats[action_type]["fail"] += 1


def is_risky(action_type):
    stats = behavior_stats[action_type]

    success = stats["success"]
    fail = stats["fail"]

    # 🔥 If failures high → risky
    if fail >= 3:
        return True

    # 🔥 If failure rate > success
    if fail > success:
        return True

    return False        


    