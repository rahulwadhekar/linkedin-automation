import random

FLOWS = {
    "scrape": [
        {"steps": ["scroll", "pause"], "weight": 5},
        {"steps": ["scroll", "scroll", "pause"], "weight": 3},
        {"steps": ["scroll", "view", "pause", "scroll"], "weight": 2},
    ],
    "connect": [
        {"steps": ["scroll", "view", "pause", "connect"], "weight": 4},
        {"steps": ["view", "pause", "scroll", "connect"], "weight": 3},
        {"steps": ["scroll", "exit"], "weight": 2},
    ],
    "message": [
        {"steps": ["view", "pause", "type", "pause", "send"], "weight": 5},
        {"steps": ["scroll", "view", "pause", "type", "send"], "weight": 3},
        {"steps": ["view", "exit"], "weight": 2},
    ],
}


def weighted_choice(flows):
    total = sum(f["weight"] for f in flows)
    r = random.uniform(0, total)

    upto = 0
    for f in flows:
        if upto + f["weight"] >= r:
            return f["steps"]
        upto += f["weight"]

    return flows[0]["steps"]


def get_flow(action, profile=None, last_action=None):
    flows = FLOWS.get(action, [{"steps": [action], "weight": 1}])

    # ✅ avoid repeating same pattern
    if last_action:
        filtered = [f for f in flows if last_action not in f["steps"]]
        if filtered:
            flows = filtered

    selected = weighted_choice(flows)

    # ✅ inject human randomness
    if random.random() < 0.2:
        selected.insert(random.randint(0, len(selected)), "pause")

    return selected