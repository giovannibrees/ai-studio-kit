#!/usr/bin/env python3
"""Build PROCESS.md and process.html from process_steps.json (one source, so they never drift).

Usage: python3 process_build.py [html_out]
"""
import json, sys, html
from pathlib import Path

ROOT = Path(__file__).parent
D = json.loads((ROOT / "process_steps.json").read_text())
E = html.escape
WHO = D.get("approver", "the client")
n_steps = sum(len(p["steps"]) for p in D["phases"])
n_gates = sum(1 for p in D["phases"] if p["gate"])


def md():
    out = [f"# PROCESS: every step from script to final video (binding, {D['version']})", "",
           "Built from `process_steps.json` by `process_build.py`. Edit the JSON, never this file.",
           "This is the follow list. Every step is done, in order, for every video. No exceptions.", "",
           "## Always"]
    out += [f"- {a}" for a in D["always"]]
    for p in D["phases"]:
        out += ["", f"## Step {p['id']}. {p['name']}"]
        for i, s in enumerate(p["steps"], 1):
            line = f"{p['id']}.{i} {s['t']}"
            if s.get("tool"):
                line += f" (`{s['tool']}`)"
            if s.get("why"):
                line += f" Why: {s['why']}"
            out.append(f"- {line}")
        if p["gate"]:
            out.append(f"- **{p['gate']}**")
    return "\n".join(out) + "\n"


