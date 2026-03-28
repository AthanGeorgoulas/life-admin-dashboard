from fastapi import APIRouter, Depends, Request, Query
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from sqlalchemy import desc
from pathlib import Path
from app.database import get_db, Opportunity

router = APIRouter(prefix="/opportunities")
templates = Jinja2Templates(directory=str(Path(__file__).parent.parent / "templates"))

@router.get("/", response_class=HTMLResponse)
async def opportunities_page(
    request: Request, db: Session = Depends(get_db),
    category: str = Query(default="all"),
    geography: str = Query(default="all"),
    status: str = Query(default="new"),
):
    query = db.query(Opportunity)
    if category != "all": query = query.filter(Opportunity.category == category)
    if geography != "all": query = query.filter(Opportunity.geography == geography)
    if status != "all": query = query.filter(Opportunity.status == status)
    opps = query.order_by(desc(Opportunity.profile_match)).limit(100).all()
    categories = db.query(Opportunity.category).distinct().all()
    cat_counts = {}
    for (cat,) in categories:
        cat_counts[cat] = db.query(Opportunity).filter(Opportunity.category == cat, Opportunity.status == "new").count()
    return templates.TemplateResponse("opportunities.html", {
        "request": request, "opps": opps, "cat_counts": cat_counts,
        "filters": {"category": category, "geography": geography, "status": status},
        "total": len(opps),
    })
