#!/usr/bin/env python3
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from app.collectors.runner import run_all
from app.database import init_db

if __name__ == "__main__":
    init_db()
    summary = run_all()
    print(f"\n📊 Summary: {summary}")
