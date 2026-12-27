"""The list of issues, cleaned up, and the "latest issues" cards for the home page."""
import html, json, re
from datetime import date
from pathlib import Path

from english import english

GENERIC = "Dein deutsches College Football Briefing"
# Published under a placeholder title, or with a typo in the subtitle
TITLE = {"new-post-4a41": "Week 2 Preview", "new-post-30ff": "Week 2 Recap", "new-post-42d1": "Week 3 Preview", "preview-week-10": "Week 10 Preview",
         "college-football-week-1-recap": "Week 1 Recap", "college-football-week-1-here-we-go-31a1ddbb427954ce": "Week 1: Here we go"}
SUB = {"title-games-preview": "Das Kalender-Problem", "week-14-preview": "Rivalry Week",
       "week-5-preview": "White Out in Happy Valley", "week-4-recap": "The Hoosiers Are Legit", "week-3-recap": "Wide Right in Knoxville",
       "new-post-42d1": "Rocky Top Calling", "new-post-30ff": "Schock im Swamp", "new-post-4a41": "Clash der Quarterbacks",
       "college-football-week-1-recap": "Reality Check"}
# Card photos chosen by hand; every other issue takes the next one from POOL
PHOTO = {"week-16-preview": "trophy", "week-15-preview": "texas", "week-14-recap-a0b1": "sectrophy", "week-14-preview-8e42": "miami",
         "week-13-recap-92a5": "ole", "playoff-special": "secflag"}
POOL = ["georgia", "osu", "nd", "bama", "runout", "hero-olemiss", "byu-white", "texas", "miami", "ole", "trophy", "sectrophy"]

M_DE = "Jan. Feb. März Apr. Mai Juni Juli Aug. Sep. Okt. Nov. Dez.".split()
M_EN = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
L_DE = "Januar Februar März April Mai Juni Juli August September Oktober November Dezember".split()
L_EN = "January February March April May June July August September October November December".split()


def short(d, lang):
    return f"{d.day}. {M_DE[d.month - 1]}" if lang == "de" else f"{M_EN[d.month - 1]} {d.day}"


def top_story(slug):
    """Headline of the top story, for issues sent without a subtitle of their own."""
    f = Path(__file__).with_name("issues") / (slug + ".html")
    m = re.search(r"<h5[^>]*>(?:(?!</h5>).)*Top Story.*?<h2[^>]*>(.*?)</h2>", f.read_text(encoding="utf-8"), re.S) if f.exists() else None
    return html.unescape(re.sub(r"<[^>]+>", "", m[1])).strip() if m else ""


def load():
    out = []
    for i in json.loads(Path(__file__).with_name("issues.json").read_text(encoding="utf-8")):
        slug = i["url"].rsplit("/", 1)[1]
        title = TITLE.get(slug, i["title"])
        if title.lower() == "new post":
            title = "Briefing"
        sub = SUB.get(slug, re.sub(r"^[^\w]+", "", i["sub"]).strip())
        sub = re.sub(r"[^\w.!?)]+$", "", sub)
        if sub.startswith(GENERIC) or sub == title:
            sub = top_story(slug)
        kind = next((w for w in ("Preview", "Recap") if w in title), "Special")
        out.append({"slug": slug, "kind": kind, "title": title, "sub": sub, "date": date.fromisoformat(i["date"])})
    photos, n = [], 0  # oldest first, so a photo stays with its issue and never repeats among six neighbours
    for i in reversed(out):
        photo = PHOTO.get(i["slug"])
        while not photo or (i["slug"] not in PHOTO and photo in photos[-5:]):
            photo, n = POOL[n % len(POOL)], n + 1
        i["photo"] = photo
        photos.append(photo)
    return out


def long(d, lang):
    return f"{d.day}. {L_DE[d.month - 1]} {d.year}" if lang == "de" else f"{L_EN[d.month - 1]} {d.day}, {d.year}"


def link(i, lang):
    """Address of an issue; English pages link to the translation where there is one."""
    return f'en/issues/{i["slug"]}/' if lang == "en" and english(i["slug"]) else f'ausgaben/{i["slug"]}/'


def longest(title):
    """Letters in the longest word: the CSS shrinks a headline until that word fits on one line."""
    return max(map(len, re.split(r"[\s-]+", title)))


def cards(lang, base=""):
    out = []
    for k, i in enumerate(load()[:6]):
        n = longest(i["title"])
        d, title, img = i["date"], html.escape(i["title"]), f'<div class="ph"><img src="{base}img/{i["photo"]}.jpg" alt="" loading="lazy"></div>'
        if k == 0:
            day = long(d, lang)
            new, read = ("Neu", "Jetzt lesen") if lang == "de" else ("New", "Read now")
            out.append(f'''      <a class="ed big rv" href="{base}{link(i, lang)}">
        {img}
        <div class="body">
          <div class="meta"><b>{new}</b><span>{day}</span></div>
          <h3 style="--n:{n}">{title}</h3>
          <span class="read">{read}</span>
        </div>
      </a>''')
        else:
            kind = i["kind"]
            out.append(f'''      <a class="ed rv" href="{base}{link(i, lang)}">
        {img}
        <div class="body"><div class="meta"><b>{kind}</b><span>{short(d, lang)}</span></div><h3 style="--n:{n}">{title}</h3></div>
      </a>''')
    return "\n".join(out)
