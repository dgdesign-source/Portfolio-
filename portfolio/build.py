#!/usr/bin/env python3
"""Build the portfolio into ./site as plain static HTML.

  PORTFOLIO_EMAIL=you@domain.com python3 build.py              build
  PORTFOLIO_EMAIL=you@domain.com python3 build.py --download   download images + resume into site/assets, then build

Edit case studies in content/*.txt and settings in SITE below, then rebuild.
"""
import html, os, re, sys, shutil, urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))
# A short hash of the stylesheet, added to its URL so browsers fetch the new file after each change
import hashlib
with open(os.path.join(ROOT, "src", "style.css"), "rb") as _f:
    CSS_VER = hashlib.md5(_f.read()).hexdigest()[:8]
OUT = os.path.join(ROOT, "site")
S3 = "https://uxfolio-prod.s3.us-east-1.amazonaws.com/5f9b8b8525654400048afe9f"
S3T = "https://uxfolio-prod.s3.us-east-1.amazonaws.com/uploads/processed/5f9b8b8525654400048afe9f/project"

SITE = {
    "name": "Dan Guo",
    "role": "Product designer",
    "email": os.environ.get("PORTFOLIO_EMAIL", "hello@example.com"),
    "linkedin": "https://www.linkedin.com/in/dan-guo/",
    # The resume PDF lives in src/ and is published under a web-safe name (no spaces)
    "resume": "local:assets/Dan_Guo_Resume_Product_Designer_2026.pdf",
    "url": "",  # set to https://yourdomain.com once live, for social previews
    "bio": "A product designer is motivated by a passion for crafting intuitive, user-focused experiences that create a significant impact. I thrive in both collaborative teams and independent settings, developing elegant solutions for complex challenges.",
}
ORDER = ["arcobi-mcp", "bolster", "geoforce", "design-with-ai", "smartops", "sprint"]  # intranet hidden: add "intranet" back to show it again
GATED = []  # cards for case studies shared on request (title, kind, thumb, note)
SIDE = [{"title": "Sushi restaurant mobile app", "desc": "Ordering, reservations and membership in one app.",
         "img": S3 + "/624541c51325818baceb67be/QVTq8Upfme4JGa9R.png",
         "href": "https://www.behance.net/gallery/87672995/SHO-Sushi-app-design", "cta": "View on Behance"},
        {"title": "Illustration and infographics", "desc": "Infographics and illustrations that help a corporate client explain data to employees and on social media.",
         "img": "https://mir-s3-cdn-cf.behance.net/project_modules/1400/5134d582749925.5dabfba9b2d54.png", "pos": "50% 78%",
         "href": "https://www.behance.net/gallery/82749925/Illustration-Infographics", "cta": "View on Behance"},
        {"title": "Isometric city", "desc": "An illustration concept for a corporate client, showing how Calgary's oil and gas industry reaches everyday life.",
         "img": "https://mir-s3-cdn-cf.behance.net/project_modules/1400/18354487031699.5dae96c4e9daf.png", "pos": "50% 70%",
         "href": "https://www.behance.net/gallery/87031699/Isometric-city", "cta": "View on Behance"}]

DOWNLOAD = "--download" in sys.argv

# ---------- thumbnails uploaded to src/ (replace the uxfolio originals) ----------
THUMB_FILES = {
    "smartops": "SmartOps-thumb.jpg",
    "six-hour-design-sprint": "6-Hour Design Sprint-thumb.png",
    "company-intranet": "Company intranet-thumb.jpg",
    "bolster": "construction platform-thumb.jpg",
    "geoforce": "Let the data make the hard call-thumb.jpg",
    "arcobi-mcp": "Arcobi MCP-thumb.jpg",
    "design-with-ai": "Design with AI-thumb.jpg",
}
THUMB_WIDTH = 2220  # twice the widest card, so they stay sharp but light

# Short descriptions shown on the work cards
SUMMARIES = {
    "smartops": "SmartOps moved a geotechnical drilling company's quoting off paper forms and spreadsheets. Estimates got 6x faster and the client reported quoting costs down by over 90%.",
    "six-hour-design-sprint": "A mobile trivia game concept that uses role-playing game mechanics to make learning more engaging for students and teachers.",
    "bolster": "A construction and renovation platform for contractors and homeowners who don't like software. I designed every screen around how they already work, from plain-language pipelines to a full estimate spreadsheet on the phone.",
    "geoforce": "Geoforce's asset tracking app was losing customers. Session data showed most people opened the old time filter and left without using it, which gave me the case to replace it instead of restyling it.",
    "arcobi-mcp": "As project PM and designer, I took Arcobi's MCP early access from first requirements to a public launch inside Claude and ChatGPT in one month. Users then told us the data window I'd chosen was too short.",
    "design-with-ai": "How I built AI into every stage of my design work as the only designer on the team, from research and scoping to prototypes and a design system other people could build from.",
    "company-intranet": "A custom intranet that keeps the company's employee directory and internal information current, in one place.",
}


def thumb_out(name):
    base = re.sub(r"[^a-z0-9]+", "-", os.path.splitext(name)[0].lower()).strip("-")
    return f"assets/thumbs/{base}.jpg"


def process_thumbs():
    names = list(THUMB_FILES.values()) + [g["thumb"][6:] for g in GATED if g["thumb"].startswith("thumb:")]
    os.makedirs(os.path.join(OUT, "assets", "thumbs"), exist_ok=True)
    try:
        from PIL import Image
    except ImportError:
        Image = None
    for n in names:
        src = os.path.join(ROOT, "src", n)
        dest = os.path.join(OUT, thumb_out(n))
        if not os.path.exists(src):
            print("  missing thumbnail:", n)
            continue
        if Image is None:
            shutil.copy(src, dest)  # without Pillow the original is used as-is
            continue
        im = Image.open(src)
        if im.mode in ("RGBA", "LA", "P"):
            im = im.convert("RGBA")
            bg = Image.new("RGB", im.size, (16, 18, 18))
            bg.paste(im, mask=im.split()[-1])
            im = bg
        else:
            im = im.convert("RGB")
        if im.width > THUMB_WIDTH:
            im = im.resize((THUMB_WIDTH, round(im.height * THUMB_WIDTH / im.width)), Image.LANCZOS)
        im.save(dest, "JPEG", quality=82, optimize=True, progressive=True)
        print("  thumbnail", thumb_out(n), f"{os.path.getsize(dest) // 1024}KB")


# ---------- assets ----------
def local_name(url):
    rel = url.split("5f9b8b8525654400048afe9f/", 1)[-1]
    rel = rel.replace("project/", "").replace("thumbnail/", "thumb-")
    return "assets/files/" + re.sub(r"[^A-Za-z0-9._/-]", "_", rel)


def asset(url, prefix):
    """Local copy if downloaded, otherwise the original remote URL."""
    if url.startswith("thumb:"):
        return prefix + thumb_out(url[6:])
    if url.startswith("local:"):
        return prefix + url[6:]
    if not url.startswith("http") or "uxfolio" not in url:
        return url
    rel = local_name(url)
    dest = os.path.join(OUT, rel)
    if DOWNLOAD and not os.path.exists(dest):
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        print("  downloading", rel)
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=60) as r, open(dest, "wb") as f:
            f.write(r.read())
    return prefix + rel if os.path.exists(dest) else url


# ---------- content ----------
def inline(s):
    s = html.escape(s, quote=False)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"\[(.+?)\]\(((?:https?://|\.\./)[^)\s]+)\)", r'<a href="\2">\1</a>', s)  # [text](https://link)
    s = re.sub(r"==(.+?)==", r'<span class="hl">\1</span>', s)       # accent words
    s = re.sub(r"!!(.+?)!!", r'<span class="tag-bad">\1</span>', s)   # "Pain points" style label
    s = re.sub(r"\+\+(.+?)\+\+", r'<span class="tag-good">\1</span>', s)  # "Needs" style label
    return re.sub(r"(?<![\w/])_(.+?)_(?![\w/])", r"<em>\1</em>", s)


