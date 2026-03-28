from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from app.database import get_db, Goal, SessionLocal
from app.services.profile_updater import run_full_update

router = APIRouter(prefix="/goals")

class GoalIn(BaseModel):
    title: str
    description: str = ""
    horizon: str = "short"
    target_date: Optional[str] = None

class GoalUpdate(BaseModel):
    progress: Optional[int] = None
    status: Optional[str] = None
    title: Optional[str] = None

def _update_profile():
    """Trigger profile update in background."""
    try:
        db = SessionLocal()
        changes = run_full_update(db)
        db.close()
        if changes:
            print(f"📊 Profile updated: {changes}")
    except Exception as e:
        print(f"Profile update error: {e}")

@router.get("/")
async def get_goals(db: Session = Depends(get_db)):
    goals = db.query(Goal).filter(Goal.status != "deleted").order_by(
        Goal.horizon, Goal.created_at
    ).all()
    return [{"id": g.id, "title": g.title, "description": g.description,
             "horizon": g.horizon, "status": g.status, "progress": g.progress,
             "target_date": g.target_date} for g in goals]

@router.post("/")
async def add_goal(data: GoalIn, db: Session = Depends(get_db)):
    g = Goal(title=data.title.strip(), description=data.description,
             horizon=data.horizon, target_date=data.target_date)
    db.add(g); db.commit(); db.refresh(g)
    _update_profile()  # Learn from new goal
    return {"id": g.id, "title": g.title, "horizon": g.horizon,
            "progress": g.progress, "status": g.status}

@router.post("/{goal_id}/progress")
async def update_progress(goal_id: int, data: GoalUpdate, db: Session = Depends(get_db)):
    g = db.query(Goal).filter(Goal.id == goal_id).first()
    if not g: return JSONResponse({"error": "not found"}, status_code=404)
    if data.progress is not None: g.progress = max(0, min(100, data.progress))
    if data.status:
        g.status = data.status
        if data.status == "done":
            _update_profile()  # Learn from completed goal
    if data.title: g.title = data.title
    g.updated_at = datetime.utcnow()
    db.commit()
    return {"id": g.id, "progress": g.progress, "status": g.status}

@router.delete("/{goal_id}")
async def delete_goal(goal_id: int, db: Session = Depends(get_db)):
    g = db.query(Goal).filter(Goal.id == goal_id).first()
    if g: g.status = "deleted"; db.commit()
    _update_profile()
    return {"ok": True}
