import random
import time


# =============================
# 🔥 HUMAN TYPING FUNCTION
# =============================
def type_like_human(page, selector, text, profile=None):

    if not selector or not text:  # ✅ FIX
        return

    # 🔥 speed based on profile
    base_delay = random.randint(50, 150)
    if profile:
        speed = profile.get("speed", 1.0)
        base_delay = int(base_delay * speed)

    for i, char in enumerate(text):

        # =============================
        # 🔥 TYPE CHARACTER
        # =============================
        page.type(selector, char, delay=base_delay)

        # =============================
        # 🔥 RANDOM MICRO PAUSE
        # =============================
        if random.random() < 0.1:
            time.sleep(random.uniform(0.2, 0.8))

        # =============================
        # 🔥 WORD PAUSE (thinking)
        # =============================
        if char == " " and random.random() < 0.3:
            time.sleep(random.uniform(0.5, 1.5))

        # =============================
        # 🔥 TYPO SIMULATION
        # =============================
        if random.random() < 0.05:

            wrong_char = random.choice("abcdefghijklmnopqrstuvwxyz")

            # type wrong character
            page.type(selector, wrong_char, delay=base_delay)

            time.sleep(random.uniform(0.2, 0.6))

            # backspace correction
            page.keyboard.press("Backspace")

            time.sleep(random.uniform(0.1, 0.3))

        # =============================
        # 🔥 SENTENCE THINKING PAUSE
        # =============================
        if char in [".", "!", "?"]:
            time.sleep(random.uniform(0.8, 2.5))

    # =============================
    # 🔥 FINAL THINKING BEFORE SEND
    # =============================
    time.sleep(random.uniform(0.5, 2))


# =============================
# 🔥 CLEAR & TYPE (SAFE)
# =============================
def clear_and_type(page, selector, text, profile=None):

    page.click(selector)

    # select all and delete
    page.keyboard.press("Control+A")
    page.keyboard.press("Backspace")

    time.sleep(random.uniform(0.3, 1))

    type_like_human(page, selector, text, profile)