def parse(path):
    meta, blocks = {}, []
    for line in open(path, encoding="utf-8"):
        line = line.rstrip("\n")
        if not line.strip():
            continue
        tag, _, val = line.partition("|")
        if tag == "META":
            k, _, v = val.partition("=")
            meta[k] = v
        else:
            blocks.append((tag, val))
    meta["tags"] = [t.strip() for t in meta.get("tags", "").split(",") if t.strip()]
    meta["blocks"] = blocks
    if meta.get("slug") in THUMB_FILES:
        meta["thumb"] = "thumb:" + THUMB_FILES[meta["slug"]]
    return meta


def render_blocks(cs, prefix):
    out, steps, imgrun = [], [], []

    def img_url(f):
        return asset(f"{S3}/{cs['id']}/{f}", prefix)

    def flush():
        nonlocal steps, imgrun
        if steps:
            items = []
            for s in steps:
                head, _, rest = s.partition(":")
                num, _, name = head.partition(". ")
                sub = f'<span class="step-sub">{inline(rest.strip())}</span>' if rest.strip() else ""
                items.append(f'<li><span class="step-n">{html.escape(num)}</span><span class="step-name">{inline(name)}</span>{sub}</li>')
            out.append('<ol class="steps">' + "".join(items) + "</ol>")
            steps = []
        if imgrun:
            cls = "figs pair" if len(imgrun) == 2 else "figs"
            figs = "".join(f'<img src="{img_url(f)}" alt="" loading="lazy">' for f in imgrun)
            out.append(f'<figure class="{cls}">{figs}</figure>')
            imgrun = []

    for tag, val in cs["blocks"]:
        if tag != "STEPS" and steps:
            flush()
        if tag != "I" and imgrun:
            flush()
        if tag == "STEPS":
            steps.append(val)
        elif tag == "I":
            imgrun.append(val)
        elif tag in ("H3", "H4", "H5"):
            lv = {"H3": 2, "H4": 3, "H5": 4}[tag]
            out.append(f"<h{lv}>{inline(val)}</h{lv}>")
        elif tag == "P":
            out.append(f"<p>{inline(val)}</p>")
        elif tag == "NOTE":
            out.append(f'<p class="note">{inline(val)}</p>')
        elif tag == "CAP":
            out.append(f'<p class="caption">{inline(val)}</p>')
        elif tag == "Q":
            out.append(f'<p class="hmw">{inline(val)}</p>')
        elif tag == "QUOTE":
            out.append(f'<blockquote><p>“{inline(val)}”</p><cite>The client</cite></blockquote>')
        elif tag == "UL":
            out.append("<ul>" + "".join(f"<li>{inline(i)}</li>" for i in val.split(";")) + "</ul>")
        elif tag == "STATS":
            items = []
            for pair in val.split(";"):
                n, _, label = pair.partition("=")
                items.append(f'<div><dt>{html.escape(n)}</dt><dd>{inline(label)}</dd></div>')
            out.append('<dl class="stats">' + "".join(items) + "</dl>")
        elif tag == "GRID":
            figs = "".join(f'<img src="{img_url(f)}" alt="" loading="lazy">' for f in val.split(";"))
            out.append(f'<figure class="phones">{figs}</figure>')
        else:
            raise ValueError(f"Unknown tag {tag} in {cs['slug']}")
    flush()
    return "\n".join(out)


# ---------- row layout (mirrors the uxfolio originals) ----------
# A case study with META|layout=rows is written as rows:
#   ROW|split     image/text columns, 5:6      ROW|split-r   text/image, 6:5
#   ROW|cols-2 | cols-3 | cols-4   equal columns  (separate columns with COL)
#   ROW|center    centered narrow column         ROW|center-l  narrow column, left aligned
#   ROW|wide      full content width             ROW|divider   extra space between sections (no line)
#   ROW|bleed     image edge to edge of the window
#   Add |center to any row to center its text, e.g. ROW|cols-3|center
#   Add |tight to a row that continues the group above it (same gap as inside the group)
#   AT|10:00|Label starts a timeline stop: a sticky rail on the left lists every stop
#   (META|timeline_title=… heads it); on phones each stop shows as a label instead.
# Blocks inside a row: H3 H4 H5 P LEAD NOTE CAP UL OL BIG QUOTE, FACTS (label::value;label::value,
# the project facts panel under the hero), NUMS (numbered steps
# joined by a line, items separated by ;), and I|file|panel|alt
# ("panel" puts the image on white, for art made for a white page),
# VID|file.mp4|panel or phone|alt (silent looping video; add file-poster.jpg next to it).
ROW_KINDS = {"split", "split-r", "cols-2", "cols-3", "cols-4", "center", "center-l", "wide", "bleed", "divider"}


# Looping videos stop and show controls for people who ask for reduced motion.
VIDEO_SCRIPT = """
<script>if(matchMedia("(prefers-reduced-motion: reduce)").matches){document.querySelectorAll(".x-video video").forEach(function(v){v.pause();v.removeAttribute("autoplay");v.controls=true;});}</script>"""


def case_img(cs, f, prefix):
    """Image for a case study: META|assets=local reads src/<slug>/, otherwise the uxfolio copy."""
    if cs.get("assets") == "local":
        return f"{prefix}assets/{cs['slug']}/{f}"
    if f.startswith("local:"):  # one image from src/<slug>/ in a case study that otherwise uses the uxfolio copies
        return f"{prefix}assets/{cs['slug']}/{f[6:]}"
    return asset(f"{S3}/{cs['id']}/{f}", prefix)


def after_wide(html, wide):
    """On a wide case study page, line the sections after the article up with its content column."""
    if not wide:
        return html
    return html.replace('<section class="', '<section class="x-after-wide ', 1)


