#!/usr/bin/env python3
"""Build the portfolio into ./site as plain static HTML.

  PORTFOLIO_EMAIL=you@domain.com python3 build.py              build
  PORTFOLIO_EMAIL=you@domain.com python3 build.py --download   download images + resume into site/assets, then build

Edit case studies in content/*.txt and settings in SITE below, then rebuild.
"""
import html, os, re, sys, shutil, urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "site")
S3 = "https://uxfolio-prod.s3.us-east-1.amazonaws.com/5f9b8b8525654400048afe9f"
S3T = "https://uxfolio-prod.s3.us-east-1.amazonaws.com/uploads/processed/5f9b8b8525654400048afe9f/project"

SITE = {
    "name": "Dan Guo",
    "role": "Product designer",
    "email": os.environ.get("PORTFOLIO_EMAIL", "hello@example.com"),
    "linkedin": "https://www.linkedin.com/in/dan-guo/",
    "resume": S3 + "/Resume_Product_Designer_Dan_Guo_2026_d8G.pdf",
    "url": "",  # set to https://yourdomain.com once live, for social previews
    "bio": "I’m a product designer driven by a passion for crafting intuitive, user-focused experiences that make a significant impact. I thrive in both collaborative teams and independent settings, developing elegant solutions for complex challenges.",
}
ORDER = ["smartops", "sprint", "intranet"]
GATED = [
    {"title": "Legacy asset management platform modernization",
     "kind": "B2B SaaS platform redesign",
     "thumb": S3T + "/64f2614137753900025d2965/thumbnail/Frame_5810-bfabcc83-cded-4557-994d-84abc7ad8625.webp",
     "note": "Under NDA. Email me for the password."},
    {"title": "An all-in-one platform for construction and renovation",
     "kind": "B2B2C SaaS platform",
     "thumb": S3T + "/6aecb00d116e481d2697dcff/thumbnail/Frame_5813-4455ed8d-adf4-4139-881b-139f0bd832ad.webp",
     "note": "Email me for a link to the Figma case study deck."},
]
SIDE = [{"title": "Sushi restaurant mobile app", "desc": "Ordering, reservations and membership in one app.",
         "img": S3 + "/624541c51325818baceb67be/QVTq8Upfme4JGa9R.png",
         "href": "https://www.behance.net/gallery/87672995/SHO-Sushi-app-design", "cta": "View on Behance"}]

DOWNLOAD = "--download" in sys.argv


# ---------- assets ----------
def local_name(url):
    rel = url.split("5f9b8b8525654400048afe9f/", 1)[-1]
    rel = rel.replace("project/", "").replace("thumbnail/", "thumb-")
    return "assets/files/" + re.sub(r"[^A-Za-z0-9._/-]", "_", rel)


def asset(url, prefix):
    """Local copy if downloaded, otherwise the original remote URL."""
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
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)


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


# ---------- pages ----------
def page(title, desc, body, prefix, current=""):
    work_cur = ' aria-current="page"' if current == "work" else ""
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
<link rel="stylesheet" href="{prefix}assets/style.css">
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="site-head">
  <a class="mark" href="{prefix}index.html" aria-label="Dan Guo, home"><img src="{prefix}assets/Dglogo.png" alt="" width="36" height="36"></a>
  <nav aria-label="Main">
    <a href="{prefix}index.html#work"{work_cur}>Work</a>
    <a href="{resume}">Resume</a>
    <a href="{SITE['linkedin']}">LinkedIn</a>
    <a class="nav-cta" href="mailto:{mail}">Email me</a>
  </nav>
</header>
<main id="main">
{body}
</main>
<footer class="site-foot">
  <p>{SITE['name']}, {SITE['role'].lower()}</p>
  <p class="foot-links"><a href="mailto:{mail}">Email</a><a href="{SITE['linkedin']}">LinkedIn</a><a href="{resume}">Resume</a></p>
</footer>
<script>
document.querySelectorAll('[data-copy]').forEach(function(b){{
  b.addEventListener('click',function(){{
    navigator.clipboard.writeText(b.dataset.copy).then(function(){{
      var t=b.textContent;b.textContent='Copied';b.classList.add('done');
      setTimeout(function(){{b.textContent=t;b.classList.remove('done')}},1800);
    }});
  }});
}});
</script>
</body>
</html>
"""


def contact_block(heading):
    e = SITE["email"]
    return f"""<section class="contact" id="contact">
  <h2>{heading}</h2>
  <p>Have a product idea, want to talk through a project, or need a designer? Send me an email.</p>
  <div class="contact-row">
    <a class="email-big" href="mailto:{e}">{e}</a>
    <button type="button" class="copy" data-copy="{e}">Copy address</button>
  </div>
