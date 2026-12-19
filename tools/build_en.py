"""Builds en/index.html from index.html. Run through build_pages.py.

Stops with an error if a German text below no longer matches, so the two
languages cannot silently drift apart.
"""
import re
import sys
from pathlib import Path

from issues import cards

SITE = Path(__file__).resolve().parent.parent
FORM_DE = "88c0de85-cc76-44cb-a0d6-4f3ff56f4e0f"
# The English form belongs to the English beehiiv account
FORM_EN = "6ccc674d-16d9-4672-b666-58bdc6238dfb"
SUBSCRIBE_EN = "https://jonathans-newsletter-82022d.beehiiv.com/subscribe"

# (German, English, how often it occurs)
T = [
    ('<html lang="de">', '<html lang="en">', 1),
    ("The Tailgate | Dein College Football Briefing auf Deutsch", "The Tailgate | Your College Football Briefing", 1),
    ("The Tailgate ist dein gratis College Football Briefing auf Deutsch. Recaps, Previews, Rankings und das ganze Drama, jeden Montag und Freitag in deiner Inbox.",
     "The Tailgate is your free college football briefing. Recaps, previews, rankings and all the drama, in your inbox every Monday and Friday.", 1),
    ("The Tailgate | College Football auf Deutsch", "The Tailgate | Your College Football Briefing", 1),
    ("Dein gratis College Football Briefing. Jeden Montag und Freitag in deiner Inbox.", "Your free college football briefing. In your inbox every Monday and Friday.", 1),
    ('<meta property="og:url" content="https://thetailgate.de/">', '<meta property="og:url" content="https://thetailgate.de/en/">', 1),
    ('<link rel="canonical" href="https://thetailgate.de/">', '<link rel="canonical" href="https://thetailgate.de/en/">', 1),
    # nav
    ("The Tailgate Startseite", "The Tailgate home", 1),
    ("Das Briefing</a>", "The Briefing</a>", 1),
    ("Ausgaben</a></li>", "Issues</a></li>", 1),
    ("Über uns</a></li>", "About us</a></li>", 1),
    ('<div class="lang" role="group" aria-label="Sprache"><a href="./" lang="de" hreflang="de" aria-label="Deutsch" aria-current="true">DE</a><a href="en/" lang="en" hreflang="en" aria-label="English">EN</a></div>',
     '<div class="lang" role="group" aria-label="Language"><a href="../" lang="de" hreflang="de" aria-label="Deutsch">DE</a><a href="./" lang="en" hreflang="en" aria-label="English" aria-current="true">EN</a></div>', 1),
    ("Gratis anmelden", "Sign up free", 3),
    # hero
    ("Dein College Football Briefing <span>auf Deutsch</span>", "Your College Football <span>Briefing</span>", 1),
    ("Jeden Montag und Freitag gratis in deiner Inbox.", "Free in your inbox every Monday and Friday.", 1),
    ('placeholder="Deine E-Mail-Adresse" aria-label="E-Mail-Adresse"', 'placeholder="Your email address" aria-label="Email address"', 2),
    ("Kostenlos. Abmelden jederzeit mit einem Klick.", "Free. Unsubscribe anytime with one click.", 2),
    ("Coaching-Karussell</span>", "Coaching Carousel</span>", 2),
    # week
    ("So läuft deine Woche", "How your week works", 1),
    ("Zwei Mails.<br>Alles drin.", "Two emails.<br>All caught up.", 1),
    ("Du musst nicht bis 5 Uhr morgens wach bleiben, um mitreden zu können. Wir fassen zusammen, was wirklich zählt.",
     "You don't have to stay up until 5 a.m. to keep up. We sum up what really matters.", 1),
    ("BYU-Spieler jubeln", "BYU players celebrating", 1),
    ('<div class="d">Montag</div>', '<div class="d">Monday</div>', 1),
    ("Was am Wochenende passiert ist: Upsets, Blowouts, Ranking-Beben und die Szenen, über die alle reden.",
     "What happened over the weekend: upsets, blowouts, rankings chaos and the moments everyone is talking about.", 1),
    ("Miami läuft aufs Feld", "Miami running onto the field", 1),
    ('<div class="d">Freitag</div>', '<div class="d">Friday</div>', 1),
    ("Welche Spiele du am Samstag schauen musst, worum es geht und wann sie in deutscher Zeit starten.",
     "Which games to watch on Saturday, what's at stake and when they kick off, in ET and Central European time.", 1),
    # inside
    ("Was drin ist", "What's inside", 1),
    ("Jede Woche<br>im Briefing", "Every week<br>in the briefing", 1),
    ("Recaps und Highlights", "Recaps and highlights", 1),
    ("Die wichtigsten Spiele des Wochenendes, kurz und auf den Punkt. Damit du am Montag mitreden kannst.",
     "The biggest games of the weekend, short and to the point. So you're ready to talk football on Monday.", 1),
    ("Rankings und Playoffs", "Rankings and playoffs", 1),
    ("Wer steht wo im CFP-Ranking, wer ist raus und wer darf noch hoffen. Verständlich erklärt.",
     "Who's where in the CFP rankings, who's out and who still has a shot. Explained so it makes sense.", 1),
    ("Drama und Hot Seats", "Drama and hot seats", 1),
    ("Coaching-Karussell, Millionen-Buyouts, Trash Talk und Rivalitäten, die über hundert Jahre alt sind.",
     "The coaching carousel, million-dollar buyouts, trash talk and rivalries that go back more than a hundred years.", 1),
    ("Heisman und Stars", "Heisman and stars", 1),
    ("Die Spieler, die du kennen musst, bevor sie in der NFL landen.", "The players you need to know before they land in the NFL.", 1),
    ("Georgia-Spieler jubeln", "Georgia players celebrating", 1),
    ("Ohio State Spieler", "Ohio State player", 1),
    # issues
    ("Frisch aus der Inbox", "Fresh from the inbox", 1),
    ("Letzte Ausgaben", "Latest issues", 1),
    ("Lies rein, bevor du dich anmeldest. Alle Ausgaben findest du im Archiv.", "Take a look before you sign up. You'll find every issue in the archive.", 1),
    ('href="ausgaben/">Alle Ausgaben im Archiv', 'href="issues/">All issues in the archive', 1),
    # instagram
    ("Zwischen den Mails", "Between emails", 1),
    ("Breaking News, Rankings und das Drama der Woche als Carousel. Für alles, was nicht bis Montag warten kann.",
     "Breaking news, rankings and the drama of the week. For everything that can't wait until Monday.", 1),
    # about
    ('<span class="label">Über uns</span>', '<span class="label">About us</span>', 1),
    ("Von Fans.<br>Für Fans.", "By fans.<br>For fans.", 1),
    ("Samstag, halb vier Uhr morgens. Eigentlich wollten wir nach dem ersten Spiel ins Bett. Jetzt läuft die zweite Overtime, und an Schlaf denkt keiner mehr.",
     "Saturday night, 3:30 a.m. We were going to bed after the first game. Now it's double overtime, and nobody is thinking about sleep.", 1),
    ("Wir sind Jonathan und Mason. Wir haben beide in den USA studiert und dort erlebt, was College Football mit einer Stadt macht: Samstags steht alles still, und das Stadion bebt. Wir hatten außerdem die Ehre, mit einem Athletics-Programm zusammenzuarbeiten, und haben dabei gesehen, was hinter den Kulissen abgeht.",
     "We're Jonathan and Mason. We both went to college in the US and saw what college football does to a town: on Saturdays everything stops, and the stadium shakes. We also had the honor of working with an athletics program and got to see what goes on behind the scenes.", 1),
    ("Zurück in Deutschland gab es darüber kaum etwas zu lesen. Also schreiben wir es selbst, jeden Montag und Freitag. Ob du College Football Rookie oder Veteran bist, hier bist du genau richtig. Nice, dass du da bist ;-)",
     "Back in Germany, there was hardly anything to read about it. So we write it ourselves, every Monday and Friday. Whether you're a college football rookie or a veteran, you're in the right place. Glad you're here ;-)", 1),
    ("Alabama gegen LSU", "Alabama vs. LSU", 1),
    # tailgating
    ("Kurz erklärt", "Quick explainer", 1),
    ("Was ist Tailgating?", "What is tailgating?", 1),
    ("Die Party vor dem Spiel. Der Name kommt von der Heckklappe am Pickup: Klappe runter, Grill an, und Stunden vor dem Kickoff läuft auf dem Parkplatz vor dem Stadion schon die größte Party.",
     "The party before the game. It's named after the tailgate of a pickup truck: tailgate down, grill on, and hours before kickoff the biggest party in town is already going in the stadium parking lot.", 1),
    ("Fans feiern auf der Ladefläche eines Pickups, vor ihnen eine Kühlbox", "Fans partying in the bed of a pickup truck with a cooler in front of them", 1),
    ("Ein Fan im Trikot grillt auf dem Parkplatz", "A fan in a jersey grilling in the parking lot", 1),
    ("Fans jubeln beim Tailgate", "Fans cheering at a tailgate", 1),
    ("Studenten einer Verbindung in gestreiften Latzhosen", "Fraternity brothers in striped overalls", 1),
    ("Fotos: West Virginia, Virginia Tech und Colorado State", "Photos: West Virginia, Virginia Tech and Colorado State", 1),
    ("Das Gefühl", "The feeling", 1),
    ("Es riecht nach BBQ, irgendwo spielt die Marching Band, und ständig fliegt ein Football an dir vorbei. Wildfremde drücken dir einen Burger in die Hand, und nach fünf Minuten gehörst du dazu.",
     "It smells like BBQ, the marching band is playing somewhere, and there's always a football flying past you. Total strangers hand you a burger, and five minutes later you're one of them.", 1),
    ("Was dazugehört", "What you need", 1),
    ("Grill, Kühlbox, Campingstühle und die Farben deines Teams. Dazu eine Runde Cornhole und lange Diskussionen darüber, wer heute gewinnt. Ist der Kickoff mittags, gibt es die Burger eben zum Frühstück.",
     "A grill, a cooler, camping chairs and your team's colors. Add a round of cornhole and long debates about who's winning today. And if kickoff is at noon, it's burgers for breakfast.", 1),
    ("Die Frat Section", "The frat section", 1),
    ("Hier feiern die Studentenverbindungen, und du hörst sie, bevor du sie siehst. Die Boxen sind viel zu groß, beim Beer Pong geht es schon vormittags um die Ehre, und irgendwer trägt immer eine gestreifte Latzhose in Teamfarben.",
     "This is where the fraternities party, and you'll hear them before you see them. The speakers are way too big, beer pong is a matter of honor before noon, and someone is always wearing striped overalls in team colors.", 1),
    ("Warum wir so heißen", "Why we're called that", 1),
    ("Weil es beim Tailgate um mehr geht als um das Spiel. Man kommt zusammen, redet über Football und freut sich auf das, was kommt. Genau so soll sich unser Briefing anfühlen.",
     "Because a tailgate is about more than the game. People get together, talk football and look forward to what's coming. That's exactly how our briefing should feel.", 1),
    # final
    ("Bereit für Samstag?", "Ready for Saturday?", 1),
    ("Dein Gameday<br>startet hier.", "Your gameday<br>starts here.", 1),
    ("Während die anderen noch googeln, weißt du schon Bescheid. Trag dich ein und bekomm die nächste Ausgabe direkt in deine Inbox.",
     "While everyone else is still googling, you already know. Sign up and get the next issue straight to your inbox.", 1),
    # footer
    ('<a href="ausgaben/">Alle Ausgaben</a>', '<a href="issues/">All issues</a>', 1),
    ('<a href="impressum.html">Impressum</a>', '<a href="legal-notice.html">Legal notice</a>', 1),
    ('<a href="datenschutz.html">Datenschutz</a>', '<a href="privacy.html">Privacy</a>', 1),
    ("The Tailgate auf Instagram", "The Tailgate on Instagram", 1),
    ("The Tailgate auf TikTok", "The Tailgate on TikTok", 1),
    (FORM_DE, FORM_EN, 2),
    ("https://thetailgate.beehiiv.com/subscribe", SUBSCRIBE_EN, 2),
]