def render_rows(cs, prefix):
    rows = []
    for tag, val in cs["blocks"]:
        if tag == "AT":
            rows.append(("AT", val, None))
            continue
        if tag == "ROW":
            kind, _, opts = val.partition("|")
            if kind not in ROW_KINDS:
                raise ValueError(f"Unknown row {val} in {cs['slug']}")
            rows.append((kind, opts, [[]]))
        elif tag == "COL":
            if rows[-1][0] == "AT":
                raise ValueError(f"COL right after AT in {cs['slug']}")
            rows[-1][2].append([])
        else:
            if not rows:
                raise ValueError(f"Block before first ROW in {cs['slug']}")
            rows[-1][2][-1].append((tag, val))

    def block(tag, val):
        if tag == "I":
            f, _, rest = val.partition("|")
            opt, _, alt = rest.partition("|")
            src = case_img(cs, f, prefix)
            # option: panel (white backing) or gray (the #323232 backing SmartOps images have baked in)
            cls = {"panel": "x-fig panel", "gray": "x-fig panel gray"}.get(opt, "x-fig")
            return f'<figure class="{cls}"><img src="{src}" alt="{html.escape(alt)}" loading="lazy"></figure>'
        if tag == "VID":
            # VID|file.mp4|option|alt  plays muted on a loop like a GIF; file-poster.jpg shows while it loads.
            # option: panel (white backing), panel,gray (gray backing), phone (narrow, for portrait phone recordings), or empty
            f, _, rest = val.partition("|")
            opt, _, alt = rest.partition("|")
            src = case_img(cs, f, prefix)
            poster = case_img(cs, f.rsplit(".", 1)[0] + "-poster.jpg", prefix)
            cls = "x-fig x-video" + "".join(f" {o}" for o in opt.split(",") if o)
            return (f'<figure class="{cls}"><video src="{src}" poster="{poster}" autoplay muted loop playsinline '
                    f'preload="metadata" aria-label="{html.escape(alt)}"></video></figure>')
        if tag == "SVG":
            # SVG|file.svg  a line diagram from src/<slug>/, inlined so it uses the site's colors and fonts
            with open(os.path.join(ROOT, "src", cs["slug"], val.strip()), encoding="utf-8") as f:
                return f'<figure class="x-fig x-svg">{f.read().strip()}</figure>'
        if tag == "CODE":
            # CODE|line one;;line two  a short code or prompt sample, lines separated by ;;
            lines = "\n".join(html.escape(l) for l in val.split(";;"))
            return f'<pre class="x-code"><code>{lines}</code></pre>'
        if tag in ("H3", "H4", "H5"):
            lv = {"H3": 2, "H4": 3, "H5": 4}[tag]
            return f"<h{lv}>{inline(val)}</h{lv}>"
        if tag == "P":
            return f"<p>{inline(val)}</p>"
        if tag == "NOTE":
            return f'<p class="x-note">{inline(val)}</p>'
        if tag == "CAP":
            return f'<p class="x-cap">{inline(val)}</p>'
        if tag == "BIG":
            return f'<p class="x-big">{inline(val)}</p>'
        if tag == "LEAD":
            return f'<p class="x-lead">{inline(val)}</p>'
        if tag == "QUOTE":
            return f'<blockquote class="x-quote"><p>“{inline(val)}”</p></blockquote>'
        if tag == "NUMS":
            items = "".join(f'<li><span class="x-num">{i}</span><span>{inline(t)}</span></li>' for i, t in enumerate(val.split(";"), 1))
            return f'<ol class="x-nums">{items}</ol>'
        if tag == "FACTS":
            # FACTS|Role::Senior product designer;Timeline::Feb 2024 to Feb 2025
            items = "".join(f'<div><dt>{inline(k.strip())}</dt><dd>{inline(v.strip())}</dd></div>'
                            for k, v in (i.split("::", 1) for i in val.split(";")))
            return f'<dl class="x-facts">{items}</dl>'
        if tag == "RULES":
            # RULES|title::one line::#anchor;...  principles that hold at the same time (not steps):
            # a card per rule, each linking to the section that shows it
            cards = []
            for i, item in enumerate(val.split(";"), 1):
                t, d, href = (x.strip() for x in item.split("::"))
                cards.append(f'<li><a class="x-rule-card" href="{html.escape(href)}"><span class="x-rule-n">{i:02d}</span>'
                             f'<span class="x-rule-t">{inline(t)}</span><span class="x-rule-d">{inline(d)}</span></a></li>')
            return f'<ol class="x-rules">{"".join(cards)}</ol>'
        if tag == "STRIP":
            # STRIP|number::label;number::label  (quiet row of key results)
            items = "".join(f'<li><span class="x-strip-n">{inline(n.strip())}</span><span class="x-strip-l">{inline(l.strip())}</span></li>'
                            for n, l in (i.split("::") for i in val.split(";")))
            return f'<ul class="x-strip">{items}</ul>'
        if tag == "PAIRS":
            # PAIRS|finding>>response;finding>>response  (finding card with its design answer)
            cards = []
            for i, item in enumerate(val.split(";"), 1):
                found, resp = (x.strip() for x in item.split(">>"))
                cards.append(f'<li class="x-pair">'
                             f'<p class="x-pair-found"><span class="visually-hidden">We found: </span>{inline(found)}</p>'
                             f'<span class="x-pair-icon" aria-hidden="true"><svg viewBox="-3 -3 30 30" width="28" height="28" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M15.09 14c.18-.98.65-1.74 1.41-2.5A4.65 4.65 0 0 0 18 8 6 6 0 0 0 6 8c0 1 .23 2.23 1.5 3.5A4.61 4.61 0 0 1 8.91 14z" fill="currentColor" fill-opacity=".3"/><path d="M9 18h6"/><path d="M10 22h4"/><path class="ray" d="M12 -2v1.6M2.6 1.6l1.2 1.2M21.4 1.6l-1.2 1.2M-.4 8.5h1.7M24.4 8.5h-1.7"/></svg></span>'
                             f'<p class="x-pair-resp"><span class="visually-hidden">So the design: </span>{inline(resp)}</p></li>')
            return f'<ol class="x-pairs">{"".join(cards)}</ol>'
        if tag in ("UL", "OL"):
            t = tag.lower()
            return f"<{t}>" + "".join(f"<li>{inline(i)}</li>" for i in val.split(";")) + f"</{t}>"
        raise ValueError(f"Unknown tag {tag} in {cs['slug']}")

    out = []
    seg_open = False
    for kind, opts, cols in rows:
        if kind == "AT":
            time, _, label = opts.partition("|")
            if seg_open:
                out.append("</div>")
            sid = "t-" + re.sub(r"[^0-9a-z]+", "", time.lower())
            out.append(f'<div class="x-seg" id="{sid}"><p class="x-seg-time"><span>{html.escape(time)}</span> {html.escape(label)}</p>')
            seg_open = True
            continue
        if kind == "divider":
            out.append('<hr class="x-rule" aria-hidden="true">')
            continue
        inner = "".join(
            '<div class="x-col">' + "".join(block(t, v) for t, v in col) + "</div>" for col in cols)
        flags = [o for o in opts.split("|") if o]
        extra = (" x-tc" if "center" in flags else "") + "".join(f" x-{o}" for o in flags if o != "center")
        out.append(f'<section class="x-row x-{kind}{extra}">{inner}</section>')
    if seg_open:
        out.append("</div>")
    return "\n".join(out)


def timeline_rail(cs):
    """Sticky left timeline for case studies with AT|time|label markers."""
    stops = [v for t, v in cs["blocks"] if t == "AT"]
    if not stops:
        return "", ""
    items = ""
    for v in stops:
        time, _, label = v.partition("|")
        sid = "t-" + re.sub(r"[^0-9a-z]+", "", time.lower())
        items += f'<li><a href="#{sid}"><span class="x-tl-time">{html.escape(time)}</span><span class="x-tl-label">{html.escape(label)}</span></a></li>'
    head = html.escape(cs.get("timeline_title", ""))
    rail = f'<aside class="x-tl" aria-label="Timeline"><p class="x-tl-head">{head}</p><ol>{items}</ol></aside>'
    script = """<script>{
const links=[...document.querySelectorAll('.x-tl a')];
const segs=links.map(a=>document.querySelector(a.getAttribute('href')));
const update=()=>{let cur=-1;segs.forEach((s,i)=>{if(s&&s.getBoundingClientRect().top<innerHeight*0.45)cur=i});
links.forEach((a,i)=>{a.classList.toggle('done',i<cur);if(i===cur)a.setAttribute('aria-current','step');else a.removeAttribute('aria-current')})};
addEventListener('scroll',update,{passive:true});update();
}</script>"""
    return rail, script


# ---------- pages ----------
ARROW_L = '<svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><path d="M12.5 4.5 7 10l5.5 5.5"/></svg>'
ARROW_R = '<svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><path d="M7.5 4.5 13 10l-5.5 5.5"/></svg>'

SCRIPT = """<script>
document.querySelectorAll('[data-copy]').forEach(function(b){
  b.addEventListener('click',function(){
    navigator.clipboard.writeText(b.dataset.copy).then(function(){
      var t=b.textContent;b.textContent='Copied';b.classList.add('done');
      setTimeout(function(){b.textContent=t;b.classList.remove('done')},1800);
    });
  });
});
document.querySelectorAll('[data-shelf]').forEach(function(sec){
  var track=sec.querySelector('.shelf'), prev=sec.querySelector('[data-prev]'), next=sec.querySelector('[data-next]');
  if(!track||!prev||!next) return;
  function step(){ var c=track.querySelector('li'); return c ? c.getBoundingClientRect().width + 24 : 400; }
  function update(){ prev.disabled = track.scrollLeft < 8; next.disabled = track.scrollLeft + track.clientWidth > track.scrollWidth - 8; }
  prev.addEventListener('click',function(){ track.scrollBy({left:-step(),behavior:'smooth'}); });
  next.addEventListener('click',function(){ track.scrollBy({left:step(),behavior:'smooth'}); });
  track.addEventListener('scroll',update,{passive:true}); window.addEventListener('resize',update); update();
});
</script>"""


