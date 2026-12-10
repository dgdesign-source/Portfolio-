#!/usr/bin/env python3
"""Draw the line diagrams for the Arcobi case studies as inline-ready SVG.

The SVGs use the site's CSS variables (--text, --text-muted, --line, --brand),
so they follow the dark theme and each case study's accent color when build.py
inlines them with the SVG tag. Run once after editing, then rebuild:

  python3 tools/make_case_svgs.py && python3 build.py
"""
import os
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INK, QUIET, LINE, BRAND = "var(--text)", "var(--text-muted)", "var(--line)", "var(--brand)"
EDGE = "var(--text-muted)"
MONO = "ui-monospace, SFMono-Regular, Menlo, monospace"


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def text(x, y, s, size=13, fill=INK, weight=None, anchor=None, mono=False):
    a = f' text-anchor="{anchor}"' if anchor else ""
    w = f' font-weight="{weight}"' if weight else ""
    f = f' font-family="{MONO}"' if mono else ""
    return f'<text x="{x:g}" y="{y:g}" font-size="{size}" fill="{fill}"{w}{a}{f}>{esc(s)}</text>'


def svg(w, h, label, body, uid):
    marker = (f'<defs><marker id="{uid}-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" '
              f'orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="{EDGE}"/></marker>'
              f'<marker id="{uid}-arrow-b" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" '
              f'orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="{BRAND}"/></marker></defs>')
    return (f'<svg viewBox="24 0 {w-48} {h}" role="img" aria-label="{esc(label)}" xmlns="http://www.w3.org/2000/svg" '
            f'font-family="inherit">{marker}{body}</svg>\n')


def arrow(d, uid, brand=False, dash=False):
    m = f"{uid}-arrow-b" if brand else f"{uid}-arrow"
    c = BRAND if brand else EDGE
    da = ' stroke-dasharray="4 4"' if dash else ""
    return f'<path d="{d}" fill="none" stroke="{c}" stroke-width="1.25"{da} marker-end="url(#{m})"/>'


def icon(kind, cx, cy):
    s = f'fill="none" stroke="{INK}" stroke-width="1.25" stroke-linejoin="round" stroke-linecap="round"'
    star = (f'<path d="M{cx} {cy-11}L{cx+3} {cy-3}L{cx+11} {cy}L{cx+3} {cy+3}L{cx} {cy+11}L{cx-3} {cy+3}'
            f'L{cx-11} {cy}L{cx-3} {cy-3}Z" {s}/>')
    return {
        "play": f'<path d="M{cx-6} {cy-9}L{cx+9} {cy}L{cx-6} {cy+9}Z" {s}/>',
        "check": f'<path d="M{cx-10} {cy}L{cx-3} {cy+7}L{cx+10} {cy-7}" {s}/>',
        "bookmark": f'<path d="M{cx-8} {cy-11}H{cx+8}V{cy+11}L{cx} {cy+5}L{cx-8} {cy+11}Z" {s}/>',
        "share": (f'<g {s}><path d="M{cx-6} {cy-1}L{cx+6} {cy-7}M{cx-6} {cy+1}L{cx+6} {cy+7}"/>'
                  f'<circle cx="{cx-9}" cy="{cy}" r="3"/><circle cx="{cx+9}" cy="{cy-8}" r="3"/>'
                  f'<circle cx="{cx+9}" cy="{cy+8}" r="3"/></g>'),
        "target": f'<g {s}><circle cx="{cx}" cy="{cy}" r="9"/><circle cx="{cx}" cy="{cy}" r="2"/></g>',
        "layers": (f'<path d="M{cx-10} {cy-6}L{cx} {cy-11}L{cx+10} {cy-6}L{cx} {cy-1}Z'
                   f'M{cx-10} {cy}L{cx} {cy+5}L{cx+10} {cy}M{cx-10} {cy+6}L{cx} {cy+11}L{cx+10} {cy+6}" {s}/>'),
        "star": star,
        "verify": f'<g {s}><circle cx="{cx}" cy="{cy}" r="10"/><path d="M{cx-5} {cy}L{cx-1} {cy+4}L{cx+5} {cy-4}"/></g>',
        "compare": (f'<g {s}><rect x="{cx-11}" y="{cy-9}" width="13" height="15" rx="2"/>'
                    f'<rect x="{cx-2}" y="{cy-6}" width="13" height="15" rx="2"/></g>'),
        "person": f'<g {s}><circle cx="{cx}" cy="{cy-4}" r="4"/><path d="M{cx-7} {cy+8}Q{cx} {cy} {cx+7} {cy+8}"/></g>',
    }[kind]