</section>"""


def build_home(cases):
    p = ""
    rows = []
    for cs in cases:
        tags = "".join(f"<li>{html.escape(t)}</li>" for t in cs["tags"])
        rows.append(f"""<li class="case">
  <a href="work/{cs['slug']}/index.html">
    <img src="{asset(cs['thumb'], p)}" alt="" loading="lazy">
    <div class="case-text">
      <h3>{html.escape(cs['title'])}</h3>
      <p>{html.escape(cs['subtitle'])}</p>
      <ul class="tags">{tags}</ul>
    </div>
  </a>
</li>""")
    gated = "".join(f"""<li class="gated">
  <img src="{asset(g['thumb'], p)}" alt="" loading="lazy">
  <div>
    <p class="kind">{html.escape(g['kind'])}</p>
    <h3>{html.escape(g['title'])}</h3>
    <p>{html.escape(g['note'])}</p>
    <a href="mailto:{SITE['email']}?subject={html.escape(g['title'])}">Request access</a>
  </div>
</li>""" for g in GATED)
    side = "".join(f"""<li class="side">
  <img src="{asset(s['img'], p)}" alt="" loading="lazy">
  <div><h3>{html.escape(s['title'])}</h3><p>{html.escape(s['desc'])}</p><a href="{s['href']}">{html.escape(s['cta'])}</a></div>
</li>""" for s in SIDE)

    body = f"""<section class="hero">
  <div class="frame">
    <span class="frame-label" aria-hidden="true">{html.escape(SITE['role'])}</span>
    <h1>{SITE['name']}</h1>
    <i class="h tl"></i><i class="h tr"></i><i class="h bl"></i><i class="h br"></i>
  </div>
  <p class="role">I design B2B tools and internal platforms for the people who run the work.</p>
  <p class="bio">{html.escape(SITE['bio'])}</p>
</section>

<section class="work" id="work">
  <h2>Case studies</h2>
  <ol class="cases">
{''.join(rows)}
  </ol>
  <h2 class="sub">Shared on request</h2>
  <ul class="gated-list">{gated}</ul>
  <h2 class="sub">Side projects</h2>
  <ul class="side-list">{side}</ul>
</section>

{contact_block("Let’s talk")}"""
    return page(f"{SITE['name']} — {SITE['role']}", SITE["bio"], body, p, "home")


def build_case(cs, cases):
    p = "../../"
    hero = f'<img class="cs-hero" src="{asset(cs["thumb"], p)}" alt="">' if cs.get("hero") == "thumb" else ""
    others = [c for c in cases if c["slug"] != cs["slug"]]
    more = "".join(f"""<li><a href="{p}work/{o['slug']}/index.html"><img src="{asset(o['thumb'], p)}" alt="" loading="lazy"><span>{html.escape(o['title'])}</span></a></li>""" for o in others)
    tags = "".join(f"<li>{html.escape(t)}</li>" for t in cs["tags"])
    body = f"""<article class="cs">
  <header class="cs-head">
    <a class="back" href="{p}index.html#work">All work</a>
    <h1>{html.escape(cs['title'])}</h1>
    <p class="cs-sub">{html.escape(cs['subtitle'])}</p>
    <ul class="tags">{tags}</ul>
  </header>
  {hero}
  <div class="prose">
{render_blocks(cs, p)}
  </div>
</article>
<section class="more">
  <h2>More case studies</h2>
  <ul>{more}</ul>
</section>
{contact_block("Want to work together?")}"""
    return page(f"{cs['title']} — {SITE['name']}", cs["subtitle"], body, p, "work")


def main():
    cases = [parse(os.path.join(ROOT, "content", f"{n}.txt")) for n in ORDER]
    os.makedirs(os.path.join(OUT, "assets"), exist_ok=True)
    for name in ("style.css", "favicon.svg", "Dglogo.png"):
        src = os.path.join(ROOT, "src", name)
        if os.path.exists(src):
            shutil.copy(src, os.path.join(OUT, "assets", name))
    with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8") as f:
        f.write(build_home(cases))
    for cs in cases:
        d = os.path.join(OUT, "work", cs["slug"])
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "index.html"), "w", encoding="utf-8") as f:
            f.write(build_case(cs, cases))
    with open(os.path.join(OUT, "404.html"), "w", encoding="utf-8") as f:
        f.write(page("Page not found", "Page not found",
                     '<section class="hero"><h1 class="nf">This page doesn’t exist.</h1><p class="bio"><a href="/">Go to the home page</a></p></section>', "/"))
    if SITE["email"] == "hello@example.com":
        print("Note: set PORTFOLIO_EMAIL to your address before publishing.")
    print("Built site/ with", 1 + len(cases), "pages")


if __name__ == "__main__":
    main()
