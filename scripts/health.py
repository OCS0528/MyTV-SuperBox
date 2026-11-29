"""Bounded manifest checks for approved public HTTPS stream hosts."""
import time
import urllib.request
from urllib.parse import urlsplit

def probe(url, allowed_hosts):
    parsed = urlsplit(url)
    if parsed.scheme != "https" or parsed.hostname not in allowed_hosts or parsed.username or parsed.password or parsed.port not in (None, 443):
        return {"status":"not_checked"}
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *args, **kwargs):
            return None
    start = time.monotonic()
    try:
        request = urllib.request.Request(url, headers={"User-Agent":"MyTV-SuperBox/0.1"})
        with urllib.request.build_opener(NoRedirect()).open(request, timeout=8) as response:
            content = response.read(65536)
        valid = content.lstrip().startswith(b"#EXTM3U") and b"#EXT-X-" in content
        return {"status":"manifest_reachable" if valid else "not_hls_manifest","seconds":round(time.monotonic()-start,3)}
    except Exception as error:
        return {"status":"unreachable","error":type(error).__name__}
