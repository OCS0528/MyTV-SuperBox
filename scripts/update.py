"""Generate subscriptions from explicitly approved public M3U sources."""
import json
import pathlib
import urllib.request
import urllib.parse
import datetime
import time
import re
import ipaddress
import hashlib
try:
    from .tvbox import render
    from .health import probe
except ImportError:
    from tvbox import render
    from health import probe

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "docs"
OUT.mkdir(exist_ok=True)

def parse_m3u(body):
    if not body.lstrip().startswith("#EXTM3U"):
        raise ValueError("Not an M3U playlist")
    if "#EXT-X-" in body:
        raise ValueError("HLS media manifest, not a channel list")
    pending = None
    for line in body.splitlines():
        line = line.strip()
        if line.startswith("#EXTINF:"):
            pending = line
        elif line and not line.startswith("#"):
            if pending and urllib.parse.urlsplit(line).scheme in ("http", "https"):
                yield pending, line
            pending = None

def fetch(url):
    if urllib.parse.urlsplit(url).scheme != "https":
        raise ValueError("HTTPS required for source")
    req = urllib.request.Request(url, headers={"User-Agent": "MyTV-SuperBox/0.1"})
    start = time.monotonic()
    with urllib.request.urlopen(req, timeout=20) as response:
        data = response.read(4_000_001)
    if len(data) > 4_000_000:
        raise ValueError("Playlist too large")
    return data.decode("utf-8-sig"), round(time.monotonic()-start, 2)

def write(name, content):
    target = OUT / name
    temp = target.with_suffix(target.suffix+".tmp")
    temp.write_text(content, encoding="utf-8")
    temp.replace(target)

def classify(rows):
    groups = {}
    for url, info in rows.items():
        match = re.search(r'tvg-country="([^"]+)"', info)
        if match:
            for country in re.split(r'[,;]', match.group(1)):
                country = country.strip().upper()
                if re.fullmatch(r'[A-Z]{2}', country):
                    groups.setdefault(country.lower(), {})[url] = info
        try:
            ip = ipaddress.ip_address(urllib.parse.urlsplit(url).hostname)
            groups.setdefault("ipv"+str(ip.version), {})[url] = info
        except (ValueError, TypeError):
            pass
    return groups

def playlist(rows):
    return "#EXTM3U\n"+"\n".join(info+"\n"+url for url,info in rows.items())+"\n"

def vod_catalog(rows, report):
    items = []
    for url, info in rows.items():
        # Locate the first comma outside quoted attribute values.
        parts = re.split(r',(?=(?:[^"]*"[^"]*")*[^"]*$)', info, maxsplit=1)
        attrs = dict(re.findall(r'([\w-]+)="([^"]*)"', parts[0]))
        items.append({
            "id": hashlib.sha256(url.encode()).hexdigest()[:24],
            "title": parts[1].strip() if len(parts)>1 else attrs.get("tvg-name", ""),
            "category": attrs.get("group-title", "Unclassified"),
            "poster": attrs.get("tvg-logo", ""),
            "url": url,
            "attributes": attrs,
            "original": info
        })
    return {"schema":"mytv-vod-1","count":len(items),"sources":report,"items":items}

def update_vod(sources):
    rows, report = {}, []
    for source in sources:
        if not source.get("enabled") or not source.get("permission") or source.get("format") != "vod":
            continue
        try:
            body, elapsed = fetch(source["url"])
            entries = list(parse_m3u(body))
            if not entries:
                raise ValueError("Empty VOD playlist")
            for info, url in entries:
                rows.setdefault(url, info)
            report.append({"name":source["name"],"status":"playlist_received","count":len(entries),"seconds":elapsed,"credits":source["permission"]})
        except Exception as error:
            report.append({"name":source["name"],"status":"failed","error":type(error).__name__})
    published = bool(rows) and all(r["status"]=="playlist_received" for r in report)
    if published:
        write("vod.m3u", playlist(rows))
        write("vod.json", json.dumps(vod_catalog(rows, report), ensure_ascii=False, indent=2)+"\n")
    return {"published":published,"count":len(rows),"sources":report}

def main():
    config = json.loads((ROOT / "config/sources.json").read_text(encoding="utf-8"))
    candidates = json.loads((ROOT / "config/candidates.json").read_text(encoding="utf-8"))
    vod = update_vod(config["sources"])
    rows = {}
    report = []
    write("multi.json", render(config["sources"], candidates.get("records", []))+"\n")
    for source in config["sources"]:
        if not source.get("enabled") or not source.get("permission") or source.get("format", "m3u") != "m3u":
            continue
        try:
            body, elapsed = fetch(source["url"])
            entries = list(parse_m3u(body))
            if not entries:
                raise ValueError("Empty playlist")
            for info, url in entries:
                rows.setdefault(url, info)
            report.append({"name":source["name"],"status":"playlist_received","count":len(entries),"seconds":elapsed})
        except Exception as error:
            report.append({"name":source["name"],"status":"failed","error":type(error).__name__})
    # Do not overwrite prior good output on partial or complete failures.
    published = bool(rows) and all(r["status"]=="playlist_received" for r in report)
    health = []
    reachable = {}
    for url, info in list(rows.items())[:20]:
        result = probe(url, {"voa-ingest.akamaized.net"})
        health.append({"name":info.rsplit(",",1)[-1], **result})
        if result["status"] == "manifest_reachable":
            reachable[url] = info
    if published:
        write("verified.m3u", playlist(reachable))
    write("health.json", json.dumps(health, ensure_ascii=False, indent=2)+"\n")
    categories = {}
    if published:
        for group, entries in classify(rows).items():
            write(group+".m3u", playlist(entries))
            categories[group] = len(entries)
        write("categories.json", json.dumps(categories, indent=2)+"\n")
        write("live.m3u", "#EXTM3U\n"+"\n".join(info+"\n"+url for url,info in rows.items())+"\n")
        write("live.txt", "\n".join(info.rsplit(",",1)[-1].replace(",", " ") + "," + url for url,info in rows.items())+"\n")
    write("status.json", json.dumps({"updated_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),"published":published,"unique_urls":len(rows),"sources":report,"categories":categories,"health":health,"verified_count":len(reachable),"vod":vod,"pending":config.get("pending",[]),"note":"Manifest checks are not playback tests. Only approved hosts are probed."},ensure_ascii=False,indent=2)+"\n")

if __name__ == "__main__":
    main()
