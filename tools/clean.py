"""Turns the text of a beehiiv issue into plain, safe HTML for our own pages.

Only the tags below get through. Scripts, styles and beehiiv's own layout are dropped.
"""
import html, json, re, sys, urllib.request
from html.parser import HTMLParser
from urllib.parse import unquote, urlsplit

VOID = {"img", "br", "hr", "input", "meta", "link", "source", "path", "area", "col", "embed", "wbr"}
KEEP = {"p", "strong", "em", "ul", "ol", "li", "h2", "h3", "h4", "h5", "blockquote"}
BEEHIIV = "thetailgate.beehiiv.com"


def cf_email(code):
    b = bytes.fromhex(code)
    return unquote(bytes(x ^ b[0] for x in b[1:]).decode("utf-8", "replace"))


def target(href):
    """Cleaned link, or None if it leads nowhere."""
    if "email-protection#" in href:
        return "mailto:" + cf_email(href.split("#")[1])
    href = href.strip()
    if href.startswith("mailto:"):
        return href
    try:
        u = urlsplit(href)
    except ValueError:
        return None
    if u.scheme not in ("http", "https") or "." not in u.netloc or " " in href:
        return None
    if u.netloc == BEEHIIV:
        m = re.match(r"/p/([\w-]+)", u.path)
        return f"/ausgaben/{m[1]}/" if m else "/teilen/" if u.path in ("/subscribe", "/recommendations") else "/"
    if u.netloc in ("thetailgate.de", "www.thetailgate.de"):
        return u.path or "/"
    return href


def image_size(src, known):
    if src in known:
        return known[src]
    try:
        req = urllib.request.Request(src.replace("format=auto", "format=json"), headers={"User-Agent": "Mozilla/5.0"})
        d = json.loads(urllib.request.urlopen(req, timeout=30).read())
        return int(d["width"]), int(d["height"])
    except Exception as e:
        print("no size for", src, e, file=sys.stderr)
        return None


class Cleaner(HTMLParser):
    def __init__(self, sizes):
        super().__init__()
        self.sizes, self.out, self.stack, self.on, self.mute = sizes, [], [], False, 0

    def handle_starttag(self, tag, attrs):
        a = {k: v or "" for k, v in attrs}
        if not self.on:
            if a.get("id") == "content-blocks":
                self.on, self.stack = True, [""]
            return
        css, style, close = a.get("class", ""), a.get("style", ""), ""
        if tag == "br":
            self.out.append("<br>")
        elif tag == "img" and not self.mute:
            self.image(a)
        if tag in VOID:
            return
        if tag in ("h1", "script", "style", "svg"):  # h1 is the newsletter's own masthead
            self.mute += 1
            close = "mute"
        elif "__cf_email__" in css and a.get("data-cfemail"):
            self.text(cf_email(a["data-cfemail"]))
            self.mute += 1
            close = "mute"
        elif self.mute:
            pass
        elif tag == "div" and (share := re.match(r"width:(?!100)(\d+)(?:\.\d+)?%", style)):  # a column; the div around it is the row
            if self.stack[-1] == "":
                self.out.append('<div class="cols three">' if int(share[1]) < 40 else '<div class="cols">')
                self.stack[-1] = "</div>"
            self.out.append('<div class="col">')
            close = "</div>"
        elif "imageBlock" in css:
            self.out.append("<figure>")
            close = "</figure>"
        elif tag == "small" and "figcaption" in css:
            self.out.append("<figcaption>")
            close = "</figcaption>"
        elif tag == "a":
            href = target(a.get("href", ""))
            if href:
                cls = ' class="btn"' if "border-style" in style else ""
                ext = ' target="_blank" rel="noopener"' if href.startswith("http") else ""
                self.out.append(f'<a href="{html.escape(href)}"{cls}{ext}>')
                close = "</a>"
        elif tag in KEEP and not (tag == "p" and "</figcaption>" in self.stack):
            self.out.append(f'<{tag} class="c">' if "--text-align:center" in style else f"<{tag}>")
            close = f"</{tag}>"
        self.stack.append(close)

    def handle_endtag(self, tag):
        if not self.on or tag in VOID:
            return
        close = self.stack.pop()
        if close == "mute":
            self.mute -= 1
        else:
            self.out.append(close)
        if not self.stack:
            self.on = False

    def handle_data(self, data):
        if self.on and not self.mute:
            self.text(data)

    def text(self, data):
        self.out.append(html.escape(data, quote=False))

    def image(self, a):
        src = a.get("src", "")
        if not src.startswith("https://media.beehiiv.com/"):
            return
        if re.search(r"logo[^/]*$", src, re.I) and re.search(r"(?:^|;)\s*width:[1-4]\d%", a.get("style", "")):
            self.out.append('<img class="sig" src="/img/logo-royal.png" alt="The Tailgate" width="582" height="298" loading="lazy">')
            return
        if "width=" not in src:
            src = src.replace("fit=scale-down,", "fit=scale-down,width=1200,", 1)
        size, share = image_size(src, self.sizes), re.search(r"(?:^|;)\s*width:(\d+)%", a.get("style", ""))
        dim = f' width="{size[0]}" height="{size[1]}"' if size else ""
        narrow = f' style="width:{share[1]}%"' if share and int(share[1]) < 100 else ""
        self.out.append(f'<img src="{html.escape(src)}" alt="{html.escape(a.get("alt", ""))}"{dim}{narrow} loading="lazy">')


def known_sizes(fragment):
    return {html.unescape(s): (int(w), int(h)) for s, w, h in re.findall(r'<img src="([^"]+)" alt="[^"]*" width="(\d+)" height="(\d+)"', fragment)}


def clean(page, title, old=""):
    c = Cleaner(known_sizes(old))
    c.feed(page)
    s = "".join(c.out)
    for tag in ("strong", "em"):
        s = re.sub(rf"</{tag}>(\s*)<{tag}>", r"\1", s)
    for _ in range(4):  # empty leftovers, from the inside out
        s = re.sub(r"<(strong|em|p|li|ul|ol|h[2-5]|figcaption|figure|a)(?: [^>]*)?>(?:\s|&nbsp;|\xa0|<br>)*</\1>", "", s)
    s = re.sub(r'<div class="col">\s*</div>', "", s)
    s = re.sub(r'<div class="cols(?: three)?">\s*</div>', "", s)
    s = re.sub(r"<li><p>((?:(?!</?p>).)*)</p></li>", r"<li>\1</li>", s, flags=re.S)
    s = re.sub(rf"<figcaption>\s*{re.escape(html.escape(title, quote=False))}\s*</figcaption>", "", s, count=1)
    return re.sub(r"(</(?:p|ul|ol|h[2-5]|figure|blockquote|div)>|<div class=\"cols?(?: three)?\">)", r"\1\n", s).strip() + "\n"
