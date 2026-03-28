from fastapi import FastAPI
from fastapi.templating import Jinja2Templates
from pathlib import Path
from app.database import init_db
from app.routes import dashboard, opportunities, feedback, todos, goals

app = FastAPI(title="Life Admin Dashboard", version="1.0.0")
templates = Jinja2Templates(directory=str(Path(__file__).parent / "templates"))
app.include_router(dashboard.router)
app.include_router(opportunities.router)
app.include_router(feedback.router)
app.include_router(todos.router)
app.include_router(goals.router)

@app.on_event("startup")
async def startup_event():
    init_db()
    print("✅ Life Admin Dashboard started → http://localhost:8000")
