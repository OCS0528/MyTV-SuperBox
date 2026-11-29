"""Build TVBox warehouse indexes from explicitly approved configuration URLs."""
import json
from urllib.parse import urlsplit

def warehouse(sources):
    entries = []
    seen = set()
    for s in sources:
        if not s.get("enabled") or not s.get("permission") or s.get("format") != "tvbox":
            continue
        url = s["url"]
        if urlsplit(url).scheme != "https" or url in seen:
            continue
        seen.add(url)
        entries.append({"name": s["name"], "url": url})
    return {"urls": entries}

def render(sources):
    return json.dumps(warehouse(sources), ensure_ascii=False, indent=2)