def steps(uid, title, items, gates=None, loop=False):
    """A row of numbered steps: icon box, number, name, two description lines, optional gate under each."""
    n = len(items)
    left, right = 24, 736
    span = (right - left) / n
    dy = 14 if loop else 0
    cy, s = 92 + dy, 26
    xs = [left + span * (i + 0.5) for i in range(n)]
    body = [text(24, 30, title, 15, INK, 600)]
    if loop:  # a dashed line back from the last step to the first
        body.append(arrow(f"M{xs[-1]:g} {cy-s-2}V{cy-s-16}H{xs[0]:g}V{cy-s-3}", uid, brand=True, dash=True))
        body.append(text((xs[0] + xs[-1]) / 2, cy - s - 22, "next tool", 11.5, QUIET, anchor="middle", mono=True))
    for i in range(n - 1):
        body.append(arrow(f"M{xs[i]+s+10:g} {cy}H{xs[i+1]-s-10:g}", uid))
    if gates:
        body.append(f'<line x1="24" x2="736" y1="222" y2="222" stroke="{LINE}" stroke-width="1.25" stroke-dasharray="4 4"/>')
    for i, (ic, name, d1, d2) in enumerate(items):
        x = xs[i]
        body.append(f'<rect x="{x-s:g}" y="{cy-s}" width="{2*s}" height="{2*s}" rx="4" fill="none" stroke="{EDGE}" stroke-width="1.25"/>')
        body.append(icon(ic, round(x), cy))
        body.append(text(x, 142 + dy, f"{i+1:02d}", 11.5, QUIET, anchor="middle", mono=True))
        body.append(text(x, 164 + dy, name, 15, INK, 600, "middle"))
        body.append(text(x, 184 + dy, d1, 11.5, QUIET, anchor="middle"))
        body.append(text(x, 200 + dy, d2, 11.5, QUIET, anchor="middle"))
        if gates:
            body.append(f'<path d="M{x:g} 216l6 6l-6 6l-6 -6z" fill="{BRAND}"/>')
            body.append(text(x, 248, gates[i], 11.5, INK, anchor="middle"))
    return svg(760, (272 if gates else 222) + dy, title, "".join(body), uid)


def learning_loop():
    return steps("loop", "A new AI tool earns its place on real work before the team gets it", [
        ("play", "Try", "One low-risk task", "from a live project"),
        ("check", "Check", "Compare the output", "with work done by hand"),
        ("bookmark", "Keep", "Save it as a prompt,", "instruction or skill"),
        ("share", "Share", "With the team once it", "works more than once"),
    ], loop=True)


def prototype_method():
    return steps("proto", "Five steps, each closed by a check before the next starts", [
        ("target", "Frame", "Write the decision", "it must support"),
        ("layers", "Feed", "Design system, data,", "flow and edge cases"),
        ("star", "Generate", "Claude builds, I wire", "logic, state, export"),
        ("verify", "Verify", "Data, behaviour,", "brand, accessibility"),
        ("compare", "Review", "Several directions,", "decided in the room"),
    ], gates=["One-sentence question", "Inputs complete", "Works end to end", "Checklist passed", "Direction chosen"])


