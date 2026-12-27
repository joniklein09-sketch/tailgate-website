"""Builds everything that is generated: the latest issues on the home page, /en/,
the archive, a page for every issue and the "you're in" pages.

python3 tools/fetch_issues.py   loads new issues from beehiiv
python3 tools/build_pages.py    rebuilds the pages

GitHub runs both every two hours (.github/workflows/issues.yml).
Style, header and footer come from the home pages, so they always match.
"""
import html, re, shutil, subprocess, sys
from pathlib import Path

from english import english
from issues import cards, link, load, long, longest, short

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
.in #msg { background: var(--mist); color: var(--navy); border-radius: 6px; padding: 18px 22px; margin-bottom: 22px; }
.in button.btn { font-family: inherit; line-height: inherit; }
.in [hidden] { display: none; }
.in .tip { font-size: 15px; color: var(--grey); max-width: 460px; }
@keyframes pop { from { transform: scale(.4); opacity: 0; } }
@keyframes tickin { from { stroke-dashoffset: 30; } to { stroke-dashoffset: 0; } }
.read { max-width: 720px; margin: 0 auto; }
.read .back { font-weight: 600; font-size: 15px; color: var(--blue); }
.read .back:hover { text-decoration: underline; }
.read header { margin: 34px 0 clamp(28px, 4vw, 44px); }
.read header { container-type: inline-size; }
.read h1 { font-size: min(clamp(50px, 8vw, 96px), 200cqi / var(--n, 1)); margin: 8px 0 12px; overflow-wrap: break-word; } /* --n = letters in the longest word */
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
.text .three { grid-template-columns: repeat(3, 1fr); gap: 10px 28px; background: var(--mist); border-radius: 6px; padding: 24px; }
.text .col { min-width: 0; font-size: 16px; line-height: 1.6; }
.text .col > * + * { margin-top: 14px; }
.text .col > :first-child { margin-top: 0; }
/* The watchlist: three columns next to each other, on phones too; the games start on the same line */
.text .three:not(:has(.col > :nth-child(3), .col > :only-child)) .col { display: grid; grid-row: span 2; grid-template-rows: subgrid; }
.text .three:not(:has(.col > :nth-child(3), .col > :only-child)) .col > * { margin-top: 0; }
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
  .text .three { grid-template-columns: repeat(3, 1fr); gap: 8px 12px; padding: 18px 12px; }
  .text .three .col { font-size: 14px; line-height: 1.4; }
}
@media (max-width: 760px) {
  .share .acts { display: grid; width: 260px; }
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
    footer = re.sub(r'href="(legal-notice|privacy)\.html"', r'href="/en/\1.html"', footer)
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
            en = lang == "en" and english(i["slug"])
            out.append(f'<li><a href="/{link(i, lang)}"><time datetime="{i["date"]}">{short(i["date"], lang)}</time><b>{html.escape(i["title"])}</b><span>{html.escape(en[0] if en else i["sub"])}</span>{ARROW}</a></li>')
        out.append("</ul></section>")
    return "\n".join(out)


A = ("/ausgaben/", "/en/issues/")
write("ausgaben", page("de", "Alle Ausgaben | The Tailgate", "Alle Ausgaben von The Tailgate, deinem College Football Briefing auf Deutsch.", f"""<span class="label">Archiv</span>
<h1 class="h">Alle Ausgaben</h1>
<p class="intro">Jeder Recap, jede Preview, jedes Drama. Such dir was aus und lies los.</p>
{archive("de")}
<div class="cta"><a class="btn" href="/#abo">Gratis anmelden</a></div>""", *A))
write("en/issues", page("en", "All issues | The Tailgate", "Every issue of The Tailgate, your college football briefing.", f"""<span class="label">Archive</span>
<h1 class="h">All issues</h1>
<p class="intro">Every recap, every preview, all the drama. Pick one and start reading. {"" if all(english(i["slug"]) for i in load()) else "Some older issues are still in German."}</p>
{archive("en")}
<div class="cta"><a class="btn" href="/en/#abo">Sign up free</a></div>""", *A))

# Everything that differs between the German and the English reading page
WORDS = {
    "de": dict(all="← Alle Ausgaben", old="← Ältere Ausgabe", new="Neuere Ausgabe →", min="Min. Lesezeit", more="Weitere Ausgaben", title="{} vom {}", about="College Football auf Deutsch",
               join="Bock auf mehr?", when="Jeden Montag und Freitag College Football in deiner Inbox. Immer gratis.", sign="Gratis anmelden", home="/", archive="/ausgaben/", share="/teilen/"),
    "en": dict(all="← All issues", old="← Older issue", new="Newer issue →", min="min read", more="More issues", title="{}, {}", about="College football, short and to the point",
               join="Want more?", when="College football in your inbox every Monday and Friday. Always free.", sign="Sign up free", home="/en/", archive="/en/issues/", share="/en/share/"),
}
# The share button opens the phone's own share menu; everywhere else it leads to the share page
SHARE = """<script>
document.addEventListener('click', e => {
  const a = e.target.closest('a[href="%s"]');
  if (!a) return;
  e.preventDefault();
  const page = '%s#' + location.pathname;
  if (navigator.share && matchMedia('(pointer: coarse)').matches)
    navigator.share({ title: document.title, url: location.origin + location.pathname }).catch(x => { if (x.name !== 'AbortError') location.href = page; });
  else location.href = page;
});
</script>"""


def reading(i, lang, text, sub, older, newer, has_en):
    w, d = WORDS[lang], i["date"]
    title, sub = html.escape(i["title"]), html.escape(sub)
    de_url, en_url = f'/ausgaben/{i["slug"]}/', f'/en/issues/{i["slug"]}/'
    own = de_url if lang == "de" else en_url
    minutes = max(1, round(len(re.sub(r"<[^>]+>", " ", text).split()) / 200))
    if lang == "en":
        text = re.sub(r'href="/ausgaben/([\w-]+)/"', lambda m: f'href="/{link({"slug": m[1]}, "en")}"', text).replace('href="/teilen/"', 'href="/en/share/"')
    near = "".join(f'<a{cls} href="/{link(n, lang)}">{label}</a>' for n, label, cls in ((older, w["old"], ""), (newer, w["new"], ' class="new"')) if n)
    head = (f'<meta property="og:title" content="{title} | The Tailgate">\n<meta property="og:description" content="{sub or w["about"]}">\n'
            f'<meta property="og:image" content="{("https://thetailgate.de" if i["photo"].startswith("/") else "") + i["photo"].replace("format=auto", "format=jpeg")}">\n<meta property="og:url" content="https://thetailgate.de{own}">\n')
    write(own.strip("/"), page(lang, f'{w["title"].format(title, long(d, lang))} | The Tailgate', sub or f'{title}: {w["about"]}.', f"""<article class="read">
<a class="back" href="{w["archive"]}">{w["all"]}</a>
<header>
<span class="label">{i["kind"]}</span>
<h1 class="h" style="--n:{longest(i["title"])}">{title}</h1>
{f'<p class="intro">{sub}</p>' if sub else ""}
<p class="when"><time datetime="{d}">{long(d, lang)}</time> · {minutes} {w["min"]}</p>
</header>
<div class="text">
{text}</div>
<div class="join"><h2 class="h">{w["join"]}</h2><p>{w["when"]}</p><a class="btn white" href="{w["home"]}#abo">{w["sign"]}</a></div>
<nav class="near" aria-label="{w["more"]}">{near}</nav>
</article>
{SHARE % (w["share"], w["share"])}""", de_url, en_url if has_en else "/en/issues/", head=head, alt=has_en, own=own))


rows = load()
for k, i in enumerate(rows):
    older, newer = rows[k + 1] if k + 1 < len(rows) else None, rows[k - 1] if k else None
    en = english(i["slug"])
    reading(i, "de", (SITE / "tools/issues" / (i["slug"] + ".html")).read_text(encoding="utf-8"), i["sub"], older, newer, bool(en))
    if en:
        reading(i, "en", en[1], en[0], older, newer, True)
for folder in (SITE / "en/issues").iterdir():
    if folder.is_dir() and not english(folder.name):
        shutil.rmtree(folder)
for folder in (SITE / "ausgaben").iterdir():
    if folder.is_dir() and folder.name not in {i["slug"] for i in rows}:
        shutil.rmtree(folder)

W = ("/willkommen/#de", "/en/welcome/")
# Each beehiiv account sends its readers to the page in their own language.
write("willkommen", page("de", "Du bist drin! | The Tailgate", "Deine Anmeldung ist bestätigt.", f"""<div class="in">{CHECK}
<span class="label">Anmeldung bestätigt</span>
<h1 class="h">Du bist drin!</h1>
<p class="intro">Hat alles geklappt. Ab jetzt landet jeden Montag und Freitag College Football in deiner Inbox.</p>
<div class="acts"><a class="btn" href="/ausgaben/">Schon mal reinlesen</a><a class="btn line" href="https://www.instagram.com/thetailgateee/" target="_blank" rel="noopener">Auf Instagram folgen</a></div>
<p class="tip">Kleiner Tipp: Falls unsere Mail mal im Spam oder unter Werbung landet, zieh sie einmal in deinen Posteingang. Dann verpasst du keine Ausgabe.</p></div>""", *W, noindex=True))
write("en/welcome", page("en", "You're in! | The Tailgate", "Your signup is confirmed.", f"""<div class="in">{CHECK}
<span class="label">Signup confirmed</span>
<h1 class="h">You're in!</h1>
<p class="intro">That worked. From now on, college football lands in your inbox every Monday and Friday.</p>
<div class="acts"><a class="btn" href="/en/issues/">Start reading</a><a class="btn line" href="https://www.instagram.com/thetailgateee/" target="_blank" rel="noopener">Follow us on Instagram</a></div>
<p class="tip">Quick tip: if one of our emails ends up in spam or promotions, drag it into your inbox once. That way you won't miss an issue.</p></div>""", *W, noindex=True))

# Both sign-up forms lead here right after the click (set in beehiiv, "Redirect to an external website"): the confirmation email is still missing.
B = ("/fast-geschafft/", "/en/almost-there/")
MAIL = '<div class="ok"><svg style="stroke-dasharray:none" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3.5 7l8.5 6 8.5-6"/></svg></div>'
TIDY = "<script>if (location.search) history.replaceState(null, '', location.pathname);</script>"
write("fast-geschafft", page("de", "Fast geschafft! | The Tailgate", "Bestätige noch kurz deine Anmeldung.", f"""<div class="in">{MAIL}
<span class="label">Nur noch ein Klick</span>
<h1 class="h">Fast geschafft!</h1>
<p class="intro">Check dein Postfach: Wir haben dir gerade eine Mail geschickt. Klick darin auf <strong>„Anmeldung bestätigen“</strong>, dann bist du dabei.</p>
<p class="tip" style="margin-top:34px">Nichts da? Warte kurz und schau auch im Spam und unter Werbung nach. Die Mail kommt von The Tailgate und heißt „Bestätige deine Einladung zu The Tailgate“.</p></div>
{TIDY}""", *B, noindex=True))
write("en/almost-there", page("en", "Almost there! | The Tailgate", "Just confirm your signup.", f"""<div class="in">{MAIL}
<span class="label">One click to go</span>
<h1 class="h">Almost there!</h1>
<p class="intro">Check your inbox: we just sent you an email. Hit <strong>“Confirm signup”</strong> in it and you're in.</p>
<p class="tip" style="margin-top:34px">Nothing there? Give it a minute and check your spam and promotions folders too. The email comes from The Tailgate and is called “Confirm your invite to The Tailgate”.</p></div>
{TIDY}""", *B, noindex=True))

S = ("/teilen/", "/en/share/")


def share(lang, label, head, intro, tip, wa, mail, copy, copied, more, subject, msg):
    """Where the share button in the newsletter leads. #/ausgaben/... shares that issue instead of the home page."""
    home = "/" if lang == "de" else "/en/"
    return f"""<div class="in share"><span class="label">{label}</span>
<h1 class="h">{head}</h1>
<p class="intro">{intro}</p>
<div class="acts"><a class="btn" id="wa" href="https://wa.me/" target="_blank" rel="noopener">{wa}</a><a class="btn line" id="mail" href="mailto:">{mail}</a><button class="btn line" id="copy" type="button">{copy}</button><button class="btn line" id="more" type="button" hidden>{more}</button></div>
<p class="tip" id="msg">{msg}</p>
<p class="tip">{tip}</p></div>
<script>
const at = /^#(\\/(?:ausgaben|en\\/issues)\\/[\\w-]+\\/)$/.exec(location.hash);
const url = 'https://thetailgate.de' + (at ? at[1] : '{home}'), el = id => document.getElementById(id);
const text = el('msg').textContent;
el('msg').textContent = '„' + text + ' ' + url.replace('https://', '').replace(/\\/$/, '') + '“';
el('wa').href = 'https://wa.me/?text=' + encodeURIComponent(text + ' ' + url);
el('mail').href = 'mailto:?subject=' + encodeURIComponent('{subject}') + '&body=' + encodeURIComponent(text + '\\n\\n' + url);
el('copy').onclick = async () => {{ try {{ await navigator.clipboard.writeText(url); el('copy').textContent = '{copied}'; }} catch (e) {{ prompt('', url); }} }};
if (navigator.share) {{ el('more').hidden = false; el('more').onclick = () => navigator.share({{ title: 'The Tailgate', text, url }}).catch(() => {{}}); }}
</script>"""


write("teilen", page("de", "Mit Freunden teilen | The Tailgate", "Schick The Tailgate an deine Freunde.", share(
    "de", "Mit Freunden teilen", "Wer fehlt noch?", "Du kennst jemanden, der samstags auch nicht ins Bett kommt? Schick The Tailgate weiter.",
    "Ein Tipp von dir bringt uns mehr als jede Werbung. Danke!", "Per WhatsApp schicken", "Per Mail schicken", "Link kopieren", "Kopiert!", "Andere App",
    "Das musst du lesen", "Kennst du schon The Tailgate? College Football auf Deutsch, jeden Montag und Freitag, gratis:"), *S, noindex=True))
write("en/share", page("en", "Share with friends | The Tailgate", "Send The Tailgate to your friends.", share(
    "en", "Share with friends", "Who's missing?", "Know someone who can't get to bed on Saturdays either? Send them The Tailgate.",
    "A tip from you beats any ad. Thank you!", "Send on WhatsApp", "Send by email", "Copy link", "Copied!", "Other app",
    "You have to read this", "Do you know The Tailgate? Free college football briefing, every Monday and Friday:"), *S, noindex=True).replace("'„'", "'“'").replace("+ '“';", "+ '”';"))
