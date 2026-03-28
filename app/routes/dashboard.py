from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from sqlalchemy import desc
from pathlib import Path
from datetime import date, datetime, timedelta
from app.database import get_db, Opportunity, RunLog, Todo, Goal, DailyVisit
from app.config import load_profile
from app.services.calendar_service import get_upcoming_events
import json

router = APIRouter()
templates = Jinja2Templates(directory=str(Path(__file__).parent.parent / "templates"))

QUOTES_PATH = Path(__file__).parent.parent.parent / "data" / "quotes.json"

def get_greeting(hour: int) -> tuple[str, str]:
    if 5 <= hour < 12:   return "Good morning", "🌅"
    elif 12 <= hour < 17: return "Good afternoon", "☀️"
    elif 17 <= hour < 21: return "Good evening", "🌆"
    else:                  return "Good night", "🌙"

def get_daily_quote() -> dict:
    try:
        quotes = json.loads(QUOTES_PATH.read_text(encoding="utf-8"))
        day_index = date.today().toordinal() % len(quotes)
        q = quotes[day_index]
        return {"text": q[0], "author": q[1]}
    except:
        return {"text": "Every day is a new opportunity.", "author": ""}

def get_streak(db: Session) -> int:
    """Count consecutive days the app was opened."""
    today = date.today().isoformat()
    # Record today's visit
    existing = db.query(DailyVisit).filter(DailyVisit.visit_date == today).first()
    if not existing:
        db.add(DailyVisit(visit_date=today))
        db.commit()
    # Count streak backwards
    streak = 0
    check = date.today()
    while True:
        visit = db.query(DailyVisit).filter(
            DailyVisit.visit_date == check.isoformat()
        ).first()
        if visit:
            streak += 1
            check -= timedelta(days=1)
        else:
            break
    return streak

@router.get("/", response_class=HTMLResponse)
async def home(request: Request, db: Session = Depends(get_db)):
    profile = load_profile()
    now = datetime.now()
    today_str = date.today().isoformat()

    greeting, greeting_icon = get_greeting(now.hour)
    quote = get_daily_quote()
    streak = get_streak(db)

    # Stats
    total         = db.query(Opportunity).count()
    new_count     = db.query(Opportunity).filter(Opportunity.status == "new").count()
    action_needed = db.query(Opportunity).filter(Opportunity.status == "action_needed").count()
    watching      = db.query(Opportunity).filter(Opportunity.status == "watching").count()
    applied       = db.query(Opportunity).filter(Opportunity.status == "applied").count()
    last_run      = db.query(RunLog).order_by(desc(RunLog.run_at)).first()

    week_ahead = (date.today() + timedelta(days=7)).isoformat()
    urgent_deadlines = db.query(Opportunity).filter(
        Opportunity.deadline != "",
        Opportunity.deadline >= today_str,
        Opportunity.deadline <= week_ahead,
        Opportunity.status.notin_(["ignored","expired","applied"])
    ).count()

    today_opps = db.query(Opportunity).filter(
        Opportunity.discovered_at >= today_str,
        Opportunity.status == "new"
    ).order_by(desc(Opportunity.profile_match)).limit(6).all()

    deadlines = db.query(Opportunity).filter(
        Opportunity.deadline != "",
        Opportunity.deadline >= today_str,
        Opportunity.status.notin_(["ignored","expired"])
    ).order_by(Opportunity.deadline).limit(4).all()

    todos = db.query(Todo).filter(Todo.done == False).order_by(
        Todo.pinned.desc(), desc(Todo.created_at)
    ).limit(15).all()

    todos_done_today = db.query(Todo).filter(
        Todo.done == True,
        Todo.done_at >= today_str
    ).count() if hasattr(Todo, 'done_at') else 0

    # Goals
    goals_short = db.query(Goal).filter(Goal.horizon=="short", Goal.status=="active").all()
    goals_mid   = db.query(Goal).filter(Goal.horizon=="mid",   Goal.status=="active").all()
    goals_long  = db.query(Goal).filter(Goal.horizon=="long",  Goal.status=="active").all()

    needs_scoring = db.query(Opportunity).filter(
        Opportunity.claude_scored == False,
        Opportunity.category.in_(["grant","fellowship","startup_program","mobility"]),
        Opportunity.status == "new"
    ).count()

    cat_new = {}
    for cat in ["job","internship","fellowship","grant","benefit","mobility","startup_program","learning"]:
        cat_new[cat] = db.query(Opportunity).filter(
            Opportunity.category == cat, Opportunity.status == "new"
        ).count()

    domains = {
        "career":   {"label":"Career",   "icon":"💼", "color":"var(--accent)",
                     "count": cat_new["job"]+cat_new["internship"],
                     "link":"/opportunities/?category=job"},
        "funding":  {"label":"Funding",  "icon":"💰", "color":"#ffa502",
                     "count": cat_new["grant"]+cat_new["benefit"],
                     "link":"/opportunities/?category=grant"},
        "education":{"label":"Education","icon":"🎓", "color":"#a78bfa",
                     "count": cat_new["fellowship"]+cat_new["learning"]+cat_new["mobility"],
                     "link":"/opportunities/?category=fellowship"},
        "startup":  {"label":"Startup",  "icon":"🚀", "color":"#ff6b35",
                     "count": cat_new["startup_program"],
                     "link":"/opportunities/?category=startup_program"},
    }

    # Calendar events
    calendar_events = get_upcoming_events(days_ahead=7)

    return templates.TemplateResponse("home.html", {
        "request": request, "profile": profile,
        "greeting": greeting, "greeting_icon": greeting_icon,
        "now": now, "quote": quote, "streak": streak,
        "stats": {"total":total,"new":new_count,"action_needed":action_needed,
                  "watching":watching,"applied":applied},
        "urgent_deadlines": urgent_deadlines,
        "last_run": last_run, "needs_scoring": needs_scoring,
        "today_opps": today_opps, "deadlines": deadlines,
        "todos": todos, "todos_done_today": todos_done_today,
        "goals_short": goals_short, "goals_mid": goals_mid, "goals_long": goals_long,
        "cat_new": cat_new, "domains": domains,
        "today": now.strftime("%A, %d %B %Y"),
        "time_str": now.strftime("%H:%M"),
    })
