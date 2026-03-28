"""
profile_updater.py
Το σύστημα μαθαίνει από:
- Goals που προσθέτεις
- Feedback σε ευκαιρίες
- Αποφάσεις που παίρνεις

Ανανεώνει αυτόματα το profile.json
"""

import json
from collections import defaultdict
from datetime import date
from sqlalchemy.orm import Session
from app.database import Feedback, Opportunity, Goal
from app.config import PROFILE_PATH


# Keywords που εξάγονται από goal titles
KEYWORD_MAP = {
    "telecom":        ["telecom", "τηλεπικοινωνίες", "5G", "6G", "networking"],
    "5g":             ["5G", "6G", "telecom", "networking"],
    "erasmus":        ["erasmus", "mobility", "exchange"],
    "fellowship":     ["fellowship", "scholarship", "υποτροφία"],
    "startup":        ["startup", "καινοτομία", "innovation", "entrepreneurship"],
    "job":            ["employment", "απασχόληση", "career"],
    "msc":            ["postgraduate", "research", "μεταπτυχιακός"],
    "grant":          ["grant", "επιχορήγηση", "χρηματοδότηση", "funding"],
    "cybersecurity":  ["cybersecurity", "κυβερνοασφάλεια", "security"],
    "iot":            ["IoT", "embedded", "robotics"],
    "python":         ["python", "software", "developer"],
    "europe":         ["EU", "europe", "erasmus", "mobility"],
    "turkey":         ["TR", "turkey", "istanbul"],
    "research":       ["research", "postgraduate", "fellowship", "euraxess"],
    "work":           ["job", "employment", "career", "internship"],
    "επιδοτηση":      ["επιδότηση", "benefit", "ΔΥΠΑ", "κρατική παροχή"],
    "εσπα":           ["ΕΣΠΑ", "grant", "χρηματοδότηση"],
}

CATEGORY_KEYWORD_MAP = {
    "job":            ["job", "work", "career", "εργασία", "απασχόληση"],
    "fellowship":     ["fellowship", "scholarship", "research", "υποτροφία", "erasmus"],
    "grant":          ["grant", "funding", "χρηματοδότηση", "επιχορήγηση", "εσπα"],
    "mobility":       ["erasmus", "mobility", "exchange", "europe", "abroad"],
    "startup_program":["startup", "καινοτομία", "innovation", "entrepreneur"],
    "benefit":        ["επίδομα", "benefit", "δυπα", "κρατικη", "επιδοτηση"],
    "internship":     ["internship", "πρακτική", "trainee"],
}


def extract_keywords_from_text(text: str) -> list[str]:
    """Εξάγει relevant keywords από text (goal title, κλπ)."""
    text_lower = text.lower()
    found = set()
    for trigger, keywords in KEYWORD_MAP.items():
        if trigger in text_lower:
            found.update(keywords)
    # Also add words from text directly if they look like keywords
    for word in text.split():
        if len(word) > 4 and word.isalpha():
            found.add(word)
    return list(found)


def infer_categories_from_goals(goals: list) -> dict:
    """Από τα goals, βγάζει category priorities."""
    scores = defaultdict(float)
    for goal in goals:
        if goal.status not in ("active", "done"):
            continue
        text = (goal.title + " " + goal.description).lower()
        weight = 1.5 if goal.horizon == "short" else (1.2 if goal.horizon == "mid" else 1.0)
        for cat, keywords in CATEGORY_KEYWORD_MAP.items():
            for kw in keywords:
                if kw in text:
                    scores[cat] += weight
    return dict(scores)


def update_profile_from_goals(goals: list, profile: dict) -> dict:
    """Ανανεώνει keywords και priorities από goals."""
    changes = []
    prefs = profile.setdefault("opportunity_preferences", {})
    current_kw_high = set(prefs.get("keywords_high", []))

    # Extract new keywords from goals
    new_keywords = set()
    for goal in goals:
        if goal.status == "active":
            kws = extract_keywords_from_text(goal.title)
            new_keywords.update(kws)

    # Add new keywords that aren't already there
    added = new_keywords - current_kw_high
    if added:
        prefs["keywords_high"] = list(current_kw_high | added)
        changes.append(f"Added keywords: {list(added)[:5]}")

    # Update category priorities from goals
    cat_scores = infer_categories_from_goals(goals)
    cat_priorities = prefs.setdefault("categories_priority", {})

    for cat, score in cat_scores.items():
        old_priority = cat_priorities.get(cat, "medium")
        new_priority = "high" if score >= 2.0 else ("medium" if score >= 1.0 else "low")
        if old_priority != new_priority:
            cat_priorities[cat] = new_priority
            changes.append(f"{cat}: {old_priority} → {new_priority}")

    return changes


def update_profile_from_feedback(db: Session, profile: dict) -> dict:
    """Ανανεώνει weights από feedback behavior."""
    changes = []
    prefs = profile.setdefault("opportunity_preferences", {})
    current_weights = prefs.setdefault("feedback_weights", {})

    positive = defaultdict(int)
    negative = defaultdict(int)

    for fb in db.query(Feedback).all():
        opp = db.query(Opportunity).filter(Opportunity.id == fb.opportunity_id).first()
        if not opp:
            continue
        cat = opp.category
        if fb.action in ("watching", "relevant", "applied"):
            positive[cat] += 1
        elif fb.action in ("not_relevant", "ignored"):
            negative[cat] += 1

    for cat in set(list(positive.keys()) + list(negative.keys())):
        pos = positive[cat]
        neg = negative[cat]
        total = pos + neg
        if total < 3:
            continue
        current = current_weights.get(cat, 1.0)
        ratio = pos / total
        if ratio >= 0.7:
            new_w = min(round(current + 0.1, 2), 2.0)
        elif ratio <= 0.2:
            new_w = max(round(current - 0.15, 2), 0.1)
        else:
            new_w = current
        if new_w != current:
            current_weights[cat] = new_w
            changes.append(f"{cat} weight: {current} → {new_w}")

    prefs["feedback_weights"] = current_weights
    return changes


def run_full_update(db: Session) -> dict:
    """
    Τρέχει ΟΛΕΣ τις ενημερώσεις και αποθηκεύει το profile.
    Καλείται: μετά από κάθε run collectors + όταν αλλάζουν goals.
    """
    profile = json.loads(PROFILE_PATH.read_text(encoding="utf-8"))

    all_changes = {}

    # 1. Update from goals
    goals = db.query(Goal).filter(Goal.status.in_(["active", "done"])).all()
    goal_changes = update_profile_from_goals(goals, profile)
    if goal_changes:
        all_changes["from_goals"] = goal_changes

    # 2. Update from feedback
    fb_changes = update_profile_from_feedback(db, profile)
    if fb_changes:
        all_changes["from_feedback"] = fb_changes

    # 3. Update meta
    profile.setdefault("_meta", {})["last_updated"] = date.today().isoformat()
    profile["_meta"]["total_goals"] = len([g for g in goals if g.status == "active"])
    profile["_meta"]["system_note"] = (
        "Auto-updated by Life Admin. "
        "Profile evolves based on your goals and behavior."
    )

    # Save
    PROFILE_PATH.write_text(
        json.dumps(profile, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    return all_changes
