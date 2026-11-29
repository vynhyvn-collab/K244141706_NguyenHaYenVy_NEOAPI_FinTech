def resolve_universe_choice(choice: str) -> str:
    """Map a UI universe label to the provider universe key."""
    choice_upper = choice.upper()
    if choice_upper.startswith("ALL "):
        return "ALL"
    if "VN30" in choice_upper:
        return "VN30"
    for market in ("HOSE", "HNX", "UPCOM"):
        if market in choice_upper:
            return market
    return "ALL"
