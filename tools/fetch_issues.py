"""Updates issues.json (newest first) and issues/<name>.html (the texts) from beehiiv's public pages.

Known issues are kept; only new ones and the latest few (title fixes) are loaded.
"""
import html, json, re, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from clean import clean

BASE = "https://thetailgate.beehiiv.com"
FILE = Path(__file__).with_name("issues.json")
TEXTS = Path(__file__).with_name("issues")
TEXTS.mkdir(exist_ok=True)


# Title photo replaced on the website (wrong one in the sent issue): file in img/, alt text, width, height
PHOTO = {"week-14-preview-8e42": ("week-14-preview.jpg", "Georgias Nate Frazier im SEC Championship Game 2024 gegen Texas", 1600, 1066)}


def own_photo(slug, text):
    if slug not in PHOTO:
        return text
    name, alt, w, h = PHOTO[slug]
    return re.sub(r'<img src="[^"]+"[^>]*>', f'<img src="/img/{name}" alt="{alt}" width="{w}" height="{h}" loading="lazy">', text, count=1)


def text_file(url):
    return TEXTS / (url.rsplit("/", 1)[1] + ".html")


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
        raise SystemExit("Title or date missing: " + url)
    old = text_file(url).read_text(encoding="utf-8") if text_file(url).exists() else ""
    text = own_photo(url.rsplit("/", 1)[1], clean(page, found["title"], old))
    if len(re.sub(r"<[^>]+>", "", text)) < 300:
        raise SystemExit("Hardly any text found: " + url)
    text_file(url).write_text(text, encoding="utf-8")
    return found


old = json.loads(FILE.read_text(encoding="utf-8"))
known = {i["url"]: {k: i[k] for k in ("url", "title", "sub", "date")} for i in old}
urls = list(dict.fromkeys(re.findall(r"<loc>(%s/p/[\w-]+)</loc>" % re.escape(BASE), get(BASE + "/sitemap.xml"))))
if len(urls) < len(old) - 3:
    sys.exit(f"Sitemap lists only {len(urls)} issues, expected about {len(old)}. Nothing changed.")
reload = {i["url"] for i in old[:4]}
load = [u for u in urls if u not in known or u in reload or not text_file(u).exists()]
with ThreadPoolExecutor(6) as pool:
    fresh = dict(zip(load, pool.map(issue, load)))
issues = [fresh.get(u) or known[u] for u in urls]
for gone in set(TEXTS.glob("*.html")) - {text_file(u) for u in urls}:
    gone.unlink()
issues.sort(key=lambda i: (i["date"], i["url"]), reverse=True)
FILE.write_text(json.dumps(issues, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print(len(issues), "issues, new:", [i["title"] for i in issues if i["url"] not in known] or "none")
