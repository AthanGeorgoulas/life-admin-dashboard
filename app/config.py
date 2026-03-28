import json, yaml, os
from pathlib import Path
from dotenv import load_dotenv
load_dotenv()

BASE_DIR    = Path(__file__).parent.parent
DATA_DIR    = BASE_DIR / "data"
DB_DIR      = BASE_DIR / "db"
SCRIPTS_DIR = BASE_DIR / "scripts"
PROFILE_PATH = DATA_DIR / "profile.json"
SOURCES_PATH = DATA_DIR / "sources.yaml"
DB_PATH      = DB_DIR / "dashboard.sqlite"
DECISIONS_PATH = DATA_DIR / "decisions.md"
LOG_PATH     = DATA_DIR / "app.log"

for d in [DATA_DIR, DB_DIR, SCRIPTS_DIR]:
    d.mkdir(parents=True, exist_ok=True)

def load_profile() -> dict:
    if not PROFILE_PATH.exists():
        raise FileNotFoundError(f"profile.json not found at {PROFILE_PATH}")
    with open(PROFILE_PATH, encoding="utf-8") as f:
        return json.load(f)

def load_sources() -> list:
    if not SOURCES_PATH.exists():
        raise FileNotFoundError(f"sources.yaml not found at {SOURCES_PATH}")
    with open(SOURCES_PATH, encoding="utf-8") as f:
        data = yaml.safe_load(f)
    return data.get("sources", [])

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
CLAUDE_AUTO_CATEGORIES = {"grant", "fellowship", "startup_program", "mobility"}
CLAUDE_SKIP_CATEGORIES = {"benefit", "job", "learning"}

GEO_THRESHOLDS = {
    "GR": 0.0, "TR": 0.0, "EU": 0.6, "REMOTE": 0.75,
}

REQUEST_TIMEOUT  = 10
FETCH_DESCRIPTIONS = True
DESC_MAX_LENGTH  = 300
MAX_ITEMS_PER_CATEGORY = 20

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/123.0.0.0 Safari/537.36"
    )
}