def research_split():
    uid = "res"
    xl, xr, w, h = 24, 412, 324, 48
    rows = [86, 150, 214]
    left = ["Explain market terms and rules", "Scan competitor and adjacent tools", "Draft themes from raw session notes"]
    right = ["Check domain claims with experts", "Decide which themes matter", "Turn findings into design calls"]
    b = [text(24, 30, "AI gets me to a first picture fast, the judgment calls stay with me", 15, INK, 600)]
    b.append(icon("star", 32, 64))
    b.append(text(50, 68, "01  AI, FIRST PASS", 11.5, QUIET, mono=True))
    b.append(icon("person", 420, 64))
    b.append(text(438, 68, "02  ME, JUDGMENT", 11.5, QUIET, mono=True))
    for y, l, r in zip(rows, left, right):
        b.append(f'<rect x="{xl}" y="{y}" width="{w}" height="{h}" rx="4" fill="none" stroke="{EDGE}" stroke-width="1.25"/>')
        b.append(text(xl + 16, y + 29, l))
        b.append(f'<rect x="{xr}" y="{y}" width="{w}" height="{h}" rx="4" fill="none" stroke="{EDGE}" stroke-width="1.25"/>')
        b.append(text(xr + 16, y + 29, r))
        b.append(f'<path d="M{xl+w} {y+24}H364M{xr-16} {y+24}H{xr}" stroke="{EDGE}" stroke-width="1.25"/>')
    b.append(f'<path d="M364 {rows[0]+24}V{rows[-1]+24}M{xr-16} {rows[0]+24}V{rows[-1]+24}" stroke="{EDGE}" stroke-width="1.25"/>')
    b.append(arrow(f"M364 {rows[1]+24}H{xr-18}", uid, brand=True))
    return svg(760, 286, "AI gets me to a first picture fast, the judgment calls stay with me", "".join(b), uid)