s = (SITE / "index.html").read_text(encoding="utf-8")
BLOCK = re.compile(r"(<!-- latest issues.*?-->\n).*?(\n<!-- /latest issues -->)", re.S)
if len(BLOCK.findall(s)) != 1:
    sys.exit("Markers for the latest issues not found")
s = BLOCK.sub(r"\1@@CARDS@@\2", s)
# Longest first, so a short text never eats part of a longer one.
for de, en, n in sorted(T, key=lambda t: -len(t[0])):
    found = s.count(de)
    if found != n:
        sys.exit(f"Expected {n}x, found {found}x: {de[:90]}")
    s = s.replace(de, en)
s = re.sub(r'(src="|href="|url\()(img|fonts)/', r"\1../\2/", s)

# "Sign up free" is shorter than "Gratis anmelden", so the form content ends early in its fixed-width frame: shift it to the center.
assert s.count("</style>\n</head>") == 1
s = s.replace("</style>\n</head>", ".bh-form { translate: 17px 0; }\n@media (max-width: 407px) { .bh-form { translate: 15px 0; } }\n</style>\n</head>")

visible = re.sub(r"<script.*?</script>|<style.*?</style>|<!--.*?-->", "", s, flags=re.S)
left = re.findall(r"[^<>\"]*[äöüßÄÖÜ][^<>\"]*", visible)
if left:
    sys.exit("German text left over: " + " | ".join(left))

s = s.replace("@@CARDS@@", cards("en", "../"))
out = SITE / "en" / "index.html"
out.parent.mkdir(exist_ok=True)
out.write_text(s, encoding="utf-8")
print("built", out)
