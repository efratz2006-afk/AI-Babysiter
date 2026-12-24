from source.models import ParentSearchRequest
from source.rag_store import filter_profiles_deterministic, semantic_rank_candidates


def match_babysitters(request: ParentSearchRequest) -> list[dict]:
    """Filter babysitters deterministically and rank them semantically via RAG."""
    candidates = filter_profiles_deterministic(
        city=request.city,
        required_day=request.required_day,
        required_hours_hint=request.required_hours_hint,
    )
    if not candidates:
        return []
    return semantic_rank_candidates(
        candidates=candidates,
        preferences_text=request.preferences_text,
        top_k=request.top_k,
    )


def run_parent_search() -> None:
    print("\n=== AI BabyMatch: חיפוש בייביסיטר להורה ===")
    city = input("עיר (חובה): ").strip()
    if not city:
        print("חובה להזין עיר.\n")
        return

    day = input("יום מבוקש (אופציונלי, Enter לדילוג): ").strip() or None
    hours = input("רמז לשעות (אופציונלי, למשל ערב / 18:00, Enter לדילוג): ").strip() or None
    preferences = input("מה חשוב לך בבייביסיטר? (טקסט חופשי): ").strip()
    if not preferences:
        print("חובה להזין תיאור קצר של מה שחשוב לך.\n")
        return

    req = ParentSearchRequest(
        city=city,
        required_day=day,
        required_hours_hint=hours,
        preferences_text=preferences,
        top_k=5,
    )
    results = match_babysitters(req)

    if not results:
        print(f"\nלא נמצאו בייביסיטריות שעומדות בסינון הקשיח עבור '{city}'.\n")
        return

    print(f"\nנמצאו {len(results)} התאמות מדורגות:\n")
    for idx, item in enumerate(results, start=1):
        days_str = ", ".join(item.get("available_days") or []) or "לא צוין"
        dist = item.get("distance")
        score_info = f"distance={dist:.4f}" if isinstance(dist, (int, float)) else "distance=N/A"
        print(f"{idx}. {item.get('name')} | עיר: {item.get('city')} | ({score_info})")
        print(f"   ימים: {days_str} | שעות: {item.get('available_hours')}")
        if item.get("extra_details"):
            print(f"   פרטים נוספים: {item.get('extra_details')}")
        print(f"   תיאור: {item.get('free_text_bio')}\n")
