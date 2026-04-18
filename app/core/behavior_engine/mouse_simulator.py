import random
import time


# =============================
# 🔥 CURVED MOUSE MOVEMENT
# =============================
def move_mouse_curve(page, start_x, start_y, end_x, end_y):

    steps = random.randint(15, 30)

    for i in range(steps):
        t = i / steps

        # 🔥 Bezier-like curve (natural movement)
        curve_x = start_x + (end_x - start_x) * t + random.randint(-5, 5)
        curve_y = start_y + (end_y - start_y) * t + random.randint(-5, 5)

        page.mouse.move(curve_x, curve_y)

        time.sleep(random.uniform(0.005, 0.02))


# =============================
# 🔥 RANDOM SCREEN MOVEMENT
# =============================
def random_mouse_move(page):

    x = random.randint(100, 1200)
    y = random.randint(100, 800)

    page.mouse.move(x, y, steps=random.randint(10, 25))

    if random.random() < 0.4:
        time.sleep(random.uniform(0.1, 0.8))


# =============================
# 🔥 MOVE TO ELEMENT (IMPORTANT)
# =============================
def move_to_element(page, selector):

    try:
        element = page.locator(selector).first

        box = element.bounding_box()

        if not box:
            return False

        target_x = box["x"] + box["width"] / 2
        target_y = box["y"] + box["height"] / 2

        # 🔥 get current mouse position (approx)
        start_x = random.randint(100, 800)
        start_y = random.randint(100, 600)

        move_mouse_curve(page, start_x, start_y, target_x, target_y)

        # 🔥 hesitation before action
        if random.random() < 0.6:
            time.sleep(random.uniform(0.2, 1.5))

        return True

    except Exception as e:
        print(f"Mouse move error: {e}")
        return False


# =============================
# 🔥 MAIN HUMAN-LIKE FUNCTION
# =============================
def move_mouse_like_human(page, action=None, selector=None, profile=None):

    # 🔥 profile-based behavior
    hesitation_prob = 0.3
    if profile:
        hesitation_prob = profile.get("hesitation", 0.3)

    # =============================
    # 🔥 RANDOM IDLE MOVEMENT
    # =============================
    if random.random() < 0.3:
        random_mouse_move(page)

    # =============================
    # 🔥 TARGETED MOVEMENT
    # =============================
    if selector:
        success = move_to_element(page, selector)

        if not success:
            random_mouse_move(page)

    else:
        random_mouse_move(page)

    # =============================
    # 🔥 HUMAN HESITATION
    # =============================
    if random.random() < hesitation_prob:
        delay = random.uniform(0.2, 2)
        time.sleep(delay)

    # =============================
    # 🔥 MICRO CORRECTION (REAL HUMAN)
    # =============================
    if random.random() < 0.2:
        page.mouse.move(
            random.randint(100, 1200),
            random.randint(100, 800),
            steps=random.randint(2, 5)
        )