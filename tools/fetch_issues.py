"""Updates issues.json (newest first) from the public beehiiv sitemap.

Known issues are kept; only new ones and the latest few (title fixes) are loaded.
"""
import html, json, re, sys, time, urllib.request
from pathlib import Path

BASE = "https://thetailgate.beehiiv.com"
FILE = Path(__file__).with_name("issues.json")


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    for attempt in range(3):
        try:
            return urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace")
        except Exception:
            if attempt == 2:
                raise
            time.sleep(5)


def meta(page, prop):
    m = re.search(r'<meta (?:property|name)="%s" content="([^"]*)"' % re.escape(prop), page)
    return html.unescape(m.group(1)).strip() if m else ""


def issue(url):
    page = get(url)
    date = re.search(r'"datePublished"\s*:\s*"(\d{4}-\d{2}-\d{2})', page)
    found = {"url": url, "title": meta(page, "og:title"), "sub": meta(page, "og:description"), "date": date.group(1) if date else ""}
    if not (found["title"] and found["date"]):
        sys.exit("Title or date missing: " + url)
    return found


old = json.loads(FILE.read_text(encoding="utf-8"))
known = {i["url"]: {k: i[k] for k in ("url", "title", "sub", "date")} for i in old}
urls = list(dict.fromkeys(re.findall(r"<loc>(%s/p/[\w-]+)</loc>" % re.escape(BASE), get(BASE + "/sitemap.xml"))))
if len(urls) < len(old) - 3:
    sys.exit(f"Sitemap lists only {len(urls)} issues, expected about {len(old)}. Nothing changed.")
reload = {i["url"] for i in old[:4]}
issues = [known[u] if u in known and u not in reload else issue(u) for u in urls]
issues.sort(key=lambda i: (i["date"], i["url"]), reverse=True)
FILE.write_text(json.dumps(issues, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print(len(issues), "issues, new:", [i["title"] for i in issues if i["url"] not in known] or "none")
