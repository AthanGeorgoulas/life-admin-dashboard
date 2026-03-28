import time
from datetime import datetime
from app.collectors.base import WebCollector
from app.collectors.rss_collector import RSSCollector
from app.config import load_profile, load_sources
from app.database import Opportunity, RunLog, DeadlineReminder, SessionLocal
from app.services.scorer import score_opportunity
from app.services.profile_updater import run_full_update
from app.services.profile_updater import update_profile_from_feedback

def run_all(db=None):
    close_db = False
    if db is None:
        db = SessionLocal(); close_db = True
    profile = load_profile()
    sources = load_sources()
    start_time = time.time()
    total_new = 0; total_errors = 0; sources_done = 0
    print(f"\n{'='*60}\n🔍 Collector Run — {datetime.now().strftime('%Y-%m-%d %H:%M')}\n{'='*60}")
    for source in sources:
        try:
            print(f"  ↳ {source['name']} [{source.get('geography','GR')}] …", end=" ", flush=True)
            collector = RSSCollector(source, profile) if source.get("type") == "rss" else WebCollector(source, profile)
            opportunities = collector.collect()
            new_count = 0
            for opp_data in opportunities:
                existing = db.query(Opportunity).filter(Opportunity.id == opp_data["id"]).first()
                if existing: continue
                opp_data = score_opportunity(opp_data, profile)
                allowed_keys = {c.key for c in Opportunity.__table__.columns}
                opp = Opportunity(**{k: v for k, v in opp_data.items() if k in allowed_keys})
                db.add(opp)
                if opp_data.get("deadline"):
                    reminder = DeadlineReminder(opportunity_id=opp_data["id"])
                    db.add(reminder)
                new_count += 1; total_new += 1
            db.commit(); sources_done += 1
            print(f"→ {new_count} new" if new_count else "✓ no new")
        except Exception as e:
            total_errors += 1; print(f"❌ {e}"); db.rollback()
    duration = round(time.time() - start_time, 1)
    run_log = RunLog(sources_scraped=sources_done, new_found=total_new, errors=total_errors, duration_secs=duration)
    db.add(run_log); db.commit()
    # Update profile weights from feedback
    changes = update_profile_from_feedback(db)
    if changes:
        print(f"  📊 Profile updated: {changes}")

    # Update profile from feedback + goals
    changes = run_full_update(db)
    if changes:
        print(f"  📊 Profile evolved: {changes}")

    print(f"\n✅ Done in {duration}s | {total_new} new | {total_errors} errors\n")
    if close_db: db.close()
    return {"new_found": total_new, "sources_scraped": sources_done, "errors": total_errors, "duration_secs": duration}
