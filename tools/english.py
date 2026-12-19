"""English versions of the issues.

tools/en/<name>.txt holds the translation, one line per paragraph, so pictures and
links always come from the German original.

python3 tools/english.py todo            issues without an up-to-date translation
python3 tools/english.py show <name>     German text, in the format to translate
python3 tools/english.py check [<name>]  checks translations, shows what is wrong
"""
import hashlib, re, sys
from pathlib import Path

HERE = Path(__file__).parent
DE, EN = HERE / "issues", HERE / "en"
BLOCK = re.compile(r'(</?(?:div|ul|ol|li|figure|figcaption|p|h[2-5]|blockquote)\b[^>]*>|<img\b[^>]*>|<a [^>]*class="btn"[^>]*>.*?</a>)', re.S)
LINK = re.compile(r'<a (?![^>]*class="btn")[^>]*>')
GERMAN = re.compile(r"\b(und|der|das|ist|nicht|wir|eine?|mit|auf|für|gegen|auch|Uhr|beim|wird|haben?|sind)\b")


def split(text):
    """(parts, segments): parts are the markup; every segment is (position in parts, text with <a1> for link 1)."""
    parts, segs = [], []
    for p in BLOCK.split(text):
        btn = re.fullmatch(r'(<a [^>]*class="btn"[^>]*>)(.*?)(</a>)', p, re.S)
        for q in (btn.groups() if btn else (p,)):
            if not q.startswith(("<a ", "</a>")) or not btn:
                if not BLOCK.fullmatch(q) and re.search(r"\w", re.sub(r"<[^>]+>", "", q)):
                    n = iter(range(1, 99))
                    short = re.sub(r"<a(\d+)>(.*?)</a>", r"<a\1>\2</a\1>", LINK.sub(lambda m: f"<a{next(n)}>", q), flags=re.S)
                    segs.append((len(parts), re.sub(r"\s+", " ", short).strip()))
            parts.append(q)
    return parts, segs


def stamp(segs):
    return hashlib.md5("\n".join(s for _, s in segs).encode()).hexdigest()[:10]


def read(slug):
    """Translation file as (head, lines) or None."""
    f = EN / (slug + ".txt")
    if not f.exists():
        return None
    lines = f.read_text(encoding="utf-8").strip().split("\n")
    head = dict(x.split(": ", 1) for x in lines[:2])
    return head, dict((int(x.split("|", 1)[0]), x.split("|", 1)[1].strip()) for x in lines[2:] if x.strip())


def problems(slug):
    parts, segs = split((DE / (slug + ".html")).read_text(encoding="utf-8"))
    try:
        head, lines = read(slug)
    except (ValueError, IndexError) as e:
        return [f"file format: {e}"]
    bad = [] if head.get("of") and head.get("sub") else ["first two lines must be 'of: <stamp>' and 'sub: <subtitle>'"]
    if set(lines) != set(range(1, len(segs) + 1)):
        return bad + [f"line numbers must be 1 to {len(segs)}"]
    for n, (_, de) in enumerate(segs, 1):
        en = lines[n]
        if en == "-":
            continue
        tags = lambda s: sorted(re.findall(r"</?a\d+>", s))
        if tags(de) != tags(en):
            bad.append(f"{n}: links differ")
        if set(re.findall(r"<[^>]*>", en)) - set(re.findall(r"</?(?:a\d+|strong|em)>|<br>", en)) or any(en.count(f"<{t}>") != en.count(f"</{t}>") for t in ("strong", "em")):
            bad.append(f"{n}: broken or unknown tag")
        if len(GERMAN.findall(re.sub(r"<[^>]+>", "", en))) > 1:
            bad.append(f"{n}: still German?")
        num = lambda s: {x.replace(".", "").replace(",", "").replace(":", "") for x in re.findall(r"\d[\d.,:]*\d|\d", re.sub(r"<[^>]+>|\d+:\d+ ?(Uhr|[ap]\.m\.)|\d+\.(?= [A-Z])", " ", s))}
        if num(de) - num(en):
            bad.append(f"{n}: check numbers {sorted(num(de) - num(en))} (fine if reworded on purpose)")
    return bad


def english(slug):
    """(subtitle, html) of the translation, or None if there is none that fits the German text."""
    got = read(slug)
    if not got:
        return None
    head, lines = got
    parts, segs = split((DE / (slug + ".html")).read_text(encoding="utf-8"))
    if set(lines) != set(range(1, len(segs) + 1)):
        return None
    for n, (k, _) in enumerate(segs, 1):
        links = LINK.findall(parts[k])
        parts[k] = "" if lines[n] == "-" else re.sub(r"</a\d+>", "</a>", re.sub(r"<a(\d+)>", lambda m: links[int(m[1]) - 1], lines[n]))
    out = "".join(parts)
    for _ in range(3):
        out = re.sub(r"<(p|li|ul|ol|h[2-5]|figcaption)(?: [^>]*)?>\s*</\1>\n?", "", out)
    return head["sub"], out


def todo():
    from issues import load
    out = []
    for i in load():
        got, (_, segs) = read(i["slug"]), split((DE / (i["slug"] + ".html")).read_text(encoding="utf-8"))
        if not got or got[0].get("of") != stamp(segs):
            out.append(i["slug"])
    return out


if __name__ == "__main__":
    cmd, arg = (sys.argv + ["", ""])[1:3]
    if cmd == "todo":
        print("\n".join(todo()) or "nothing to do")
    elif cmd == "show":
        from issues import load
        segs = split((DE / (arg + ".html")).read_text(encoding="utf-8"))[1]
        print(f"of: {stamp(segs)}\nsub: {next(i['sub'] for i in load() if i['slug'] == arg)}")
        print("\n".join(f"{n}| {s}" for n, (_, s) in enumerate(segs, 1)))
    elif cmd == "check":
        hard = 0
        for s in [arg] if arg else sorted(f.stem for f in EN.glob("*.txt")):
            for p in problems(s):
                hard += "check numbers" not in p
                print(s, p)
        sys.exit("Please fix" if hard else 0)
    else:
        sys.exit(__doc__)