def page(title, desc, body, prefix, current="", head=""):
    work_cur = ' aria-current="page"' if current == "work" else ""
    about_cur = ' aria-current="page"' if current == "about" else ""
    og = f'<meta property="og:url" content="{SITE["url"]}">' if SITE["url"] else ""
    resume = asset(SITE["resume"], prefix)
    mail = SITE["email"]
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(desc)}">
<meta property="og:title" content="{html.escape(title)}">
<meta property="og:description" content="{html.escape(desc)}">
{og}
<link rel="icon" href="{prefix}assets/Dglogo.png" type="image/png">
<link rel="apple-touch-icon" href="{prefix}assets/Dglogo.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Schibsted+Grotesk:wght@400;500;700&family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,500;1,6..72,400&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{prefix}assets/style.css?v={CSS_VER}">
{head}</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="site-head">
  <a class="mark" href="{prefix}index.html" aria-label="Dan Guo, home"><img src="{prefix}assets/Dglogo.png" alt="" width="36" height="36"></a>
  <nav aria-label="Main">
    <a href="{prefix}index.html#work"{work_cur}>Work</a>
    <a href="{prefix}about/index.html"{about_cur}>About</a>
    <a class="nav-hide" href="{resume}">Resume</a>
    <a href="{SITE['linkedin']}">LinkedIn</a>
    <a class="btn btn-primary" href="mailto:{mail}">Email me</a>
  </nav>
</header>
<main id="main">
{body}
</main>
<footer class="site-foot">
  <p class="foot-links"><a href="mailto:{mail}">Email</a><a href="{SITE['linkedin']}">LinkedIn</a><a href="{resume}">Resume</a><a href="{prefix}design-system/index.html">Design system</a></p>
</footer>
{SCRIPT}
</body>
</html>
"""


def contact_block(heading):
    e = SITE["email"]
    return f"""<section class="contact" id="contact">
  <h2>{heading}</h2>
  <div class="contact-grid">
    <div>
      <p>Have a product idea, want to talk through a project, or need a designer? Send me a message.</p>
      <p class="contact-direct">Or email me directly at <a href="mailto:{e}">{e}</a><button type="button" class="link-btn" data-copy="{e}">Copy</button></p>
    </div>
    <form class="contact-form" data-mailto="{e}">
      <label>Name<input name="name" type="text" autocomplete="name" required></label>
      <label>Email<input name="email" type="email" autocomplete="email" required></label>
      <label>Message<textarea name="message" rows="5" required></textarea></label>
      <button type="submit" class="btn btn-primary">Send message</button>
      <p class="form-note" role="status" aria-live="polite"></p>
    </form>
  </div>
  <script>
  document.querySelectorAll('.contact-form').forEach(function(f){{
    f.addEventListener('submit',function(ev){{
      ev.preventDefault();
      var n=f.elements['name'].value.trim(), m=f.elements['email'].value.trim(), t=f.elements['message'].value.trim();
      window.location.href='mailto:'+f.dataset.mailto+'?subject='+encodeURIComponent('Portfolio inquiry from '+n)+'&body='+encodeURIComponent(t+'\\n\\n'+n+'\\n'+m);
      f.querySelector('.form-note').textContent='Your email app should open with the message ready to send. If it doesn’t, email me at '+f.dataset.mailto+'.';
    }});
  }});
  </script>
</section>"""


def chips(items, cls="chip"):
    return '<ul class="chips">' + "".join(f'<li class="{cls}">{html.escape(t)}</li>' for t in items) + "</ul>"


def case_card(cs, prefix):
    return f"""<li><a class="card" href="{prefix}work/{cs['slug']}/index.html">
  <div class="card-media"><img src="{asset(cs['thumb'], prefix)}" alt="" loading="lazy"></div>
  <div class="card-body"><h3>{html.escape(cs['title'])}</h3><p>{html.escape(SUMMARIES.get(cs['slug'], cs['subtitle']))}</p>{chips(cs['tags'])}</div>
</a></li>"""


def gated_card(g, prefix):
    return f"""<li><a class="card" href="mailto:{SITE['email']}?subject={html.escape(g['title'])}">
  <div class="card-media"><span class="chip">Shared on request</span><img src="{asset(g['thumb'], prefix)}" alt="" loading="lazy"></div>
  <div class="card-body"><h3>{html.escape(g['title'])}</h3><p>{html.escape(g['note'])}</p>{chips([g['kind']])}<span class="card-cta">Request access</span></div>
</a></li>"""


def shelf(title, sub, items):
    return f"""<section class="shelf-section" id="work" data-shelf>
  <div class="sec-head">
    <div><h2>{title}</h2><p>{sub}</p></div>
    <div class="shelf-nav">
      <button type="button" class="icon-btn" data-prev aria-label="Previous project">{ARROW_L}</button>
      <button type="button" class="icon-btn" data-next aria-label="Next project">{ARROW_R}</button>
    </div>
  </div>
  <ol class="shelf">{''.join(items)}</ol>
</section>"""


def build_home(cases):
    p = ""
    items = [case_card(c, p) for c in cases] + [gated_card(g, p) for g in GATED]
    side_items = "".join(f"""<li class="side-card">
  <img src="{asset(s['img'], p)}" alt="" loading="lazy" style="object-position:{s.get('pos', '50% 50%')}">
  <div><p class="kind">Side project</p><h3>{html.escape(s['title'])}</h3><p>{html.escape(s['desc'])}</p><a class="btn btn-secondary" href="{s['href']}">{html.escape(s['cta'])}</a></div>
</li>""" for s in SIDE)
    side = f"""<section class="shelf-section side-section" data-shelf aria-label="Side projects">
  <div class="sec-head">
    <div><h2>Side projects</h2></div>
    <div class="shelf-nav">
      <button type="button" class="icon-btn" data-prev aria-label="Previous side project">{ARROW_L}</button>
      <button type="button" class="icon-btn" data-next aria-label="Next side project">{ARROW_R}</button>
    </div>
  </div>
  <ol class="shelf side-shelf">{side_items}</ol>
</section>"""
    body = f"""<section class="about-bento home-bento" aria-label="About Dan">
{bento_top(p, f'<a class="btn btn-primary" href="#work">See my work</a><a class="btn btn-secondary" href="{p}about/index.html">More about me</a>', HOME_INTRO)}
</section>
{BENTO_SCRIPT}
{shelf("Selected work", f"{len(cases)} case studies" + (f" and {len(GATED)} shared on request" if GATED else ""), items).replace('class="shelf"', 'class="shelf grid"')}
{side}
{contact_block("Let’s talk")}"""
    return page(f"{SITE['name']} — {SITE['role']}", SITE["bio"], body, p, "home")


def hero_lines(text):
    """Hero text split into lines at //, each line its own block (see .x-hero-type)."""
    return "".join('<span class="ln">' + inline(t.strip()) + '</span>' for t in text.split("//"))


def case_hero(cs, p):
    """The hero every case study shares: back link, serif statement, sans subtitle, tags. No image."""
    title = hero_lines(cs["hero_title"]) if cs.get("hero_title") else html.escape(cs["title"])
    sub = hero_lines(cs["hero_subtitle"]) if cs.get("hero_subtitle") else html.escape(cs["subtitle"])
    return f"""<header class="x-hero x-hero-type">
    <div class="x-hero-text">
      <a class="back" href="{p}index.html#work">All work</a>
      <h1>{title}</h1>
      <p>{sub}</p>
      {chips(cs['tags'])}
    </div>
  </header>"""


