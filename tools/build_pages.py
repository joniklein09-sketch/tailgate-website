"""Builds everything that is generated: the latest issues on the home page, /en/,
the archive, a page for every issue and the "you're in" pages.

python3 tools/fetch_issues.py   loads new issues from beehiiv
python3 tools/build_pages.py    rebuilds the pages

GitHub runs both every two hours (.github/workflows/issues.yml).
Style, header and footer come from the home pages, so they always match.
"""
import html, re, shutil, subprocess, sys
from pathlib import Path

from issues import cards, load, long, short

SITE = Path(__file__).resolve().parent.parent
home = (SITE / "index.html").read_text(encoding="utf-8")
home, n = re.subn(r"(<!-- latest issues.*?-->\n).*?(\n<!-- /latest issues -->)", lambda m: m[1] + cards("de") + m[2], home, flags=re.S)
if n != 1:
    sys.exit("Markers for the latest issues not found")
(SITE / "index.html").write_text(home, encoding="utf-8")
subprocess.run([sys.executable, str(SITE / "tools/build_en.py")], check=True)

CSS = """
.page { padding: clamp(48px, 7vw, 96px) 0 clamp(72px, 10vw, 128px); min-height: 62vh; }
.page h1 { font-size: clamp(52px, 8vw, 120px); color: var(--blue); margin: 8px 0 18px; }
.page .intro { font-size: 19px; color: #3d4659; max-width: 560px; }
.season { margin-top: clamp(44px, 6vw, 72px); }
.season h2 { font-size: 30px; color: var(--navy); padding-bottom: 14px; border-bottom: 2px solid var(--blue); }
.list { list-style: none; }
.list a { display: grid; grid-template-columns: 92px minmax(0, 300px) minmax(0, 1fr) 24px; gap: 8px 24px; align-items: center; padding: 18px 0; border-bottom: 1px solid var(--rule); transition: color .2s; }
.list time { font-size: 14px; font-weight: 600; color: var(--grey); }
.list b { font: 400 25px/1.15 Anton, Impact, sans-serif; text-transform: uppercase; color: var(--navy); transition: color .2s; }
.list span { color: var(--grey); font-size: 16px; line-height: 1.4; }
.list svg { width: 20px; height: 20px; color: var(--blue); transition: transform .25s var(--ease); }
.list a:hover b { color: var(--blue); }
.list a:hover svg { transform: translateX(4px); }
.cta { margin-top: clamp(44px, 6vw, 72px); }
.in { text-align: center; display: grid; place-items: center; }
.in .ok { width: 84px; height: 84px; border-radius: 50%; background: var(--blue); display: grid; place-items: center; margin-bottom: 26px; animation: pop .55s cubic-bezier(.2,.9,.25,1.25) both; }
.in .ok svg { width: 40px; height: 40px; stroke-dasharray: 30; animation: tickin .4s .35s ease-out both; }
.in .intro { margin: 0 auto; }
.in .acts { display: flex; gap: 12px; flex-wrap: wrap; justify-content: center; margin: 34px 0 40px; }
.in .tip { font-size: 15px; color: var(--grey); max-width: 460px; }
@keyframes pop { from { transform: scale(.4); opacity: 0; } }
@keyframes tickin { from { stroke-dashoffset: 30; } to { stroke-dashoffset: 0; } }
.read { max-width: 720px; margin: 0 auto; }
.read .back { font-weight: 600; font-size: 15px; color: var(--blue); }
.read .back:hover { text-decoration: underline; }
.read header { margin: 34px 0 clamp(28px, 4vw, 44px); }
.read h1 { font-size: clamp(50px, 8vw, 96px); margin: 8px 0 12px; }
.read .when { color: var(--grey); font-size: 15px; font-weight: 600; margin-top: 14px; }
.text { font-size: 18px; line-height: 1.65; color: #232c3d; overflow-wrap: anywhere; }
.text > * + * { margin-top: 20px; }
.text h2 { font: 400 clamp(34px, 5vw, 48px)/1.1 Anton, Impact, sans-serif; text-transform: uppercase; color: var(--blue); margin-top: 8px; overflow-wrap: break-word; }
.text h5 { font-size: 13px; font-weight: 800; letter-spacing: .12em; text-transform: uppercase; color: var(--grey); margin-top: 64px; padding-top: 28px; border-top: 1px solid var(--rule); }
.text h3 { font-size: 23px; line-height: 1.3; font-weight: 800; color: var(--navy); margin-top: 36px; text-transform: none; }
.text h4 { font-size: 19px; line-height: 1.35; font-weight: 700; color: var(--navy); margin-top: 28px; }
.text strong { color: var(--navy); }
.text h2 strong { color: inherit; font-weight: inherit; }
.text ul, .text ol { padding-left: 22px; }
.text li + li { margin-top: 12px; }
.text li > ul { margin-top: 12px; }
.text li::marker { color: var(--blue); }
.text a:not(.btn) { color: var(--blue); text-decoration: underline; text-underline-offset: 3px; text-decoration-thickness: 1px; }
.text a:not(.btn):hover { text-decoration-thickness: 2px; }
.text figure { margin-top: 28px; }
.text img { width: 100%; height: auto; border-radius: 4px; margin: 0 auto; background: var(--mist); }
.text figcaption { font-size: 14px; color: var(--grey); text-align: center; margin-top: 8px; }
.text .c { text-align: center; }
.text .sig { width: 120px; background: none; border-radius: 0; }
.text .cols { display: grid; grid-template-columns: 1fr 1fr; gap: 28px; margin-top: 28px; }
.text .col { min-width: 0; font-size: 16px; line-height: 1.6; }
.text .col > * + * { margin-top: 14px; }
.text .col > :first-child { margin-top: 0; }
.text .col figcaption { font-size: 13px; }
.text .col:only-child:not(:has(img)) { grid-column: 1 / -1; font-size: inherit; line-height: inherit; }
.text > .btn { display: flex; width: fit-content; margin-left: auto; margin-right: auto; }
.join { background: var(--blue); color: #fff; border-radius: 6px; padding: clamp(28px, 5vw, 44px); margin-top: 64px; text-align: center; }
.join h2 { font-size: clamp(34px, 5vw, 50px); }
.join p { margin: 8px 0 22px; }
.near { display: flex; justify-content: space-between; gap: 24px; margin-top: 36px; font-weight: 600; color: var(--blue); }
.near a:hover { text-decoration: underline; }
.near .new { margin-left: auto; text-align: right; }
@media (max-width: 667px) {
  .text .cols { grid-template-columns: 1fr; }
  .text .col { font-size: inherit; line-height: inherit; }
}
@media (max-width: 760px) {
  .list a { grid-template-columns: minmax(0, 1fr) 24px; gap: 3px 16px; }
  .list time, .list b, .list span { grid-column: 1; }
  .list svg { grid-column: 2; grid-row: 1 / span 3; }
}
@media (prefers-reduced-motion: reduce) { .in .ok, .in .ok svg { animation: none !important; } }
"""
ARROW = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg>'
CHECK = '<div class="ok"><svg viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg></div>'


