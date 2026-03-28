# Life Admin Dashboard

A personal opportunity tracking and life management dashboard — built to run every morning as your first screen of the day.

Collects opportunities from 60+ sources across Greece, Turkey, EU and Remote, ranks them based on your profile, and displays everything in a clean dark-mode dashboard. The system learns from your feedback and goals over time.

---

## What it does

- **Collects** grants, jobs, fellowships, Erasmus programs, startup programs and government benefits automatically every morning
- **Scores** opportunities based on your profile, geography preferences and keyword matching
- **Learns** from your behavior — the more you use it, the better it gets at filtering
- **Displays** a Notion-style dashboard with daily quote, streak counter, goal tracker, tasks, deadlines and calendar events
- **Runs as a native-feeling app** — opens in its own Chrome window, no browser UI

---

## Stack

- **Backend**: Python 3.9+, FastAPI, SQLAlchemy, SQLite
- **Frontend**: Jinja2 templates, vanilla JS
- **Scraping**: BeautifulSoup, requests, RSS feeds
- **Optional AI**: Anthropic Claude API (for opportunity scoring)
- **Optional Calendar**: Google Calendar via iCal

---

## Setup

### 1. Clone the repository
```bash
git clone https://github.com/AthanGeorgoulas/life-admin-dashboard.git
cd life-admin-dashboard
```

### 2. Create virtual environment
```bash
python3 -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Create your profile
```bash
cp data/profile.example.json data/profile.json
```

Edit `data/profile.json` with your information:
- Personal details (name, location)
- Education and skills
- Keywords that describe your interests
- Geography preferences

### 4. Configure environment
```bash
cp .env.example .env
```

Fill in `.env` with your optional API keys (Claude, Google Calendar).

### 5. Initialize database
```bash
python -c "from app.database import init_db; init_db()"
```

### 6. Run collectors (first data fetch)
```bash
python scripts/run_collectors.py
```

### 7. Start the dashboard
```bash
uvicorn app.main:app --reload
```

Open: **http://localhost:8000**

---

## macOS Autostart

To run automatically every morning at 08:30:
```bash
chmod +x run.sh setup_autostart.sh
./setup_autostart.sh
```

To run as a standalone app window (no browser UI):
```bash
bash run.sh
```

---

## Opportunity Sources

The system scrapes 60+ sources including:

- **Greece**: ΔΥΠΑ, ΕΣΠΑ, Elevate Greece, ΕΛΙΔΕΚ, Ίδρυμα Ωνάση, Corallia, gov.gr
- **Turkey**: Türkiye Scholarships, YTB, TÜBİTAK, KOSGEB
- **EU**: Euraxess, Marie Curie, Erasmus+, Horizon Europe, EIC, DAAD, Fulbright
- **Jobs**: Kariera.gr, LinkedIn, EURES, EU Institutions, NATO, CERN, ESA
- **Remote**: We Work Remotely, Y Combinator, Techstars

Add your own sources by editing `data/sources.yaml`.

---

## How the learning system works

1. **Add goals** → system extracts keywords and raises priority for matching opportunity categories
2. **Watch / Act / Skip** on opportunities → adjusts category weights in your profile
3. **Every morning run** → profile auto-updates based on accumulated behavior
4. **Over time** → opportunities shown become increasingly relevant to you

---

## Project structure
```
life-admin-dashboard/
├── app/
│   ├── main.py              # FastAPI entry point
│   ├── database.py          # SQLite models
│   ├── config.py            # Settings loader
│   ├── collectors/          # Web scrapers + RSS
│   ├── routes/              # Dashboard, opportunities, feedback, goals, todos
│   ├── services/            # Scoring, profile updates, calendar
│   └── templates/           # Jinja2 HTML templates
├── data/
│   ├── profile.example.json # Profile template
│   ├── sources.yaml         # All opportunity sources
│   └── quotes.json          # Daily quotes
├── scripts/
│   └── run_collectors.py    # Manual collector trigger
├── run.sh                   # Morning startup script
├── setup_autostart.sh       # macOS LaunchAgent setup
├── requirements.txt
└── README.md
```

---

## Roadmap

- [x] Multi-source opportunity collection (60+ sources)
- [x] Profile-based scoring and geo filtering
- [x] Feedback system (Watch / Act / Skip)
- [x] Goal tracker with progress bars
- [x] Daily quote, streak counter, task manager
- [x] Google Calendar integration
- [x] Profile auto-learning from behavior
- [ ] Claude AI scoring for high-value opportunities
- [ ] Weekly review page
- [ ] Decisions log (decisions.md)
- [ ] Mobile-responsive layout
- [ ] Multi-user support

---

## License

MIT — free to use and modify.

---

*Built as a personal productivity tool and portfolio project.*