def build_case(cs, cases):
    p = "../../"
    if cs.get("layout") == "rows":
        return build_case_rows(cs, cases)
    others = [case_card(c, p) for c in cases if c["slug"] != cs["slug"]] + [gated_card(g, p) for g in GATED]
    body = f"""<article class="cs">
  {case_hero(cs, p)}
  <div class="prose">
{render_blocks(cs, p)}
  </div>
</article>
{shelf("More work", "Keep browsing", others).replace('id="work" ', '')}
{contact_block("Want to work together?")}"""
    return page(f"{cs['title']} — {SITE['name']}", cs["subtitle"], body, p, "work")

# Laptop frame drawn around a hero screenshot (proportions from the uxfolio mockup, 1872x1212)
LAPTOP_SVG = ('<svg viewBox="0 0 1872 1212" aria-hidden="true">'
              '<defs><linearGradient id="lt-base" x1="0" y1="0" x2="0" y2="1">'
              '<stop offset="0" stop-color="#E9EAEC"/><stop offset="1" stop-color="#A9ACB0"/></linearGradient></defs>'
              '<rect x="189" y="58" width="1494" height="1059" rx="72" fill="#434343"/>'
              '<rect x="193" y="62" width="1486" height="1051" rx="66" fill="#070607"/>'
              '<rect x="30" y="1077" width="1812" height="66" rx="10" fill="url(#lt-base)"/>'
              '<rect x="777" y="1078" width="317" height="22" rx="11" fill="#9DA0A4"/>'
              '<rect x="130" y="1143" width="119" height="5" rx="2" fill="#434343"/>'
              '<rect x="1623" y="1143" width="119" height="5" rx="2" fill="#434343"/></svg>')


def build_case_rows(cs, cases):
    p = "../../"
    others = [case_card(c, p) for c in cases if c["slug"] != cs["slug"]] + [gated_card(g, p) for g in GATED]
    others = [case_card(c, p) for c in cases if c["slug"] != cs["slug"]] + [gated_card(g, p) for g in GATED]
    rail, tl_script = timeline_rail(cs)
    rows_html = render_rows(cs, p)
    body_rows = f'<div class="x-tl-wrap">{rail}<div class="x-tl-main">{rows_html}</div></div>' if rail else rows_html
    wide = " x-page-wide" if cs.get("page") == "wide" else ""
    # META|accent=#hex,#hover,#subtle,#on-brand: per case study highlight color
    acc = cs.get("accent", "")
    style = ""
    if acc:
        a_, h_, s_, o_ = [x.strip() for x in acc.split(",")]
        style = f' style="--brand:{a_};--brand-hover:{h_};--brand-subtle:{s_};--on-brand:{o_};--focus:{h_}"'
    body = f"""<article class="x-case{wide}"{style}>
  {case_hero(cs, p)}
{body_rows}
</article>
{after_wide(shelf("More work", "Keep browsing", others).replace('id="work" ', ''), wide)}
{after_wide(contact_block("Want to work together?"), wide)}{tl_script}{VIDEO_SCRIPT if "<video" in rows_html else ""}"""
    return page(f"{cs['title']} — {SITE['name']}", cs["subtitle"], body, p, "work")


# ---------- about page ----------
ABOUT_MORE = [
    ("From graphic design to product",
     "I started out in graphic design and branding at Rileys and TC Energy. Then I moved into product, and I've since led design at Bolster, Geoforce IoT, Launchcode and RV Standby. My eye for detail came along with me."),
    ("Lots of different products",
     "I've worked on B2B tools and consumer apps, brand-new products and old systems that needed a refresh. So far that's included construction and renovation software, an IoT platform and a health and fitness app. Each one needed something a little different from me."),
    ("Always learning",
     "Outside of work I hang out in design communities, online and at Calgary UX. I've jumped into design contests, done some work for a non-profit, and I like mentoring and coaching other designers."),
]
ABOUT_STEPS = [
    ("person_search", "Research", "Empathize with users and understand their problems and needs. In a new industry I use ChatGPT and Claude to learn the basics fast, so my first interviews can go deeper."),
    ("palette", "Design guides", "Set up the style guide, design system and accessibility checklist, then turn them into a Markdown file that AI tools can build from."),
    ("route", "User stories", "Map the journey, write personas, and pin down goals and pain points. AI helps me sort my notes into themes, and I check each theme against what people actually said."),
    ("lightbulb", "Conceptualize", "Explore options, test technical feasibility, and build working prototypes with Claude and Figma Make, so people click through real data instead of static screens."),
    ("autorenew", "Define and iterate", "With AI I can try more versions in the same time. I keep the one that holds up best, document it, and get it ready for dev handoff."),
    ("code", "Dev handoff", "Align with developers, document decisions, and work closely with them through implementation. Engineers can generate on-brand screens from the same AI-ready design system I use."),
    ("monitoring", "Monitor and improve", "Collect feedback from customer success and users, track how the product performs, and find the next things to improve."),
]
ABOUT_AI = [
    ("bolt", "Faster, more real prototypes",
     "At Arcobi I set up a research and prototyping workflow with Claude, ChatGPT and Figma AI. I went from about one prototype every three days to three in the same time, and they worked well enough to click through in reviews, with filters, live calculations and spreadsheet exports."),
    ("menu_book", "A design system AI can read",
     "I turned our Figma design system into a Markdown file Claude could work from: tokens, component specs, layout patterns, usage and accessibility rules, and prompts. A product manager used it to build a branded market data dashboard without me, and engineers used it to generate dashboards for a new product."),
    ("groups", "Bringing the team along",
     "Colleagues in product, design, engineering, marketing and leadership picked up the workflow and now use it on their own. I also ran the early-access launch of an AI product built on the Model Context Protocol (MCP), from the PRD to the onboarding flow."),
]
ABOUT_CARD_ICONS = ("brush", "devices", "school")


def icon(name):
    return f'<span class="material-symbols-outlined" aria-hidden="true">{name}</span>'


STRENGTHS = [  # (label, score out of 10, color) clockwise from the top
    ("Research", 9, "#D48CF0"),
    ("Execution", 9, "#D6D64F"),
    ("Collaboration", 10, "#4FD18B"),
    ("Product thinking", 9, "#55A8F2"),
    ("Visual design", 9, "#F0A35E"),
]


