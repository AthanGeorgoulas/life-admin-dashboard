from sqlalchemy import (
    create_engine, Column, String, Float, Boolean,
    DateTime, Text, Integer, ForeignKey
)
from sqlalchemy.orm import declarative_base, sessionmaker
from datetime import datetime
from app.config import DB_PATH

DATABASE_URL = f"sqlite:///{DB_PATH}"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class Opportunity(Base):
    __tablename__ = "opportunities"
    id               = Column(String, primary_key=True)
    title            = Column(String, nullable=False)
    description      = Column(Text, default="")
    raw_text         = Column(Text, default="")
    category         = Column(String, nullable=False)
    source           = Column(String, nullable=False)
    source_url       = Column(String, nullable=False)
    geography        = Column(String, default="GR")
    deadline         = Column(String, default="")
    is_upcoming      = Column(Boolean, default=False)
    discovered_at    = Column(DateTime, default=datetime.utcnow)
    status           = Column(String, default="new")
    geo_match        = Column(Float, default=0.0)
    profile_match    = Column(Float, default=0.0)
    keyword_score    = Column(Integer, default=0)
    matched_keywords = Column(Text, default="")
    claude_scored    = Column(Boolean, default=False)
    claude_scored_at = Column(DateTime, nullable=True)
    relevance_score  = Column(Float, nullable=True)
    urgency_score    = Column(Float, nullable=True)
    effort           = Column(String, nullable=True)
    value            = Column(String, nullable=True)
    recommendation   = Column(String, nullable=True)
    reasoning        = Column(Text, nullable=True)
    next_action      = Column(Text, nullable=True)

class Feedback(Base):
    __tablename__ = "feedback"
    id             = Column(Integer, primary_key=True, autoincrement=True)
    opportunity_id = Column(String, ForeignKey("opportunities.id"), nullable=False)
    action         = Column(String, nullable=False)
    reason         = Column(String, nullable=True)
    created_at     = Column(DateTime, default=datetime.utcnow)

class Decision(Base):
    __tablename__ = "decisions"
    id             = Column(Integer, primary_key=True, autoincrement=True)
    opportunity_id = Column(String, nullable=True)
    title          = Column(String, nullable=False)
    decision       = Column(String, nullable=False)
    effort_estimate = Column(String, nullable=True)
    value_estimate = Column(String, nullable=True)
    reasoning      = Column(Text, nullable=True)
    next_step      = Column(Text, nullable=True)
    review_date    = Column(String, nullable=True)
    created_at     = Column(DateTime, default=datetime.utcnow)

class RunLog(Base):
    __tablename__ = "run_log"
    id              = Column(Integer, primary_key=True, autoincrement=True)
    run_at          = Column(DateTime, default=datetime.utcnow)
    sources_scraped = Column(Integer, default=0)
    new_found       = Column(Integer, default=0)
    errors          = Column(Integer, default=0)
    duration_secs   = Column(Float, default=0.0)

class DeadlineReminder(Base):
    __tablename__ = "deadline_reminders"
    id             = Column(Integer, primary_key=True, autoincrement=True)
    opportunity_id = Column(String, ForeignKey("opportunities.id"), nullable=False)
    reminded_7d    = Column(Boolean, default=False)
    reminded_3d    = Column(Boolean, default=False)
    reminded_1d    = Column(Boolean, default=False)


class Todo(Base):
    __tablename__ = "todos"
    id         = Column(Integer, primary_key=True, autoincrement=True)
    text       = Column(String, nullable=False)
    done       = Column(Boolean, default=False)
    pinned     = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    done_at    = Column(DateTime, nullable=True)


class Goal(Base):
    __tablename__ = "goals"
    id          = Column(Integer, primary_key=True, autoincrement=True)
    title       = Column(String, nullable=False)
    description = Column(Text, default="")
    horizon     = Column(String, default="short")  # short | mid | long
    status      = Column(String, default="active")  # active | done | paused
    progress    = Column(Integer, default=0)        # 0-100
    target_date = Column(String, nullable=True)
    created_at  = Column(DateTime, default=datetime.utcnow)
    updated_at  = Column(DateTime, default=datetime.utcnow)

class DailyVisit(Base):
    __tablename__ = "daily_visits"
    id         = Column(Integer, primary_key=True, autoincrement=True)
    visit_date = Column(String, unique=True, nullable=False)  # ISO date
    visited_at = Column(DateTime, default=datetime.utcnow)

def init_db():
    Base.metadata.create_all(bind=engine)
    print(f"✅ Database initialized at {DB_PATH}")

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

if __name__ == "__main__":
    init_db()
