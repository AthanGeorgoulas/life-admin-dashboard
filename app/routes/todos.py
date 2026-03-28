from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from sqlalchemy import desc
from pydantic import BaseModel
from datetime import datetime
from app.database import get_db, Todo

router = APIRouter(prefix="/todos")

class TodoIn(BaseModel):
    text: str
    pinned: bool = False

@router.get("/")
async def get_todos(db: Session = Depends(get_db)):
    todos = db.query(Todo).order_by(Todo.pinned.desc(), desc(Todo.created_at)).limit(50).all()
    return [{"id": t.id, "text": t.text, "done": t.done, "pinned": t.pinned} for t in todos]

@router.post("/")
async def add_todo(data: TodoIn, db: Session = Depends(get_db)):
    t = Todo(text=data.text.strip(), pinned=data.pinned)
    db.add(t); db.commit(); db.refresh(t)
    return {"id": t.id, "text": t.text, "done": t.done, "pinned": t.pinned}

@router.post("/{todo_id}/toggle")
async def toggle_todo(todo_id: int, db: Session = Depends(get_db)):
    t = db.query(Todo).filter(Todo.id == todo_id).first()
    if not t: return JSONResponse({"error": "not found"}, status_code=404)
    t.done = not t.done
    t.done_at = datetime.utcnow() if t.done else None
    db.commit()
    return {"id": t.id, "done": t.done}

@router.delete("/{todo_id}")
async def delete_todo(todo_id: int, db: Session = Depends(get_db)):
    t = db.query(Todo).filter(Todo.id == todo_id).first()
    if t: db.delete(t); db.commit()
    return {"ok": True}

@router.post("/{todo_id}/pin")
async def pin_todo(todo_id: int, db: Session = Depends(get_db)):
    t = db.query(Todo).filter(Todo.id == todo_id).first()
    if not t: return JSONResponse({"error": "not found"}, status_code=404)
    t.pinned = not t.pinned
    db.commit()
    return {"id": t.id, "pinned": t.pinned}