def strength_chart():
    """Pentagon radar chart of product strengths, as inline SVG with HTML labels."""
    import math
    cx = cy = 150
    R = 118
    n = len(STRENGTHS)
    ang = [math.radians(-90 + 360 * i / n) for i in range(n)]
    pt = lambda i, r: (cx + r * math.cos(ang[i]), cy + r * math.sin(ang[i]))
    f = lambda x: f"{x:.1f}"
    rings = "".join(
        f'<polygon points="{" ".join(f(pt(i, R * k / 5)[0]) + "," + f(pt(i, R * k / 5)[1]) for i in range(n))}" class="rc-ring{" is-outer" if k == 5 else ""}"/>'
        for k in range(1, 6))
    spokes = "".join(f'<line x1="{cx}" y1="{cy}" x2="{f(pt(i, R)[0])}" y2="{f(pt(i, R)[1])}" class="rc-spoke"/>' for i in range(n))
    pts = [pt(i, R * s / 10) for i, (_, s, _) in enumerate(STRENGTHS)]
    defs, wedges, edges, dots = "", "", "", ""
    for i in range(n):
        j = (i + 1) % n
        (x1, y1), (x2, y2) = pts[i], pts[j]
        c1, c2 = STRENGTHS[i][2], STRENGTHS[j][2]
        defs += (f'<linearGradient id="rg{i}" gradientUnits="userSpaceOnUse" x1="{f(x1)}" y1="{f(y1)}" x2="{f(x2)}" y2="{f(y2)}">'
                 f'<stop offset="0" stop-color="{c1}"/><stop offset="1" stop-color="{c2}"/></linearGradient>')
        wedges += f'<polygon points="{cx},{cy} {f(x1)},{f(y1)} {f(x2)},{f(y2)}" fill="url(#rg{i})" class="rc-wedge"/>'
        edges += f'<line x1="{f(x1)}" y1="{f(y1)}" x2="{f(x2)}" y2="{f(y2)}" stroke="url(#rg{i})" class="rc-edge"/>'
    for i, (x, y) in enumerate(pts):
        c = STRENGTHS[i][2]
        dots += f'<line x1="{cx}" y1="{cy}" x2="{f(x)}" y2="{f(y)}" stroke="{c}" class="rc-ray"/><circle cx="{f(x)}" cy="{f(y)}" r="4" fill="var(--bg)" stroke="{c}" class="rc-dot"/>'
    labels = ""
    for i, (name, s, c) in enumerate(STRENGTHS):
        lx, ly = pt(i, R + 12)
        cs_ = math.cos(ang[i])
        side = "l" if cs_ < -0.3 else "r" if cs_ > 0.3 else ("t" if math.sin(ang[i]) < 0 else "b")
        labels += f'<span class="rc-label is-{side}" style="left:{lx / 3:.2f}%;top:{ly / 3:.2f}%;--c:{c}">{html.escape(name)}</span>'
    items = "".join(f"<li>{html.escape(nm)}: {s:g} out of 10</li>" for nm, s, _ in STRENGTHS)
    return (f'<div class="rc"><svg viewBox="0 0 300 300" aria-hidden="true" focusable="false"><defs>{defs}</defs>'
            f'{rings}{spokes}{wedges}{edges}{dots}</svg>{labels}</div>'
            f'<ul class="visually-hidden">{items}</ul>')


HOME_INTRO = """<p>I have 7+ years of experience turning complex business challenges into intuitive, scalable digital products, with a focus on enterprise SaaS, AI‑powered experiences, design systems and 0‑to‑1 product development.</p>"""
ABOUT_INTRO = """<p>I have 7+ years of experience turning complex business challenges into intuitive, scalable digital products.</p>
    <p>I specialize in enterprise SaaS, AI‑powered experiences, design systems, and 0‑to‑1 product development, with experience across energy, fintech, construction, and industrial IoT.</p>
    <p>I bridge design, technology, and business strategy to simplify complex workflows, accelerate product delivery, and drive measurable business outcomes.</p>"""
ROLES = ["product designer", "communicator", "problem solver", "project manager", "mentor"]


def bento_top(p, actions, intro):
    """Intro card ("I'm a ___." typing) and the product strengths card, shared by home and About."""
    roles = ROLES
    chart = strength_chart()
    return f"""  <div class="bento-card bento-intro">
    <div class="bento-hello"><img class="about-photo" src="{p}assets/dan-profile.png" alt="Portrait of Dan Guo" width="56" height="56"><p>Hi, I’m Dan.</p></div>
    <h1 class="bento-iam"><span class="visually-hidden">I’m a product designer, communicator, problem solver, project manager and mentor.</span><span aria-hidden="true">I’m a <em data-roles="{'|'.join(roles)}">{roles[0]}</em><i class="bento-caret"></i>.</span></h1>
    {intro}
    <div class="bento-bottom"><div class="hero-actions">{actions}</div><div class="bento-foot"><span data-date>Calgary</span><span data-clock></span></div></div>
  </div>

  <div class="bento-card bento-chart">
    <p class="bento-k">Product strengths</p>
    {chart}
  </div>"""


BENTO_SCRIPT = """<script>
(function(){
  var el=document.querySelector('[data-roles]');
  var still=window.matchMedia&&window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if(el&&!still){
    var words=el.getAttribute('data-roles').split('|'), w=0, n=words[0].length, del=false;
    (function step(){
      var word=words[w], wait=del?45:85;
      if(!del&&n===word.length){ del=true; wait=1800; }
      else if(del&&n===0){ del=false; w=(w+1)%words.length; wait=350; }
      else { n+=del?-1:1; }
      el.textContent=words[w].slice(0,n);
      setTimeout(step,wait);
    })();
  } else if(el) {
    // Reduce Motion is on: no typing animation or caret, just swap the whole word every few seconds
    document.querySelector('.bento-caret').style.display='none';
    var all=el.getAttribute('data-roles').split('|'), k=0;
    setInterval(function(){ k=(k+1)%all.length; el.textContent=all[k]; },2600);
  }
  var d=document.querySelector('[data-date]'), c=document.querySelector('[data-clock]');
  if(window.Intl&&c){
    var tz='America/Edmonton';
    var fd=new Intl.DateTimeFormat('en-CA',{weekday:'short',month:'short',day:'numeric',year:'numeric',timeZone:tz});
    var ft=new Intl.DateTimeFormat('en-GB',{hour:'2-digit',minute:'2-digit',second:'2-digit',hour12:false,timeZone:tz});
    var tick=function(){ var now=new Date(); d.textContent=fd.format(now)+' · Calgary'; c.textContent=ft.format(now); };
    tick(); setInterval(tick,1000);
  }
})();
</script>"""


def build_about():
    p = "../"
    more = "".join(
        f'<div class="about-item"><span class="about-icon">{icon(sh)}</span>'
        f'<dt>{html.escape(t)}</dt><dd>{html.escape(d)}</dd></div>'
        for sh, (t, d) in zip(ABOUT_CARD_ICONS, ABOUT_MORE))
    steps = "".join(
        f'<li><span class="about-mark">{icon(sh)}</span>'
        f'<span class="about-n">{i:02d}</span><h3>{html.escape(t)}</h3><p>{html.escape(d)}</p></li>'
        for i, (sh, t, d) in enumerate(ABOUT_STEPS, 1))
    ai = "".join(
        f'<div class="about-item"><span class="about-icon">{icon(sh)}</span>'
        f'<dt>{html.escape(t)}</dt><dd>{html.escape(d)}</dd></div>'
        for sh, t, d in ABOUT_AI)
    body = f"""<section class="about-bento" aria-label="About Dan">
{bento_top(p, f'<a class="btn btn-primary" href="{p}index.html#work">See my case studies</a><a class="btn btn-secondary" href="#contact">Get in touch</a>', ABOUT_INTRO)}
  <div class="bento-card bento-place">
    <p class="bento-k">Based in</p>
    <p class="bento-big">Calgary, AB</p>
    <p class="bento-sub"><span class="bento-dot" aria-hidden="true"></span>Mountain Time</p>
  </div>

  <div class="bento-card bento-years">
    <p class="bento-k">Experience</p>
    <dl class="bento-stats">
      <div><dt>6+</dt><dd>years of UI/UX and product design</dd></div>
      <div><dt>8</dt><dd>years of graphic design and branding</dd></div>
    </dl>
  </div>

  <figure class="bento-card bento-quote">
    <blockquote>“Be water, my friend.”</blockquote>
    <figcaption>Bruce Lee, and pretty much how I approach design. Every product, team and problem is a different shape, so I adjust how I work to fit it.</figcaption>
  </figure>
</section>
{BENTO_SCRIPT}

<section class="about-sec" aria-labelledby="more">
  <h2 id="more">A bit more about me</h2>
  <dl class="about-more">{more}</dl>
</section>

<section class="about-sec" aria-labelledby="ai">
  <h2 id="ai">How I use AI</h2>
  <p class="about-lede">AI is part of almost every step of my work now. It speeds up research and prototyping, and it lets people outside design build screens that look like the product. The judgment calls are still mine.</p>
  <dl class="about-more">{ai}</dl>
</section>

<section class="about-sec" aria-labelledby="how">
  <h2 id="how">How I work</h2>
  <p class="about-lede">This is roughly how I work. Every project bends it a bit, but these are the steps I keep coming back to, with AI in most of them.</p>
  <ol class="about-steps">{steps}</ol>
  <p class="about-lede about-end">Want to see it in action? My case studies walk through real projects and the calls I made along the way. <a href="{p}index.html#work">Take a look.</a></p>
</section>
{contact_block("Want to work together?")}"""
    names = ",".join(sorted(set(ABOUT_CARD_ICONS) | {sh for sh, _, _ in ABOUT_STEPS} | {sh for sh, _, _ in ABOUT_AI}))
    head = (f'<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined:opsz,wght,FILL,GRAD@24,300,0,0&icon_names={names}&display=block">\n'
            '<script>document.fonts&&document.fonts.load(\'24px "Material Symbols Outlined"\',"code").then(function(f){if(f.length)document.documentElement.classList.add("icons-ready")});</script>\n')
    return page(f"About — {SITE['name']}", "Dan Guo is a product designer in Calgary with more than six years of UI/UX and product design and eight years in graphic design and branding.", body, p, "about", head)


