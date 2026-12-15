from datetime import date


def route(x, m, current):
    # Duration and episode count are screening heuristics, not proof of continuity.
    if "two_cour_owner" in x:
        owner = x["two_cour_owner"]
        if owner is None:
            return "normal"
    else:
        try:
            start, end = [date(**x[k]) for k in ("startDate", "endDate")]
        except (TypeError, ValueError, KeyError):
            return (
                "review" if 18 <= ((m or {}).get("episodes") or 0) <= 30 else "normal"
            )
        if not 125 <= (end - start).days <= 205:
            return "normal"
        if (
            not m
            or not m.get("seasonYear")
            or not m.get("season")
            or not 18 <= (m.get("episodes") or 0) <= 30
        ):
            return "review"
        owner = f"{m['seasonYear']}-{m['season'].lower()}"
    return "full" if owner == current else "defer:" + owner
