"""Build TVBox warehouse indexes from approved configuration URLs and owner-enabled candidates."""
import json
from urllib.parse import urlsplit

def warehouse(sources, candidates=()):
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
    for candidate in candidates:
        if not candidate.get("enabled"):
            continue
        url = candidate.get("url", "")
        if urlsplit(url).scheme not in ("http", "https") or url in seen:
            continue
        seen.add(url)
        entries.append({"name": candidate.get("name", "TVBox candidate"), "url": url})
    return {"urls": entries}

def render(sources, candidates=()):
    return json.dumps(warehouse(sources, candidates), ensure_ascii=False, indent=2)