# ---------- design system page ----------
DS_COLORS = [
    ("Primitives", [("neutral-950", "#101212"), ("neutral-900", "#181B1B"), ("neutral-800", "#242828"), ("neutral-700", "#343939"),
                    ("neutral-400", "#9AA3A3"), ("neutral-50", "#F1F4F3"), ("teal-300", "#5FD6D6"), ("teal-400", "#04BFBF"), ("teal-950", "#062A2A")]),
    ("Semantic", [("bg", "neutral-950 · page"), ("bg-raised", "neutral-900 · cards, tiles"), ("bg-hover", "neutral-800 · chips, hover"),
                  ("line", "neutral-700 · outlines on chips and inputs"), ("text", "neutral-50 · body text"), ("text-muted", "neutral-400 · secondary text"),
                  ("brand", "teal-400 · logo, actions, accents"), ("brand-hover", "teal-300 · hover, focus ring"),
                  ("brand-subtle", "teal-950 · tinted chip"), ("on-brand", "#041D1D · text on teal")]),
]
DS_TYPE = [
    ("text-display", "Newsreader 400 · 40–76px", '<p class="statement" style="margin:0">Hi, I’m Dan</p>'),
    ("hero", "Newsreader 400 · 32–52px · case study hero, two lines, one teal italic accent", '<p style="margin:0;font-family:var(--font-serif);font-size:clamp(2rem,3.6vw,3.25rem);line-height:1.12;letter-spacing:-0.015em">Level up<br>in <em style="color:var(--brand)">six hours</em></p>'),
    ("text-5xl", "Newsreader 400 · 40px · page and section titles", '<p style="margin:0;font-family:var(--font-serif);font-size:var(--text-5xl);line-height:1.1">Selected work</p>'),
    ("section", "Newsreader 400 · 28–32px · case study section titles, teal", '<p style="margin:0;font-family:var(--font-serif);font-size:clamp(var(--text-2xl),2.6vw,var(--text-4xl));line-height:1.15;color:var(--brand)">Context</p>'),
    ("text-4xl", "Newsreader 400 · 32px", '<p style="margin:0;font-family:var(--font-serif);font-size:var(--text-4xl);line-height:1.15">Thirty-two</p>'),
    ("text-3xl", "Newsreader 400 · 30px · sub-section titles, quotes", '<p style="margin:0;font-family:var(--font-serif);font-size:var(--text-3xl);line-height:1.2">Thirty</p>'),
    ("text-2xl", "Schibsted 500 · 28px", '<p style="margin:0;font-size:var(--text-2xl);font-weight:500;line-height:1.2">Twenty-eight</p>'),
    ("text-xl", "Schibsted 500 · 24px", '<p style="margin:0;font-size:var(--text-xl);font-weight:500;line-height:1.25">Twenty-four</p>'),
    ("text-lg", "Schibsted 400 · 22px · lead text", '<p style="margin:0;font-size:var(--text-lg);line-height:1.3">Twenty-two</p>'),
    ("text-read", "Schibsted 500 · 18px · card titles", '<p style="margin:0;font-size:var(--text-read);font-weight:500">Company Intranet</p>'),
    ("text-read", "Newsreader 400 · 18px · case study text", '<p style="margin:0;font-family:var(--font-serif);font-size:var(--text-read)">The client’s legacy estimation process relied on paper forms and siloed spreadsheets.</p>'),
    ("text-md", "Schibsted 400 · 16px · interface, card descriptions", '<p style="margin:0">Have a product idea? Send me an email.</p>'),
    ("text-sm", "Schibsted 500 · 14px · nav, buttons, captions", '<p style="margin:0;font-size:var(--text-sm);font-weight:500">Request access</p>'),
    ("text-xs", "Schibsted 400 · 12px · chips, labels", '<p style="margin:0;font-size:var(--text-xs);color:var(--text-muted)">B2B SaaS</p>'),
]
DS_SPACE = [("space-1", 4), ("space-2", 8), ("space-3", 12), ("space-4", 16), ("space-5", 24), ("space-6", 32), ("space-7", 48), ("space-8", 64), ("space-9", 96), ("space-10", 128)]
DS_RADIUS = [("radius-xs", "4px · cards, buttons, inputs"), ("radius-sm", "6px · focus ring"), ("radius-md", "12px · case study images, tiles"), ("radius-lg", "20px · hero images"), ("radius-pill", "999px · chips")]


