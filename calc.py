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


def safe_skips_available(attended, total, target_pct=75.0):
    if total <= 0:
        return 0
    target = target_pct / 100.0
    if (attended / total) < target:
        return 0
    max_total = math.floor(attended / target)
    return max(0, max_total - total)


def attendance_status(attended, total, target_pct=75.0):
    pct = attendance_pct(attended, total)
    if total == 0:
        return {"pct": 100.0, "band": "safe", "hint": "No classes logged yet"}
    if pct >= target_pct + 5:
        skips = safe_skips_available(attended, total, target_pct)
        hint = f"Can miss {skips} more" if skips > 0 else "Right on safe margin"
        return {"pct": pct, "band": "safe", "hint": hint}
    if pct >= target_pct:
        skips = safe_skips_available(attended, total, target_pct)
        hint = f"Borderline (can miss {skips})" if skips > 0 else "Do not miss next class"
        return {"pct": pct, "band": "warn", "hint": hint}
    need = classes_needed_for_target(attended, total, target_pct)
    return {"pct": pct, "band": "low", "hint": f"Attend next {need} straight for {int(target_pct)}%"}


GRADE_POINTS = {
    "O": 10.0,
    "E": 9.0,
    "A": 8.0,
    "B": 7.0,
    "C": 6.0,
    "D": 5.0,
    "F": 0.0,
}


def compute_sgpa(subjects):
    weighted = 0.0
    total_credits = 0.0
    for s in subjects:
        g = (s.get("grade") or "").strip().upper()
        if g in GRADE_POINTS:
            cr = float(s.get("credits", 0))
            weighted += cr * GRADE_POINTS[g]
            total_credits += cr
    if total_credits == 0:
        return {"sgpa": 0.0, "graded_credits": 0.0}
    return {"sgpa": round(weighted / total_credits, 2), "graded_credits": round(total_credits, 1)}


def required_avg_for_target(current_sgpa, completed_credits, remaining_credits, target_sgpa):
    if remaining_credits <= 0:
        return None
    total_cr = completed_credits + remaining_credits
    needed_pts = target_sgpa * total_cr - current_sgpa * completed_credits
    avg = round(needed_pts / remaining_credits, 2)
    return {"needed_avg": avg, "achievable": avg <= 10.0}
