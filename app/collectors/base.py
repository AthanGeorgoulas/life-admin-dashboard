import hashlib, re, requests
from abc import ABC, abstractmethod
from datetime import date, datetime
from bs4 import BeautifulSoup
from app.config import HEADERS, REQUEST_TIMEOUT, FETCH_DESCRIPTIONS, DESC_MAX_LENGTH
import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

MONTH_MAP = {
    "Ιανουαρίου":1,"Φεβρουαρίου":2,"Μαρτίου":3,"Απριλίου":4,
    "Μαΐου":5,"Ιουνίου":6,"Ιουλίου":7,"Αυγούστου":8,
    "Σεπτεμβρίου":9,"Οκτωβρίου":10,"Νοεμβρίου":11,"Δεκεμβρίου":12,
}

def make_id(title, url):
    return hashlib.md5(f"{title}{url}".encode()).hexdigest()

def extract_deadline(text):
    patterns = [
        r"(\d{1,2})[/\-\.](\d{1,2})[/\-\.](\d{2,4})",
        r"(\d{1,2})\s+(Ιανουαρίου|Φεβρουαρίου|Μαρτίου|Απριλίου|Μαΐου|Ιουνίου|Ιουλίου|Αυγούστου|Σεπτεμβρίου|Οκτωβρίου|Νοεμβρίου|Δεκεμβρίου)\s+(\d{4})",
    ]
    for pattern in patterns:
        m = re.search(pattern, text, re.IGNORECASE)
        if m:
            try:
                g = m.groups()
                if g[1] in MONTH_MAP:
                    dt = date(int(g[2]), MONTH_MAP[g[1]], int(g[0]))
                else:
                    d, mo, y = int(g[0]), int(g[1]), int(g[2])
                    if y < 100: y += 2000
                    dt = date(y, mo, d)
                if dt >= date.today(): return dt.isoformat()
            except: pass
    return ""

def fetch_description(url):
    if not FETCH_DESCRIPTIONS: return ""
    try:
        r = requests.get(url, headers=HEADERS, timeout=REQUEST_TIMEOUT, verify=False)
        r.encoding = r.apparent_encoding
        soup = BeautifulSoup(r.text, "html.parser")
        candidates = []
        for attr in [("name","description"),("property","og:description")]:
            tag = soup.find("meta", attrs={attr[0]: attr[1]})
            if tag and tag.get("content","").strip():
                candidates.append(tag["content"].strip())
        for sel in ["article p",".content p","main p","p"]:
            tag = soup.select_one(sel)
            if tag:
                txt = tag.get_text(strip=True)
                if len(txt) > 50: candidates.append(txt); break
        if candidates:
            best = max(candidates, key=len)
            best = re.sub(r'\s+',' ',best).strip()
            return best[:DESC_MAX_LENGTH] + ("…" if len(best) > DESC_MAX_LENGTH else "")
    except: pass
    return ""

def make_opportunity(title, url, source_name, category, geography,
                     keyword_score=0, matched_keywords=None,
                     description="", raw_text="", deadline="", is_upcoming_flag=False):
    return {
        "id": make_id(title, url),
        "title": title, "description": description, "raw_text": raw_text,
        "category": category, "source": source_name, "source_url": url,
        "geography": geography, "deadline": deadline,
        "is_upcoming": is_upcoming_flag,
        "discovered_at": datetime.utcnow(),
        "status": "new",
        "geo_match": 0.0, "profile_match": 0.0,
        "keyword_score": keyword_score,
        "matched_keywords": ",".join(matched_keywords or []),
        "claude_scored": False,
    }

class BaseCollector(ABC):
    def __init__(self, source, profile):
        self.source   = source
        self.profile  = profile
        self.name     = source["name"]
        self.url      = source["url"]
        self.base_url = source.get("base_url","")
        self.category = source["category"]
        self.geography = source.get("geography","GR")
        self.selector = source.get("selector","a")
        prefs = profile.get("opportunity_preferences",{})
        self.keywords_high    = prefs.get("keywords_high",[])
        self.keywords_medium  = prefs.get("keywords_medium",[])
        self.keywords_exclude = prefs.get("keywords_exclude",[])
        self.keywords_upcoming = ["προσεχώς","σύντομα","ανακοίνωση","upcoming","coming soon"]

    def score_text(self, text):
        t = text.lower(); score = 0; matched = []
        for kw in self.keywords_exclude:
            if str(kw).lower() in t: return -1, []
        for kw in self.keywords_high:
            if str(kw).lower() in t: score += 10; matched.append(str(kw))
        for kw in self.keywords_medium:
            if str(kw).lower() in t: score += 5; matched.append(str(kw))
        return score, matched

    def normalize_url(self, href):
        if not href: return ""
        if href.startswith("http"): return href
        if href.startswith("//"): return "https:" + href
        if href.startswith("/"): return self.base_url + href
        return self.base_url + "/" + href

    @abstractmethod
    def collect(self): pass

class WebCollector(BaseCollector):
    def collect(self):
        results = []
        try:
            r = requests.get(self.url, headers=HEADERS, timeout=REQUEST_TIMEOUT, verify=False)
            r.encoding = r.apparent_encoding
            soup = BeautifulSoup(r.text, "html.parser")
            seen_urls = set()
            for selector in [s.strip() for s in self.selector.split(",")]:
                for tag in soup.select(selector):
                    title = tag.get_text(strip=True)
                    href  = self.normalize_url(tag.get("href",""))
                    if not title or len(title) < 10: continue
                    if not href or href in seen_urls: continue
                    seen_urls.add(href)
                    score, matched = self.score_text(title)
                    if score <= 0: continue
                    deadline = extract_deadline(title)
                    upcoming = any(str(kw).lower() in title.lower() for kw in self.keywords_upcoming)
                    opp = make_opportunity(
                        title=title, url=href, source_name=self.name,
                        category=self.category, geography=self.geography,
                        keyword_score=score, matched_keywords=matched,
                        deadline=deadline, is_upcoming_flag=upcoming,
                    )
                    results.append(opp)
        except Exception as e:
            print(f"[ERROR] {self.name}: {e}")
        return sorted(results, key=lambda x: -x["keyword_score"])