def build_design_system(cases):
    p = "../"
    sw = ""
    for group, items in DS_COLORS:
        cells = "".join(
            f'<div class="swatch"><i style="background:{v if v.startswith("#") else "var(--" + k + ")"}"></i><div><b>--{k}</b><span>{html.escape(v)}</span></div></div>'
            for k, v in items)
        sw += f'<h3>{group}</h3><div class="ds-grid">{cells}</div>'
    typ = "".join(f'<div class="ds-row"><code><b>--{k}</b>{html.escape(d)}</code><div>{ex}</div></div>' for k, d, ex in DS_TYPE)
    spc = "".join(f'<div class="ds-row"><code><b>--{k}</b>{px}px</code><div class="space-bar" style="width:{px}px"></div></div>' for k, px in DS_SPACE)
    rad = "".join(f'<div class="ds-row"><code><b>--{k}</b>{html.escape(d)}</code><div class="radius-box" style="border-radius:var(--{k})"></div></div>' for k, d in DS_RADIUS)
    sample = cases[0]
    toc = "".join(f'<li><a class="chip" href="#{a}">{t}</a></li>' for a, t in [("principles", "Principles"), ("color", "Color"), ("type", "Typography"), ("space", "Spacing"), ("radius", "Radius"), ("components", "Components"), ("motion", "Motion")])
    body = f"""<section class="ds-intro">
  <a class="back" href="{p}index.html">Home</a>
  <h1>Design system</h1>
  <p>The tokens and components this site is built from. Everything on this page is rendered with the site’s own stylesheet, so it always matches the live pages.</p>
  <ul class="ds-toc">{toc}</ul>
</section>

<section class="ds-sec" id="principles">
  <h2>Principles</h2>
  <p>Gallery shelf: the work is the picture, and everything around it stays quiet.</p>
  <ul class="ds-rules">
    <li><b>Show work whole.</b> Thumbnails and screenshots keep their real proportions. Nothing gets cropped to fit a box.</li>
    <li><b>One accent.</b> Teal comes from the logo and marks actions, links, focus and results. Nothing else is colored.</li>
    <li><b>Serif speaks, sans works.</b> Newsreader carries statements and long reading; Schibsted Grotesk carries interface and headings.</li>
    <li><b>No divider lines.</b> Space and type separate sections, never a rule. Lines only outline things you can click or read as one unit, like chips, buttons and inputs.</li>
    <li><b>One left edge.</b> Case study text, images, captions and results all start on the same left edge. Nothing is centered; reading text keeps a 41.5rem measure.</li>
    <li><b>One hero for every case study.</b> A serif statement over two lines with one teal italic accent, a sans subtitle over two lines, then tags. No hero image: the work starts below it.</li>
    <li><b>Tokens only.</b> New styles use the variables below; no one-off hex values or pixel sizes.</li>
  </ul>
</section>

<section class="ds-sec" id="color">
  <h2>Color</h2>
  <p>Primitives hold the raw values. Components only use the semantic names, so a palette change happens in one place.</p>
  {sw}
</section>

<section class="ds-sec" id="type">
  <h2>Typography</h2>
  <p>Two families, eight sizes. Every size lands on an even pixel value: 12, 14, 16, 18, 22, 24, 28, 30, 32, 40. Page titles are 40px. Body text stays at 16px or larger; reading text runs at 18px with a 40rem measure.</p>
  {typ}
</section>

<section class="ds-sec" id="space">
  <h2>Spacing</h2>
  <p>A 4px base. Small steps for inside components, large steps for the space between sections.</p>
  {spc}
</section>

<section class="ds-sec" id="radius">
  <h2>Radius</h2>
  <p>Larger surfaces get larger corners.</p>
  {rad}
</section>

<section class="ds-sec" id="components">
  <h2>Components</h2>
  <p>Each one as it appears on the site, with its class name.</p>

  <h3>Buttons</h3>
  <div class="ds-demo">
    <a class="btn btn-primary" href="#components">Email me</a>
    <a class="btn btn-secondary" href="#components">Resume</a>
    <button type="button" class="icon-btn" aria-label="Previous">{ARROW_L}</button>
    <button type="button" class="icon-btn" aria-label="Next">{ARROW_R}</button>
    <button type="button" class="icon-btn" aria-label="Disabled" disabled>{ARROW_R}</button>
  </div>
  <span class="ds-tag">.btn.btn-primary · .btn.btn-secondary · .icon-btn (disabled at the shelf’s ends)</span>

  <h3>Chips</h3>
  <div class="ds-demo">{chips(sample['tags'])}<span class="chip chip-brand">Shared on request</span></div>
  <span class="ds-tag">.chip · .chip.chip-brand</span>

  <h3>Shelf card</h3>
  <div class="ds-demo stack"><ul class="chips" style="display:block">{case_card(sample, p).replace('<li>', '<li style="list-style:none">')}</ul></div>
  <span class="ds-tag">.card › .card-media + .card-body. On the home page it sits in a two-column .shelf.grid (one column on phones); at the end of each case study it sits in a horizontal .shelf with arrows.</span>

  <h3>Metrics</h3>
  <div class="ds-demo stack"><dl class="stats" style="margin:0"><div><dt>6x</dt><dd>faster estimates</dd></div><div><dt>70%</dt><dd>error reduction</dd></div><div><dt>80%</dt><dd>user adoption</dd></div></dl></div>
  <span class="ds-tag">.stats</span>

  <h3>Process steps</h3>
  <div class="ds-demo stack"><ol class="steps" style="margin:0"><li><span class="step-n">1</span><span class="step-name">Empathize</span></li><li><span class="step-n">2</span><span class="step-name">Define</span></li><li><span class="step-n">3</span><span class="step-name">Design &amp; development</span></li></ol></div>
  <span class="ds-tag">.steps (only for real sequences)</span>

  <h3>Statement, quote and caption</h3>
  <div class="ds-demo stack"><div class="prose">
    <p class="hmw">How might we streamline the sales-to-operations workflow?</p>
    <blockquote><p>“The design team was able to adapt to our requests without missing a beat.”</p><cite>The client</cite></blockquote>
    <p class="caption">Home page: main search bar and divisions.</p>
  </div></div>
  <span class="ds-tag">.hmw · blockquote · .caption</span>
</section>

<section class="ds-sec" id="motion">
  <h2>Motion</h2>
  <p>One orchestrated moment and small responses to input. All of it turns off when the visitor asks for reduced motion.</p>
  <ul class="ds-rules">
    <li><b>Page load:</b> no entrance animation; pages appear as they are.</li>
    <li><b>Feedback:</b> buttons and borders change color over --dur-fast (150ms); shelf images scale 1.5% on hover over --dur-med (300ms).</li>
    <li><b>Focus:</b> a 2px --focus outline on every interactive element.</li>
  </ul>
</section>"""
    return page(f"Design system — {SITE['name']}", "Tokens and components for Dan Guo’s portfolio site.", body, p)


def write_sitemap():
    """List every built page in sitemap.xml for the custom domain."""
    domain = SITE.get("domain", "danguodesign.com")
    urls = []
    for root, _, files in os.walk(OUT):
        for fn in files:
            if fn == "index.html":
                rel = os.path.relpath(os.path.join(root, fn), OUT).replace(os.sep, "/")
                urls.append("https://" + domain + "/" + rel[: -len("index.html")])
    body = "".join(f"<url><loc>{u}</loc></url>" for u in sorted(urls))
    with open(os.path.join(OUT, "sitemap.xml"), "w") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + body + "</urlset>\n")


def main():
    cases = [parse(os.path.join(ROOT, "content", f"{n}.txt")) for n in ORDER]
    process_thumbs()
    os.makedirs(os.path.join(OUT, "assets"), exist_ok=True)
    # custom domain for GitHub Pages (also set under repo Settings > Pages > Custom domain)
    domain = SITE.get("domain", "danguodesign.com")
    with open(os.path.join(OUT, "CNAME"), "w") as f:
        f.write(domain + "\n")
    with open(os.path.join(OUT, "robots.txt"), "w") as f:
        f.write(f"User-agent: *\nAllow: /\n\nSitemap: https://{domain}/sitemap.xml\n")
    resume_src = os.path.join(ROOT, "src", "Resume_Product Designer_Dan Guo_2026.pdf")
    if os.path.exists(resume_src):
        shutil.copy(resume_src, os.path.join(OUT, SITE["resume"][6:]))
    for name in ("style.css", "favicon.svg", "Dglogo.png", "dan-profile.png", "topo.svg"):
        src = os.path.join(ROOT, "src", name)
        if os.path.exists(src):
            shutil.copy(src, os.path.join(OUT, "assets", name))
    for cs in cases:
        local = os.path.join(ROOT, "src", cs["slug"])
        if os.path.isdir(local):
            shutil.copytree(local, os.path.join(OUT, "assets", cs["slug"]), dirs_exist_ok=True)
    with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8") as f:
        f.write(build_home(cases))
    for cs in cases:
        d = os.path.join(OUT, "work", cs["slug"])
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "index.html"), "w", encoding="utf-8") as f:
            f.write(build_case(cs, cases))
    os.makedirs(os.path.join(OUT, "about"), exist_ok=True)
    with open(os.path.join(OUT, "about", "index.html"), "w", encoding="utf-8") as f:
        f.write(build_about())
    os.makedirs(os.path.join(OUT, "design-system"), exist_ok=True)
    with open(os.path.join(OUT, "design-system", "index.html"), "w", encoding="utf-8") as f:
        f.write(build_design_system(cases))
    with open(os.path.join(OUT, "404.html"), "w", encoding="utf-8") as f:
        f.write(page("Page not found", "Page not found",
                     '<section class="hero"><h1 class="nf">This page doesn’t exist.</h1><p class="bio"><a href="/">Go to the home page</a></p></section>', "/"))
    if SITE["email"] == "hello@example.com":
        print("Note: set PORTFOLIO_EMAIL to your address before publishing.")
    print("Built site/ with", 3 + len(cases), "pages")


if __name__ == "__main__":
    main()
    write_sitemap()
