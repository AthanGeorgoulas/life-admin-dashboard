from app.config import GEO_THRESHOLDS

def score_opportunity(opp: dict, profile: dict) -> dict:
    opp["geo_match"]     = compute_geo_match(opp, profile)
    opp["profile_match"] = compute_profile_match(opp, profile)
    return opp

def compute_geo_match(opp: dict, profile: dict) -> float:
    geo = opp.get("geography", "GR").upper()
    thresholds = profile.get("opportunity_preferences", {}).get("geo_thresholds", GEO_THRESHOLDS)
    threshold = thresholds.get(geo, 0.6)
    if threshold == 0.0:
        return 1.0
    return 0.8 if geo == "EU" else 0.6

def compute_profile_match(opp: dict, profile: dict) -> float:
    score = 0.0
    prefs = profile.get("opportunity_preferences", {})
    cat_priority = prefs.get("categories_priority", {})
    priority_weights = {"high": 0.4, "medium": 0.25, "low": 0.1}
    category = opp.get("category", "")
    score += priority_weights.get(cat_priority.get(category, "medium"), 0.25)
    keyword_score = opp.get("keyword_score", 0)
    score += min(keyword_score / 50.0, 0.4)
    geo = opp.get("geography", "GR").upper()
    geo_bonus = {"GR": 0.2, "TR": 0.2, "EU": 0.1, "REMOTE": 0.05}
    score += geo_bonus.get(geo, 0.0)
    return min(round(score, 3), 1.0)

def passes_city_filter(opp: dict) -> bool:
    """TR sources: only Istanbul."""
    if opp.get("geography") != "TR":
        return True
    title = (opp.get("title","") + opp.get("description","") + opp.get("source","")).lower()
    source = opp.get("source","").lower()
    # Allow if Istanbul mentioned or source is known Istanbul-based
    istanbul_keywords = ["istanbul", "İstanbul", "konstantinoupoli"]
    return any(kw.lower() in title or kw.lower() in source for kw in istanbul_keywords)

def passes_geo_filter(opp: dict, profile: dict) -> bool:
    geo = opp.get("geography", "GR").upper()
    profile_match = opp.get("profile_match", 0.0)
    prefs = profile.get("opportunity_preferences", {})
    thresholds = prefs.get("geo_thresholds", GEO_THRESHOLDS)
    threshold = thresholds.get(geo, 0.6)
    if threshold == 0.0:
        return True
    return profile_match >= threshold