def page():
    stations = "".join(
        f'<a class="st{" g" if p["gate"] else ""}" href="#p{p["id"]}"><span class="dot"></span>'
        f'<b>{E(p["id"])}</b><span class="nm">{E(p["name"])}</span>'
        f'<span class="ct">{len(p["steps"])} steps{" · gate" if p["gate"] else ""}</span></a>'
        for p in D["phases"])
    always = "".join(f"<li>{E(a)}</li>" for a in D["always"])
    secs = []
    for p in D["phases"]:
        rows = []
        for i, s in enumerate(p["steps"], 1):
            extra = ""
            if s.get("tool"):
                extra += f'<code>{E(s["tool"])}</code>'
            if s.get("why"):
                extra += f'<span class="why">Why: {E(s["why"])}</span>'
            rows.append(f'<li><span class="no">{p["id"]}.{i}</span><div><p>{E(s["t"])}</p>{extra}</div></li>')
        gate = f'<div class="gate">{E(p["gate"])}</div>' if p["gate"] else ""
        secs.append(f'<section class="band ph" id="p{p["id"]}"><div class="in"><h2><span>{p["id"]}</span>{E(p["name"])}</h2>'
                    f'<ol>{"".join(rows)}</ol>{gate}</div></section>')
    return f"""<title>{E(D['title'])}</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Inter+Tight:wght@600;700&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
<style>
/* VOICE work: a binding operating procedure
   IDEA a transit line map: each phase a station, gates are hard stops
   PICTURE the full line of 9 stations with coral gate stops, step counts on each
   COLOUR deep green ground for the first screen, white below, lime-white text, coral for gates
   TYPE Inter Tight 700 + Inter
   LAYOUT title and counts across the top, the line full width beneath; phone: the line turns vertical */
:root{{color-scheme:light dark;--bg:light-dark(#fff,#0c1412);--ink:light-dark(#0f1a17,#e8efe9);--mut:light-dark(#4f5f5a,#9fb0aa);--rule:light-dark(#dfe6e2,#24322e);--grn:#00463c;--lime:#e6f5c8;--coral:#ff6f59;--soft:light-dark(#f2f7f4,#121d1a)}}
:root[data-theme=light]{{color-scheme:light}}:root[data-theme=dark]{{color-scheme:dark}}
*{{box-sizing:border-box;min-width:0}}
body{{background:var(--bg);color:var(--ink);font:16px/1.55 Inter,system-ui,sans-serif;margin:0;overflow-x:clip}}
.band{{padding-block:clamp(28px,4vw,56px);padding-left:max(5vw,16px,env(safe-area-inset-left,0px));padding-right:max(5vw,16px,env(safe-area-inset-right,0px))}}
.in{{max-width:1240px;margin:0 auto}}
.top{{background:var(--grn);color:var(--lime);margin-top:calc(-1*env(safe-area-inset-top,0px));padding-top:calc(env(safe-area-inset-top,0px) + 3rem)}}
h1{{font:700 clamp(32px,5vw,52px)/1.05 'Inter Tight',sans-serif;letter-spacing:-.02em;margin:0 0 12px;color:#fff}}
.lead{{max-width:62ch;margin:0;font-size:17px}}
.figs{{display:flex;flex-wrap:wrap;gap:28px;margin:22px 0 34px}}
.figs div{{font-size:14px}}.figs b{{display:block;font:700 34px/1 'Inter Tight',sans-serif;color:#fff}}
.line{{display:grid;grid-template-columns:repeat(9,minmax(0,1fr));position:relative}}
.line::before{{content:"";position:absolute;left:4%;right:4%;top:11px;height:6px;background:var(--lime);border-radius:3px}}
.st{{position:relative;display:flex;flex-direction:column;align-items:center;text-align:center;gap:4px;color:var(--lime);text-decoration:none;padding:0 4px}}
.dot{{width:28px;height:28px;border-radius:50%;background:var(--grn);border:6px solid var(--lime);position:relative;z-index:1}}
.st.g .dot{{border-color:var(--coral);background:#fff}}
.st b{{font:700 22px/1 'Inter Tight',sans-serif;color:#fff;margin-top:4px}}
.nm{{font-weight:600;font-size:14px;line-height:1.25}}.ct{{font-size:13px;opacity:.8}}
.st:hover .nm,.st:focus-visible .nm{{text-decoration:underline}}
.key{{margin-top:22px;font-size:14px;display:flex;gap:18px;flex-wrap:wrap}}
.key i{{display:inline-block;width:14px;height:14px;border-radius:50%;vertical-align:-2px;margin-right:6px;border:4px solid var(--lime)}}.key i.c{{border-color:var(--coral);background:#fff}}
.always{{background:var(--soft);border-bottom:1px solid var(--rule)}}
.always h2,.ph h2{{font:700 26px/1.1 'Inter Tight',sans-serif;letter-spacing:-.01em;margin:0 0 14px}}
.always ul{{margin:0;padding-left:20px;columns:2 420px;column-gap:40px}}.always li{{margin-bottom:8px;break-inside:avoid}}
.ph{{border-bottom:1px solid var(--rule)}}
.ph h2{{display:flex;gap:14px;align-items:baseline}}.ph h2 span{{color:var(--grn);font-size:34px}}
:root[data-theme=dark] .ph h2 span{{color:#7fd3a8}}
@media(prefers-color-scheme:dark){{:root:not([data-theme=light]) .ph h2 span{{color:#7fd3a8}}}}
ol{{list-style:none;margin:0;padding:0;display:grid;gap:0}}
ol li{{display:grid;grid-template-columns:3.2em minmax(0,1fr);gap:12px;padding:12px 0;border-top:1px solid var(--rule)}}
.no{{font:600 15px/1.6 'Inter Tight',sans-serif;color:var(--mut);font-variant-numeric:tabular-nums}}
ol p{{margin:0;max-width:78ch}}
code{{display:inline-block;margin-top:6px;font:500 13px/1.4 ui-monospace,Menlo,monospace;background:var(--soft);border:1px solid var(--rule);border-radius:4px;padding:2px 6px;margin-right:8px;overflow-wrap:anywhere}}
.why{{display:block;margin-top:6px;font-size:14px;color:var(--mut)}}
.gate{{margin-top:16px;padding:14px 16px;border-left:6px solid var(--coral);background:color-mix(in srgb,var(--coral) 12%,var(--bg));font-weight:600}}
@media(max-width:760px){{
.line{{grid-template-columns:1fr;gap:14px}}
.line::before{{left:11px;right:auto;top:14px;bottom:14px;width:6px;height:auto}}
.st{{flex-direction:row;align-items:center;text-align:left;gap:12px}}
.st b{{margin:0;width:1.2em}}.ct{{margin-left:auto;white-space:nowrap}}
}}
</style>
<header class="band top"><div class="in">
<h1>Video production steps</h1>
<p class="lead">Every step from the first script draft to the delivered film. This is the follow list: each step is done, in order, for every video, and a gate is a hard stop until {WHO} says yes.</p>
<div class="figs"><div><b>{len(D['phases'])}</b>phases</div><div><b>{n_steps}</b>steps</div><div><b>{n_gates}</b>gated phases</div><div><b>{E(D['version'])}</b>version</div></div>
<nav class="line" aria-label="Phases">{stations}</nav>
<div class="key"><span><i></i>Phase</span><span><i class="c"></i>Ends at a gate: stop until {WHO} approves</span></div>
</div></header>
<section class="band always"><div class="in"><h2>Always, at every step</h2><ul>{always}</ul></div></section>
{''.join(secs)}
<footer class="band"><div class="in" style="color:var(--mut);font-size:14px">Source: process_steps.json in this repo, built by process_build.py into PROCESS.md and this page.</div></footer>
"""


(ROOT / "PROCESS.md").write_text(md())
out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "process.html"
out.write_text(page())
print(f"PROCESS.md and {out}: {len(D['phases'])} phases, {n_steps} steps, {n_gates} gates")