def one(pattern, text):
    m = re.findall(pattern, text, flags=re.S)
    if len(m) != 1:
        sys.exit(f"Expected 1 match, found {len(m)}: {pattern}")
    return m[0]


def page(lang, title, desc, main, de_url, en_url, noindex=False, head="", alt=True, own=""):
    home = "/" if lang == "de" else "/en/"
    src = (SITE / ("index.html" if lang == "de" else "en/index.html")).read_text(encoding="utf-8")
    src = re.sub(r'(src="|href="|url\()(?:\.\./)?(img|fonts)/', r"\1/\2/", src)
    style, header, footer = one(r"<style>(.*?)</style>", src), one(r'(<header class="nav".*?</header>)', src), one(r"(<footer>.*?</footer>)", src)
    header = header.replace('href="#top"', f'href="{home}"')
    header = re.sub(r'href="#', f'href="{home}#', header)
    cur = ' aria-current="true"'
    if noindex:  # welcome pages: they have just signed up
        header = re.sub(r'\s*<a class="btn"[^>]*>.*?</a>', "", header)
    switch = (f'<div class="lang" role="group" aria-label="{"Sprache" if lang == "de" else "Language"}"><a href="{de_url}" lang="de" hreflang="de" aria-label="Deutsch"{cur if lang == "de" else ""}>DE</a>'
              f'<a href="{en_url}" lang="en" hreflang="en" aria-label="English"{cur if lang == "en" else ""}>EN</a></div>')
    header = re.sub(r'<div class="lang".*?</div>', switch, header, flags=re.S)
    footer = re.sub(r'href="(?:\.\./)?(impressum|datenschutz)\.html"', r'href="/\1.html"', footer)
    footer = footer.replace('href="ausgaben/"', 'href="/ausgaben/"').replace('href="issues/"', 'href="/en/issues/"')
    own = own or (de_url if lang == "de" else en_url).split("#")[0]
    tags = '<meta name="robots" content="noindex">' if noindex else (
        f'<link rel="canonical" href="https://thetailgate.de{own}">') + ("" if noindex or not alt else f'\n<link rel="alternate" hreflang="de" href="https://thetailgate.de{de_url}">\n'
        f'<link rel="alternate" hreflang="en" href="https://thetailgate.de{en_url}">')
    return f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
{head}<title>{title}</title>
<meta name="description" content="{desc}">
{tags}
<meta name="theme-color" content="#0008ff">
<link rel="icon" type="image/png" href="/img/favicon-blau.png">
<link rel="preload" href="/fonts/anton-latin.woff2" as="font" type="font/woff2" crossorigin>
<style>{style}{CSS}</style>
</head>
<body>

