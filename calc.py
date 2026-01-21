import math


def attendance_pct(attended, total):
    if total <= 0:
        return 100.0
    return round((attended / total) * 100.0, 1)


def classes_needed_for_target(attended, total, target_pct=75.0):
    target = target_pct / 100.0
    if total > 0 and (attended / total) >= target:
        return 0
    if target >= 1.0:
        return 0 if attended == total else -1
    needed = (target * total - attended) / (1.0 - target)
    return max(0, math.ceil(needed))
