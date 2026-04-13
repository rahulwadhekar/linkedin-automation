from collections import defaultdict

# Track per action stats
behavior_stats = defaultdict(lambda: {
    "success": 0,
    "fail": 0,
    "last_delay": 0
})