def ds_cards():
    w, h = 224, 116
    cells = [("tokens", "Tokens", "Colours, typography,", "spacing, corner radii"),
             ("grid", "Components", "Buttons, cards, tables, charts", "and how each behaves"),
             ("layout", "Layout patterns", "Navigation, dashboards,", "responsive arrangements"),
             ("rules", "Usage rules", "When to use which component,", "styling limits, accessibility"),
             ("code", "Examples", "Reference screens, code", "snippets, sample builds"),
             ("star", "AI guidance", "Prompts and instructions for", "agents using the system")]
    s = f'fill="none" stroke="{INK}" stroke-width="1.25" stroke-linejoin="round" stroke-linecap="round"'
    b = [text(24, 30, "Six parts, each one a lookup instead of a guess", 15, INK, 600)]
    for i, (ic, name, d1, d2) in enumerate(cells):
        x, y = 24 + (i % 3) * (w + 20), 52 + (i // 3) * (h + 16)
        b.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="none" stroke="{EDGE}" stroke-width="1.25"/>')
        if ic == "tokens":
            b.append(f'<g {s}>' + "".join(f'<rect x="{x+16+9*k}" y="{y+18}" width="6" height="14" rx="1"/>' for k in range(3)) + "</g>")
        elif ic == "grid":
            b.append(f'<g {s}>' + "".join(f'<rect x="{x+16+12*(k%2)}" y="{y+16+12*(k//2)}" width="8" height="8" rx="1"/>' for k in range(4)) + "</g>")
        elif ic == "layout":
            b.append(f'<g {s}><rect x="{x+16}" y="{y+16}" width="22" height="20" rx="2"/><path d="M{x+16} {y+22}H{x+38}M{x+23} {y+22}V{y+36}"/></g>')
        elif ic == "rules":
            b.append(f'<path d="' + "".join(f"M{x+16} {y+19+8*k}l2 2l4 -4M{x+26} {y+19+8*k}H{x+38}" for k in range(3)) + f'" {s}/>')
        elif ic == "code":
            b.append(f'<path d="M{x+22} {y+18}L{x+15} {y+26}L{x+22} {y+34}M{x+32} {y+18}L{x+39} {y+26}L{x+32} {y+34}M{x+29} {y+16}L{x+25} {y+36}" {s}/>')
        else:
            b.append(icon("star", x + 27, y + 26))
        b.append(text(x + w - 16, y + 30, f"{i+1:02d}", 11.5, QUIET, anchor="end", mono=True))
        b.append(text(x + 16, y + 62, name, 15, INK, 600))
        b.append(text(x + 16, y + 84, d1, 11.5, QUIET))
        b.append(text(x + 16, y + 100, d2, 11.5, QUIET))
    return svg(760, 324, "Six parts, each one a lookup instead of a guess", "".join(b), "cards")


def ds_flow():
    uid = "dsflow"
    fx, fw, fy, fh = 24, 220, 60, 200
    cx, cy, s = 330, 160, 28
    ox, ow, oh, bus = 412, 324, 48, 384
    outs = [(84, "Product manager", "Built a branded market-data dashboard"),
            (136, "Engineers", "Branded dashboards for the MCP early access"),
            (188, "Colleagues in five functions", "Picked up the AI workflows on their own")]
    parts = ["Tokens", "Components", "Layout patterns", "Usage rules", "Examples", "AI guidance"]
    b = [text(24, 30, "One document let people outside design build on-brand work", 15, INK, 600)]
    b.append(f'<rect x="{fx}" y="{fy}" width="{fw}" height="{fh}" rx="4" fill="{BRAND}" fill-opacity="0.08" stroke="{BRAND}" stroke-width="1.5"/>')
    b.append(f'<path d="M{fx+16} {fy+12}h9l5 5v13h-14z" fill="none" stroke="{INK}" stroke-width="1.25" stroke-linejoin="round"/>')
    b.append(text(fx + 40, fy + 26, "design-system.md", 12, INK, mono=True))
    b.append(f'<line x1="{fx}" x2="{fx+fw}" y1="{fy+40}" y2="{fy+40}" stroke="{BRAND}"/>')
    for i, p in enumerate(parts):
        b.append(text(fx + 16, fy + 64 + 24 * i, f"{i+1:02d}", 11.5, QUIET, mono=True))
        b.append(text(fx + 44, fy + 64 + 24 * i, p))
    b.append(arrow(f"M{fx+fw} {cy}H{cx-s-2}", uid))
    b.append(f'<path d="M{cx+s} {cy}H{bus}M{bus} {outs[0][0]+oh//2}V{outs[-1][0]+oh//2}" fill="none" stroke="{EDGE}" stroke-width="1.25"/>')
    b.append(f'<rect x="{cx-s}" y="{cy-s}" width="{2*s}" height="{2*s}" rx="4" fill="none" stroke="{EDGE}" stroke-width="1.25"/>')
    b.append(icon("star", cx, cy))
    b.append(text(cx, cy + s + 20, "Claude", 13, INK, 600, "middle"))
    b.append(text(cx, cy + s + 36, "reads it first", 11.5, QUIET, anchor="middle"))
    for y, name, sub in outs:
        b.append(arrow(f"M{bus} {y+oh//2}H{ox-2}", uid))
        b.append(f'<rect x="{ox}" y="{y}" width="{ow}" height="{oh}" rx="4" fill="none" stroke="{EDGE}" stroke-width="1.25"/>')
        b.append(text(ox + 16, y + 20, name, 13, INK, 600))
        b.append(text(ox + 16, y + 37, sub, 11.5, QUIET))
    return svg(760, 284, "One document let people outside design build on-brand work", "".join(b), uid)


def gantt():
    uid = "gantt"
    tasks = [("Requirements discovery", "2026-09-01", "2026-09-03", 1), ("PRD v1", "2026-09-02", "2026-09-04", 1),
             ("Backlog and delivery plan", "2026-09-03", "2026-09-04", 1),
             ("Setup-to-conversation journey", "2026-09-03", "2026-09-10", 1),
             ("Traceable access keys", "2026-09-08", "2026-09-11", 0), ("Onboarding prototype", "2026-09-08", "2026-09-14", 1),
             ("Server and connector build", "2026-09-09", "2026-09-18", 0),
             ("Branded dashboard templates", "2026-09-15", "2026-09-18", 0), ("Usage monitoring", "2026-09-16", "2026-09-22", 0),
             ("Setup guide and docs", "2026-09-17", "2026-09-24", 1), ("Baseline testing", "2026-09-21", "2026-09-24", 1),
             ("Risk review, launch checklist", "2026-09-23", "2026-09-25", 1),
             ("Early-access recruiting", "2026-09-21", "2026-09-25", 0), ("Key distribution and launch", "2026-09-29", "2026-09-30", 1),
             ("Feedback and retro", "2026-10-01", "2026-10-01", 1)]
    ms = [("2026-09-04", "PRD and plan", "signed off", "a"), ("2026-09-11", "Journey and key", "model approved", "b"),
          ("2026-09-18", "MVP build", "in internal QA", "a"), ("2026-09-25", "Tested, launch", "checklist ready", "b"),
          ("2026-10-01", "Keys issued,", "early access live", "a")]
    lo = date.fromisoformat("2026-09-01")
    x0, u = 248, 15
    X = lambda d: x0 + (date.fromisoformat(d) - lo).days * u
    xe = x0 + 31 * u
    b = [text(24, 30, "One month from requirements to early-access launch", 15, INK, 600)]
    b.append(f'<rect x="24" y="46" width="14" height="10" rx="2" fill="{BRAND}" fill-opacity="0.2" stroke="{BRAND}" stroke-width="1.25"/>')
    b.append(text(46, 55, "Me, as PM and designer", 11.5, QUIET))
    b.append(f'<rect x="200" y="46" width="14" height="10" rx="2" fill="{EDGE}" fill-opacity="0.15" stroke="{EDGE}" stroke-width="1.25"/>')
    b.append(text(222, 55, "Engineering and sales", 11.5, QUIET))
    b.append(text(736, 55, "illustrative recreation", 11.5, QUIET, anchor="end", mono=True))
    for i, lab in enumerate(["Sep 1", "Sep 8", "Sep 15", "Sep 22", "Sep 29"]):
        x = x0 + 7 * i * u
        b.append(f'<line x1="{x}" x2="{x}" y1="92" y2="464" stroke="{LINE}"/>')
        b.append(text(x + 4, 84, lab, 11.5, QUIET, mono=True))
    b.append(f'<line x1="{xe}" x2="{xe}" y1="92" y2="464" stroke="{LINE}"/>')
    b.append(f'<line x1="{x0}" x2="{xe}" y1="92" y2="92" stroke="{EDGE}" stroke-width="1.25"/>')
    for i, (name, s, e, mine) in enumerate(tasks):
        y = 112 + 24 * i
        c = BRAND if mine else EDGE
        op = "0.2" if mine else "0.15"
        b.append(f'<rect x="{X(s)+1}" y="{y-6}" width="{X(e)-X(s)+u-2}" height="12" rx="3" fill="{c}" fill-opacity="{op}" stroke="{c}" stroke-width="1.25"/>')
        b.append(text(24, y + 4, name))
    b.append(f'<line x1="24" x2="{xe}" y1="464" y2="464" stroke="{EDGE}" stroke-width="1.25"/>')
    b.append(text(24, 488, "WEEKLY DELIVERABLE", 11.5, QUIET, mono=True))
    for d, l1, l2, row in ms:
        mx = X(d) + u / 2
        b.append(f'<path d="M{mx:g} 476l6 6l-6 6l-6 -6z" fill="{BRAND}"/>')
        ya = 506 if row == "a" else 540
        if row == "b":
            b.append(f'<path d="M{mx:g} 490V524" stroke="{LINE}" stroke-width="1.25"/>')
        last = d == "2026-10-01"
        tx, an = (xe, "end") if last else (mx, "middle")
        b.append(text(tx, ya, l1, 11.5, INK, anchor=an))
        b.append(text(tx, ya + 16, l2, 11.5, QUIET, anchor=an))
    return svg(760, 584, "One month from requirements to early-access launch", "".join(b), uid)


def journey():
    return steps("journey", "From early-access invite to first question in three steps", [
        ("bookmark", "Get a key", "One traceable key", "per participant"),
        ("layers", "Connect", "A setup guide for", "Claude or ChatGPT"),
        ("star", "Ask", "Start with a question", "they already ask"),
    ])


OUT = {
    "design-with-ai": {"learning-loop.svg": learning_loop, "research-split.svg": research_split,
                       "prototype-method.svg": prototype_method, "design-system-parts.svg": ds_cards,
                       "design-system-flow.svg": ds_flow},
    "arcobi-mcp": {"journey.svg": journey, "delivery-plan.svg": gantt},
}

if __name__ == "__main__":
    for slug, files in OUT.items():
        d = os.path.join(ROOT, "src", slug)
        os.makedirs(d, exist_ok=True)
        for name, fn in files.items():
            with open(os.path.join(d, name), "w", encoding="utf-8") as f:
                f.write(fn())
            print("wrote", os.path.join("src", slug, name))
