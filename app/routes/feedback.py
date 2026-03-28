from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from pydantic import BaseModel
from app.database import get_db, Opportunity, Feedback

router = APIRouter(prefix="/feedback")

class FeedbackIn(BaseModel):
    opportunity_id: str
    action: str
    reason: str = ""

@router.post("/")
async def submit_feedback(data: FeedbackIn, db: Session = Depends(get_db)):
    fb = Feedback(opportunity_id=data.opportunity_id, action=data.action, reason=data.reason)
    db.add(fb)
    opp = db.query(Opportunity).filter(Opportunity.id == data.opportunity_id).first()
    if opp:
        status_map = {"watching":"watching","ignored":"ignored","applied":"applied","relevant":"action_needed","not_relevant":"ignored"}
        if data.action in status_map: opp.status = status_map[data.action]
    db.commit()
    return JSONResponse({"ok": True, "status": opp.status if opp else "unknown"})
