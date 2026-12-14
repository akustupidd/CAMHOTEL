from .models import RatePlan


def nightly_rate(room_type, night, currency):
    """Resolve the price for one specific night, honoring any active RatePlan
    (seasonal/weekend override) that covers it; falls back to the RoomType's
    flat nightly price when nothing applies."""
    best_plan = None
    for plan in RatePlan.objects.filter(
        room_type=room_type, is_active=True, start_date__lte=night, end_date__gte=night,
    ):
        if not plan.covers(night):
            continue
        if best_plan is None or plan.priority > best_plan.priority:
            best_plan = plan

    if best_plan is not None:
        return best_plan.price_usd if currency == 'USD' else best_plan.price_khr
    return room_type.price_per_night_usd if currency == 'USD' else room_type.price_per_night_khr