{header}

<main class="page"><div class="wrap">
{main}
</div></main>

{footer}
</body>
</html>
"""


def write(path, text):
    out = SITE / path / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    print("built", out.relative_to(SITE))


seasons = {}
for i in load():
    d = i["date"]
    seasons.setdefault(d.year if d.month > 6 else d.year - 1, []).append(i)


def archive(lang):
    out = []
    for year, rows in seasons.items():
        out.append(f'<section class="season"><h2 class="h">{"Saison" if lang == "de" else "Season"} {year}</h2>\n<ul class="list">')
        for i in rows:
            out.append(f'<li><a href="/ausgaben/{i["slug"]}/"><time datetime="{i["date"]}">{short(i["date"], lang)}</time><b>{html.escape(i["title"])}</b><span{"" if lang == "de" else " lang=de"}>{html.escape(i["sub"])}</span>{ARROW}</a></li>')
        out.append("</ul></section>")
    return "\n".join(out)


A = ("/ausgaben/", "/en/issues/")
write("ausgaben", page("de", "Alle Ausgaben | The Tailgate", "Alle Ausgaben von The Tailgate, deinem College Football Briefing auf Deutsch.", f"""<span class="label">Archiv</span>
<h1 class="h">Alle Ausgaben</h1>
<p class="intro">Jeder Recap, jede Preview, jedes Drama. Such dir was aus und lies los.</p>
{archive("de")}
<div class="cta"><a class="btn" href="/#abo">Gratis anmelden</a></div>""", *A))
write("en/issues", page("en", "All issues | The Tailgate", "Every issue of The Tailgate, your college football briefing in German.", f"""<span class="label">Archive</span>
<h1 class="h">All issues</h1>
<p class="intro">Every recap, every preview, all the drama. Pick one and start reading. All issues are in German.</p>
{archive("en")}
<div class="cta"><a class="btn" href="/en/#abo">Sign up free</a></div>""", *A))

rows = load()
for k, i in enumerate(rows):
    text = (SITE / "tools/issues" / (i["slug"] + ".html")).read_text(encoding="utf-8")
    title, sub, d = html.escape(i["title"]), html.escape(i["sub"]), i["date"]
    minutes = max(1, round(len(re.sub(r"<[^>]+>", " ", text).split()) / 200))
    near = "".join(f'<a{cls} href="/ausgaben/{n["slug"]}/">{label}</a>' for n, label, cls in (
        (rows[k + 1] if k + 1 < len(rows) else None, "← Ältere Ausgabe", ""), (rows[k - 1] if k else None, "Neuere Ausgabe →", ' class="new"')) if n)
    own = f'/ausgaben/{i["slug"]}/'
    head = (f'<meta property="og:title" content="{title} | The Tailgate">\n<meta property="og:description" content="{sub or "College Football auf Deutsch"}">\n'
            f'<meta property="og:image" content="https://thetailgate.de/img/{i["photo"]}.jpg">\n<meta property="og:url" content="https://thetailgate.de{own}">\n')
    write(f'ausgaben/{i["slug"]}', page("de", f"{title} vom {long(d, 'de')} | The Tailgate", sub or f"{title}: College Football auf Deutsch.", f"""<article class="read">
