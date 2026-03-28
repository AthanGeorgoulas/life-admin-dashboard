"""
rss_collector.py
Μαζεύει ευκαιρίες από RSS feeds.
Πιο αξιόπιστο από scraping — δεν σπάει με αλλαγές στο HTML.
"""

import requests
import xml.etree.ElementTree as ET
from datetime import datetime
from app.collectors.base import BaseCollector, make_opportunity, extract_deadline
from app.config import HEADERS, REQUEST_TIMEOUT


class RSSCollector(BaseCollector):
    """Collector για RSS/Atom feeds."""

    def collect(self) -> list[dict]:
        results = []
        try:
            r = requests.get(
                self.url, headers=HEADERS,
                timeout=REQUEST_TIMEOUT, verify=False
            )
            r.encoding = r.apparent_encoding
            root = ET.fromstring(r.content)

            # Handle both RSS 2.0 and Atom
            ns = {"atom": "http://www.w3.org/2005/Atom"}

            # RSS 2.0
            items = root.findall(".//item")
            # Atom
            if not items:
                items = root.findall(".//atom:entry", ns)

            for item in items:
                # Title
                title_el = item.find("title")
                if title_el is None:
                    title_el = item.find("atom:title", ns)
                title = title_el.text.strip() if title_el is not None and title_el.text else ""

                if not title or len(title) < 10:
                    continue

                # URL
                link_el = item.find("link")
                if link_el is None:
                    link_el = item.find("atom:link", ns)
                url = ""
                if link_el is not None:
                    url = link_el.text or link_el.get("href", "")
                if not url:
                    continue
                url = url.strip()

                # Description
                desc_el = item.find("description") or item.find("atom:summary", ns)
                description = ""
                if desc_el is not None and desc_el.text:
                    # Strip HTML tags
                    import re
                    description = re.sub(r"<[^>]+>", "", desc_el.text).strip()[:300]

                # Score
                score, matched = self.score_text(title + " " + description)
                if score <= 0:
                    continue

                deadline = extract_deadline(title + " " + description)

                opp = make_opportunity(
                    title=title, url=url,
                    source_name=self.name,
                    category=self.category,
                    geography=self.geography,
                    keyword_score=score,
                    matched_keywords=matched,
                    description=description,
                    deadline=deadline,
                )
                results.append(opp)

        except Exception as e:
            print(f"[RSS ERROR] {self.name}: {e}")

        return sorted(results, key=lambda x: -x["keyword_score"])