<a class="back" href="/ausgaben/">← Alle Ausgaben</a>
<header>
<span class="label">{i["kind"]}</span>
<h1 class="h">{title}</h1>
{f'<p class="intro">{sub}</p>' if sub else ""}
<p class="when"><time datetime="{d}">{long(d, "de")}</time> · {minutes} Min. Lesezeit</p>
</header>
<div class="text">
{text}</div>
<div class="join"><h2 class="h">Nächste Ausgabe gratis</h2><p>Jeden Montag und Freitag in deiner Inbox.</p><a class="btn white" href="/#abo">Gratis anmelden</a></div>
<nav class="near" aria-label="Weitere Ausgaben">{near}</nav>
</article>""", own, "/en/issues/", head=head, alt=False))
for folder in (SITE / "ausgaben").iterdir():
    if folder.is_dir() and folder.name not in {i["slug"] for i in rows}:
        shutil.rmtree(folder)

W = ("/willkommen/#de", "/en/welcome/")
# beehiiv sends everyone to the German page. Browsers without German go on to the English one, unless DE was clicked.
JUMP = "<script>if (location.hash !== '#de' && !(navigator.languages || [navigator.language]).some(l => /^de/i.test(l))) location.replace('/en/welcome/');</script>\n"
write("willkommen", page("de", "Du bist drin! | The Tailgate", "Deine Anmeldung ist bestätigt.", f"""<div class="in">{CHECK}
<span class="label">Anmeldung bestätigt</span>
<h1 class="h">Du bist drin!</h1>
<p class="intro">Hat alles geklappt. Ab jetzt landet jeden Montag und Freitag College Football in deiner Inbox.</p>
<div class="acts"><a class="btn" href="/ausgaben/">Schon mal reinlesen</a><a class="btn line" href="https://www.instagram.com/thetailgateee/" target="_blank" rel="noopener">Auf Instagram folgen</a></div>
<p class="tip">Kleiner Tipp: Falls unsere Mail mal im Spam oder unter Werbung landet, zieh sie einmal in deinen Posteingang. Dann verpasst du keine Ausgabe.</p></div>""", *W, noindex=True, head=JUMP))
write("en/welcome", page("en", "You're in! | The Tailgate", "Your signup is confirmed.", f"""<div class="in">{CHECK}
<span class="label">Signup confirmed</span>
<h1 class="h">You're in!</h1>
<p class="intro">That worked. From now on, college football lands in your inbox every Monday and Friday, in German.</p>
<div class="acts"><a class="btn" href="/en/issues/">Start reading</a><a class="btn line" href="https://www.instagram.com/thetailgateee/" target="_blank" rel="noopener">Follow us on Instagram</a></div>
<p class="tip">Quick tip: if one of our emails ends up in spam or promotions, drag it into your inbox once. That way you won't miss an issue.</p></div>""", *W, noindex=True))
