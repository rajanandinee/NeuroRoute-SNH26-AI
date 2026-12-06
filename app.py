import os, json, html, random
from collections import Counter
from datetime import datetime
import streamlit as st
from neuroroute import run, BACKEND, MODELS, LARGE_T, CONF_T

HERE = os.path.dirname(os.path.abspath(__file__))
st.set_page_config(page_title="NeuroRoute", page_icon="🧭", layout="wide",
                   initial_sidebar_state="collapsed")

CSS = """<style>
@import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,600;9..144,800&family=Caveat:wght@600&display=swap');
:root{--red:#E60023;--ink:#1c1b1a;--mute:#7a7670;--line:#EFE8DC;--serif:'Fraunces',Georgia,serif;--hand:'Caveat','Segoe Print',cursive;}
.stApp{background:#FBF7F0 radial-gradient(#E9DFCE 1.2px,transparent 1.2px) 0 0/24px 24px;}
header[data-testid="stHeader"],#MainMenu,footer{display:none!important;}
.block-container{max-width:1200px;padding:1.2rem 1.2rem 4rem;}
.nr,.nr *{font-family:-apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;box-sizing:border-box;}
.nr{color:var(--ink);}
.nr .serif,.nr h1,.nr h2,.nr h4{font-family:var(--serif)!important;}
.nr .hand{font-family:var(--hand);}
@keyframes fadeUp{from{opacity:0;transform:translateY(14px)}to{opacity:1;transform:none}}
@keyframes pop{0%{transform:scale(.4);opacity:0}70%{transform:scale(1.12)}100%{transform:scale(1);opacity:1}}
@keyframes march{to{background-position-x:14px}}
@keyframes floaty{0%,100%{transform:translateY(0) rotate(-3deg)}50%{transform:translateY(-10px) rotate(3deg)}}
@keyframes fill{from{height:0}}
.hero{position:relative;overflow:hidden;padding:34px 36px;border-radius:34px;margin-bottom:16px;
 background:linear-gradient(120deg,#FFE0E6 0%,#FFF0D6 48%,#DDEBFF 100%);box-shadow:0 14px 40px rgba(120,80,40,.10);}
.hero h1{margin:0 0 6px;font-size:clamp(28px,5vw,46px);font-weight:800;letter-spacing:-.02em;line-height:1.08;max-width:760px;}
.hero p{margin:0 0 14px;color:#4a4540;font-size:clamp(14px,2vw,17px);max-width:660px;line-height:1.55;}
.hero .float{position:absolute;font-size:34px;animation:floaty 5s ease-in-out infinite;opacity:.9;}
.hero .note{font-family:var(--hand);font-size:22px;color:#B0102D;transform:rotate(-2deg);display:inline-block;}
.chips span{display:inline-block;background:rgba(255,255,255,.8);border-radius:999px;padding:5px 12px;font-size:12px;font-weight:700;margin:0 6px 6px 0;}
.card{background:#fff;border-radius:26px;padding:20px 22px;box-shadow:0 1px 2px rgba(0,0,0,.04),0 12px 30px rgba(90,60,20,.07);}
.grid2{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:16px;margin:16px 0;}
.grid5{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:14px;margin:10px 0 16px;}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin:14px 0;}
.kpi{border-radius:22px;padding:16px 18px;}
.kpi .l{font-size:11px;text-transform:uppercase;letter-spacing:.08em;font-weight:700;opacity:.65;}
.kpi .v{font-family:var(--serif);font-size:clamp(24px,3vw,32px);font-weight:800;margin-top:4px;}
.k1{background:#D9F2E6;color:#0e5a3a}.k2{background:#FFE8D6;color:#8f3d06}.k3{background:#E8E1FF;color:#3d2fa0}
.k4{background:#DCEBFF;color:#154f9c}.k5{background:#FFD9E0;color:#a0112f}
.badge{display:inline-block;padding:4px 11px;border-radius:999px;font-size:12px;font-weight:700;}
.sec{font-family:var(--serif);font-size:24px;font-weight:800;margin:30px 0 10px;}
.muted{color:var(--mute);font-size:13px;}
.headline{display:flex;gap:16px;align-items:center;margin:18px 2px 8px;animation:fadeUp .5s both;}
.headline .mood{font-size:46px;line-height:1;}
.headline h2{margin:0;font-size:clamp(22px,3.4vw,32px);font-weight:800;line-height:1.15;}
.sticky{background:#FFF3C4;border-radius:6px 26px 26px 26px;padding:22px 24px;box-shadow:0 14px 28px rgba(160,120,0,.14);
 transform:rotate(-.6deg);animation:fadeUp .6s both;}
.sticky .tag{font-family:var(--hand);font-size:22px;color:#8a5a00;}
.sticky .ans{font-family:var(--serif);font-size:clamp(18px,2.4vw,23px);line-height:1.5;font-weight:600;margin-top:4px;word-wrap:break-word;}
.plain{background:#F1EEE8;border-radius:26px;padding:22px 24px;}
.plain .tag{font-size:12px;font-weight:700;text-transform:uppercase;letter-spacing:.06em;color:var(--mute);}
.plain .ans{font-size:16px;line-height:1.55;margin-top:6px;color:#444;word-wrap:break-word;}
.journey{display:flex;align-items:flex-start;gap:2px;margin:8px 0 6px;}
.stop{text-align:center;width:64px;flex:none;}
.stop .av{width:54px;height:54px;border-radius:50%;margin:0 auto 6px;display:flex;align-items:center;justify-content:center;font-size:26px;background:#eee;}
.stop b{display:block;font-size:12px;}.stop i{display:block;font-style:normal;font-size:11px;color:var(--mute);}
.stop.on{animation:pop .55s both;}.stop.on .av{box-shadow:0 8px 18px rgba(0,0,0,.14);}
.stop.off{opacity:.3;filter:grayscale(1);}
.link{flex:1;height:3px;margin-top:26px;min-width:6px;border-radius:3px;background:#E8E2D6;}
.link.on{background:repeating-linear-gradient(90deg,#E60023 0 8px,transparent 8px 14px);animation:march .8s linear infinite;}
.rings{display:flex;gap:22px;flex-wrap:wrap;margin-top:16px;padding-top:16px;border-top:1px dashed var(--line);}
.ringbox{display:flex;gap:12px;align-items:center;}
.ring{width:70px;height:70px;border-radius:50%;display:grid;place-items:center;position:relative;flex:none;}
.ring::before{content:"";position:absolute;inset:9px;background:#fff;border-radius:50%;}
.ring span{position:relative;font-weight:800;font-size:15px;}
.ringbox b{display:block;font-size:14px;}.ringbox small{color:var(--mute);font-size:12px;}
.jarwrap{display:flex;gap:22px;align-items:center;}
.jar{position:relative;width:92px;height:118px;border:4px solid #1c1b1a;border-top:none;border-radius:0 0 30px 30px;overflow:hidden;background:#fff;flex:none;}
.jar i{position:absolute;left:0;right:0;bottom:0;background:linear-gradient(#FFD166,#F9A826);animation:fill 1.3s ease-out both;}
.lid{width:104px;height:14px;background:#E60023;border-radius:8px;margin:0 0 -2px -6px;}
.jarbig{font-family:var(--serif);font-size:44px;font-weight:800;line-height:1;}
.bubble-row{display:flex;gap:12px;margin:14px 0;animation:fadeUp .5s both;}
.avatar{width:44px;height:44px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:22px;flex:none;}
.bubble{background:#FBF7F0;border-radius:4px 20px 20px 20px;padding:12px 16px;flex:1;}
.bubble .who{font-weight:800;font-size:13px;}.bubble .say{font-size:15px;line-height:1.5;margin-top:2px;}
.bubble .meta{font-size:11px;color:var(--mute);margin-top:6px;}
.crew{text-align:left;}.crew .av{width:52px;height:52px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:26px;margin-bottom:10px;}
.crew h4{margin:0 0 4px;font-size:17px;font-family:var(--serif);}.crew p{margin:0;color:#5b5750;font-size:13.5px;line-height:1.45;}
.crew .model{display:inline-block;margin-top:10px;font-size:11px;font-weight:700;background:#F1EEE8;border-radius:999px;padding:3px 9px;}
.masonry{column-width:270px;column-gap:16px;}
.masonry .card{break-inside:avoid;margin-bottom:16px;display:inline-block;width:100%;padding:18px 20px;}
.qtext{font-weight:700;font-size:15px;line-height:1.35;margin:8px 0;}
.snip{color:#555;font-size:13px;line-height:1.45;margin:8px 0;}
.vs{margin:6px 0 14px;}.vs .vl{font-weight:700;font-size:14px;margin-bottom:4px;}
.vrow{display:grid;grid-template-columns:88px 1fr 78px;gap:10px;align-items:center;font-size:13px;margin:6px 0;}
.bar{height:12px;border-radius:999px;background:#EEE8DC;overflow:hidden;}.bar i{display:block;height:100%;border-radius:999px;}
.step{display:grid;grid-template-columns:1.5fr 1.3fr .7fr .7fr .7fr 1.6fr;gap:8px;padding:10px 0;border-top:1px solid var(--line);font-size:13px;align-items:center;}
.step.h{border-top:none;color:var(--mute);font-size:11px;text-transform:uppercase;letter-spacing:.06em;font-weight:700;}
.stTextInput [data-baseweb="input"]{border-radius:999px!important;border:2px solid #E5DCCB!important;background:#fff!important;overflow:hidden;box-shadow:0 6px 18px rgba(90,60,20,.06);}
.stTextInput [data-baseweb="input"]:focus-within{border-color:var(--red)!important;}
.stTextInput [data-baseweb="base-input"]{background:#fff!important;border-radius:999px!important;}
.stTextInput input{padding:16px 26px!important;font-size:17px!important;border:none!important;background:#fff!important;border-radius:999px!important;}
div[data-testid="stButton"],.stButton{width:100%;}
.stButton>button{border-radius:999px;border:1.5px solid #E5DCCB;background:#fff;color:#1c1b1a;font-weight:700;padding:.55rem 1rem;transition:all .15s;width:100%;}
.stButton>button:hover{border-color:#1c1b1a;transform:translateY(-2px) rotate(-1deg);color:#1c1b1a;box-shadow:0 8px 16px rgba(0,0,0,.08);}
.stButton>button p{color:inherit!important;}
.stButton>button[kind="primary"],.stButton>button[data-testid="stBaseButton-primary"]{background:var(--red);border-color:var(--red);color:#fff;}
.stButton>button[kind="primary"]:hover,.stButton>button[data-testid="stBaseButton-primary"]:hover{background:#c4001d;border-color:#c4001d;color:#fff;}
[data-baseweb="tab-list"]{gap:8px;border-bottom:none;}
[role="tab"]{padding:10px 24px!important;border-radius:999px!important;background:#fff;height:auto!important;min-height:0!important;margin:0 6px 8px 0!important;}
[role="tab"][aria-selected="true"]{background:#1c1b1a!important;}
[role="tab"] p{font-weight:700;font-size:15px;}
[role="tab"][aria-selected="true"] p{color:#fff!important;}
[data-testid="stTabHighlight"],[data-testid="stTabBorder"],[data-testid*="TabHighlight"],[data-baseweb="tab-highlight"],[data-baseweb="tab-border"]{display:none!important;height:0!important;}
@media (max-width:640px){
 .hero{padding:24px 20px;border-radius:26px;}.hero .float{display:none;}
 .card{padding:16px;border-radius:20px;}.stop{width:46px;}.stop .av{width:40px;height:40px;font-size:19px;}.stop b{font-size:8.5px;white-space:nowrap;}.stop i{font-size:9px;}
 .link{margin-top:21px;}.step{grid-template-columns:1fr 1fr;}.step.h{display:none;}
 .vrow{grid-template-columns:72px 1fr 64px;}.block-container{padding:.8rem .7rem 3rem;}
 .jarwrap{gap:14px;}.headline .mood{font-size:36px;}
}
</style>"""
st.markdown(CSS, unsafe_allow_html=True)

# ------------------------------------------------------------------ the crew
CREW = {"router":    ("Dispatcher", "🧭", "#E8E1FF", "#3d2fa0", "Reads every question and decides the path."),
        "retrieval": ("Librarian",  "📚", "#DCEBFF", "#154f9c", "Looks things up in your knowledge base."),
        "tool":      ("Abacus", "🧮", "#FFF0B8", "#7a5a00", "A calculator tool: exact answers, no guessing."),
        "small":     ("Scout",      "🐣", "#D9F2E6", "#0e5a3a", "A small, quick model that always tries first."),
        "large":     ("Professor",  "🎓", "#FFE8D6", "#8f3d06", "A big model, called in for the hard stuff."),
        "verify":    ("Auditor",    "🛡️", "#FFD9E0", "#a0112f", "Double-checks answers to risky questions.")}
MAP = (("router", "router"), ("retrieval", "retrieval"), ("calc-writer", "small"), ("calculator", "tool"), ("small", "small"), ("large", "large"), ("verifier", "verify"))
SAMPLES = [("☀️ Quick fact", "What is the capital of Japan?"),
           ("📄 Ask my notes", "Where is the Nimbus data center located?"),
           ("🧮 Tricky maths", "A price of 800 rupees increases by 20% and then decreases by 10%. What is the final price?"),
           ("⚠️ Sensitive", "What is the recommended dosage of paracetamol for an adult?")]
PLACEHOLDERS = ["Ask me anything, I'll pick the right brain for it…",
                "Try a question and watch the crew spring into action…",
                "What are you curious about today?"]


def esc(t):
    return html.escape(str(t)).replace("$", "&#36;").replace("\n", "<br>")


def H(s):
    st.markdown(s, unsafe_allow_html=True)


def kpi(label, value, cls):
    return f'<div class="kpi {cls}"><div class="l">{esc(label)}</div><div class="v">{esc(value)}</div></div>'


def pct_saved(a, b):
    return None if not b else round(100 * (1 - a / b))


def node_stats(steps):
    d = {}
    for s in steps:
        for key, node in MAP:
            if s["component"].startswith(key):
                x = d.setdefault(node, [0.0, 0.0])
                x[0] += s["latency"]
                x[1] += s["cost"]
    return d


# ------------------------------------------------------------------ storytelling
def headline(r):
    parts, flagged = r["route"].split("→"), any("FLAGGED" in s["note"] for s in r["steps"])
    if flagged:
        return "🛡️", "The Auditor caught a mistake and fixed it."
    if r.get("budget_hit"):
        return "💸", "The budget guard stopped an expensive step."
    if "verify" in parts:
        return "🛡️", "Sensitive topic, so the Auditor double-checked."
    if parts == ["tool"]:
        return "🧮", "Numbers! The Abacus computed it exactly."
    if "tool" in parts:
        return "🤔", "The calculator route disagreed, so the Professor stepped in."
    if parts == ["small"]:
        return "😌", "Easy one. The Scout handled it solo."
    if parts == ["rag"]:
        return "📚", "Needed facts. The Librarian helped the Scout."
    if parts == ["large"]:
        return "🧠", "Tough one. Straight to the Professor."
    if "large" in parts:
        return "🤔", "The Scout wasn't sure, so the Professor stepped in."
    return "📚", "The Scout needed the Librarian's notes to be sure."


def story(r):
    """Turn the execution trace into first-person narration (all numbers come from the real trace)."""
    out, e, steps, i = [], r["est"], r["steps"], 0
    while i < len(steps):
        s = steps[i]
        c, who = s["component"], None
        if c.startswith("router"):
            who, say = "router", f"Complexity score {e['score']} out of 1. "
            if e["kb"]:
                say += "I found a matching note in the knowledge base, so the Librarian helps first. "
            elif e.get("math"):
                say += "This is a calculation, so the Scout writes the maths and the Abacus computes it exactly. "
            elif e["score"] >= LARGE_T:
                say += "That looks hard, so I'm sending it straight to the Professor. "
            else:
                say += "That looks simple, so the Scout can take it. "
            if e["risk"]:
                say += "It touches a sensitive topic, so the Auditor will check the result. "
            if e.get("modality"):
                say += f"You mentioned a {e['modality']}. That would need a vision/audio helper, but this build is text-only, so I work from the text. "
            if r.get("budget") is not None:
                say += f"Budget for this question: {r['budget']} units."
            meta = f"{s['latency']}s · {s['cost']} units"
        elif c.startswith("budget guard"):
            who = "router"
            say = "I held back an expensive step to stay within budget. " + s["note"]
            meta = "0 units"
        elif c.startswith("calc-writer") and i + 1 < len(steps) and steps[i + 1]["component"].startswith("calc-writer"):
            nxt = steps[i + 1]
            who = "small"
            say = (f"I turned the problem into arithmetic twice: {s['note'].replace('expr=', '')} and "
                   f"{nxt['note'].replace('expr=', '')}. Over to the Abacus.")
            meta = f"{round(s['latency'] + nxt['latency'], 2)}s · {round(s['cost'] + nxt['cost'], 3)} units"
            i += 1
        elif c.startswith("calculator"):
            who = "tool"
            vals = [x.rsplit("→", 1)[1].strip() for x in s["note"].split(" | ") if "→" in x]
            same = len(vals) == 2 and vals[0] == vals[1] and vals[0] != "None"
            say = ("I evaluated both expressions exactly and they match, so no guessing needed. "
                   if same else "I evaluated both expressions exactly, but they don't match, so we need backup. ") + s["note"]
            meta = f"{s['cost']} units"
        elif c.startswith("retrieval"):
            who = "retrieval"
            say = ("The Scout wasn't sure, so I pulled the most relevant notes to help." if s["note"] == "escalation"
                   else "Pulled the two most relevant notes from the knowledge base.")
            meta = f"{s['cost']} units"
        elif c.startswith("small") and i + 1 < len(steps) and steps[i + 1]["component"].startswith("small"):
            nxt = steps[i + 1]
            agr = nxt["note"].replace("agreement=", "")
            try:
                ok = float(agr) >= CONF_T
            except ValueError:
                ok = False
            who = "small"
            say = (f"I answered twice and both answers agree (score {agr}). I'm confident, so we can stop here."
                   if ok else f"I answered twice but my answers disagreed (score {agr}). I'm not confident, so I'm asking for help.")
            meta = f"{round(s['latency'] + nxt['latency'], 2)}s · {round(s['cost'] + nxt['cost'], 3)} units"
            i += 1
        elif c.startswith("large"):
            who = "large"
            say = ("The calculator route disagreed, so I wrote the expression myself for the calculator to check."
                   if "calc-writer" in c else
                   "The Scout wasn't sure, so I'm here. Here's my answer." if "low confidence" in s["note"]
                   else "The Dispatcher sent this straight to me. Here's my answer.")
            meta = f"{s['latency']}s · {s['cost']} units"
        elif c.startswith("verifier"):
            who = "verify"
            say = ("I disagreed with the draft and corrected it." if "FLAGGED" in s["note"]
                   else "I reviewed the answer. It looks correct and safe. ✓")
            meta = f"{s['latency']}s · {s['cost']} units"
        i += 1
        if who:
            name, emo, bg, fg, _ = CREW[who]
            out.append(f'<div class="bubble-row" style="animation-delay:{len(out) * .25:.2f}s">'
                       f'<div class="avatar" style="background:{bg}">{emo}</div><div class="bubble">'
                       f'<div class="who" style="color:{fg}">{name}</div><div class="say">{esc(say)}</div>'
                       f'<div class="meta">{meta}</div></div></div>')
    return "".join(out)


# ------------------------------------------------------------------ visual pieces
def journey_html(steps, mode):
    order = ["router", "retrieval", "tool", "small", "large", "verify"] if mode == "router" else ["retrieval", "large"]
    used = node_stats(steps)
    idx = [i for i, k in enumerate(order) if k in used]
    lo, hi = (min(idx), max(idx)) if idx else (0, -1)
    parts, seq = [], 0
    for i, k in enumerate(order):
        name, emo, bg, fg, _ = CREW[k]
        if k in used:
            parts.append(f'<div class="stop on" style="animation-delay:{seq * .3:.1f}s"><div class="av" style="background:{bg}">{emo}</div>'
                         f'<b>{name}</b><i>{used[k][0]:.1f}s</i></div>')
            seq += 1
        else:
            parts.append(f'<div class="stop off"><div class="av">{emo}</div><b>{name}</b><i>resting</i></div>')
        if i < len(order) - 1:
            parts.append(f'<div class="link{" on" if lo <= i < hi else ""}"></div>')
    return '<div class="journey">' + "".join(parts) + "</div>"


def ring(pct, color, title, sub):
    return (f'<div class="ringbox"><div class="ring" style="background:conic-gradient({color} {pct * 3.6}deg,#EEE8DC 0)">'
            f'<span>{pct}%</span></div><div><b>{title}</b><small>{sub}</small></div></div>')


def plan_html(plan):
    if not plan:
        return ""
    lab = lambda k: f"{CREW[k][1]} {CREW[k][0]}"
    main = " → ".join(lab(k) for k in plan["main"])
    fb = (" · if unsure: " + " → ".join(lab(k) for k in plan["fallback"])) if plan["fallback"] else ""
    return f'<div class="muted" style="margin-top:6px"><b>Plan drawn up before running:</b> {main}{fb}</div>'


def budget_html(r):
    if r.get("budget") is None:
        return ""
    b, sp = r["budget"], r["cost"]
    pct = min(100, round(100 * sp / b))
    col = "#16a974" if pct < 70 else "#f08a24" if pct < 100 else "#E60023"
    warn = '<div class="muted" style="margin-top:4px">⛔ The budget guard skipped an expensive step.</div>' if r.get("budget_hit") else ""
    return (f'<div style="margin-top:14px"><div class="muted"><b>Compute budget</b> · allocated {b} units · spent {sp}</div>'
            f'<div class="bar" style="margin-top:6px"><i style="width:{pct}%;background:{col}"></i></div>{warn}</div>')


def journey_card(r):
    rings = ""
    if r.get("confidence") is not None:
        c = round(r["confidence"] * 100)
        rings += ring(c, "#16a974" if c >= CONF_T * 100 else "#f08a24", "Agreement", "Scout's two answers")
    rings += ring(min(100, round(r["est"]["score"] * 100)), "#6C5CE7", "Difficulty", "Dispatcher's estimate")
    return (f'<div class="card"><div class="sec" style="margin:0 0 6px;font-size:20px">The journey</div>'
            f'{journey_html(r["steps"], "router")}{plan_html(r.get("plan"))}{budget_html(r)}<div class="rings">{rings}</div></div>')


def jar_card(r, f):
    saved = pct_saved(r["cost"], f["cost"]) if f else None
    if saved is None:
        body = '<div class="muted">Turn on the comparison toggle to see how much budget this question saved.</div>'
    else:
        msg = ("Most of the budget stayed in the jar." if saved >= 60 else
               "A good chunk saved." if saved >= 25 else
               "A small saving this time." if saved >= 0 else
               "This one cost a little extra. The savings come from easy questions adding up.")
        fill = max(0, min(100, saved))
        body = (f'<div class="jarwrap"><div><div class="lid"></div><div class="jar"><i style="height:{fill}%"></i></div></div>'
                f'<div><div class="jarbig">{abs(saved)}%</div><div style="font-weight:700;margin:4px 0">'
                f'{"saved" if saved >= 0 else "extra"} vs. calling the Professor every time</div>'
                f'<div class="muted">{msg}<br>You spent {r["cost"]} units; the fixed pipeline spent {f["cost"]}.</div></div></div>')
    return f'<div class="card"><div class="sec" style="margin:0 0 12px;font-size:20px">The savings jar</div>{body}</div>'


def steps_card(r):
    rows = ('<div class="step h"><div>Component</div><div>Model</div><div>Latency</div><div>Tokens</div><div>Cost</div><div>Note</div></div>')
    for s in r["steps"]:
        rows += (f'<div class="step"><div><b>{esc(s["component"])}</b></div><div>{esc(s["model"])}</div><div>{s["latency"]}s</div>'
                 f'<div>{s["tokens"]}</div><div>{s["cost"]}</div><div class="muted">{esc(s["note"])}</div></div>')
    return f'<div class="nr">{rows}</div>'


def vs_bar(label, a, b, unit=""):
    m = max(a, b) or 1
    return (f'<div class="vs"><div class="vl">{label}</div>'
            f'<div class="vrow"><span>NeuroRoute</span><div class="bar"><i style="width:{a / m * 100:.0f}%;background:#E60023"></i></div><b>{a}{unit}</b></div>'
            f'<div class="vrow"><span>Fixed</span><div class="bar"><i style="width:{b / m * 100:.0f}%;background:#B9B3A6"></i></div><b>{b}{unit}</b></div></div>')


# ------------------------------------------------------------------ state
for k, v in (("hist", []), ("last", None), ("q", ""), ("ph", random.choice(PLACEHOLDERS))):
    st.session_state.setdefault(k, v)


def pick(q):
    st.session_state.q = q
    st.session_state.go = True


# ------------------------------------------------------------------ hero
hr = datetime.now().hour
greet = "Good morning" if hr < 12 else "Good afternoon" if hr < 18 else "Good evening"
H(f'<div class="hero nr"><span class="float" style="right:6%;top:14%">🧭</span>'
  f'<span class="float" style="right:16%;bottom:12%;animation-delay:1.2s">🐣</span>'
  f'<span class="float" style="right:26%;top:20%;animation-delay:2.2s">🎓</span>'
  f'<div class="note">{greet}! 👋</div><h1>Every question deserves the right brain, not the biggest one.</h1>'
  f'<p>Meet NeuroRoute: a tiny crew of AI helpers that decide <b>who</b> should answer, '
  f'<b>when</b> to ask for backup, and <b>how much</b> it is worth spending.</p>'
  f'<div class="chips"><span>🐣 Scout · {esc(MODELS[BACKEND]["small"])}</span>'
  f'<span>🎓 Professor · {esc(MODELS[BACKEND]["large"])}</span><span>🔌 {esc(BACKEND)}</span></div></div>')

tab_live, tab_bench = st.tabs(["✨ Live demo", "📊 Report card"])

# ------------------------------------------------------------------ live demo
with tab_live:
    st.text_input("Ask", key="q", placeholder=st.session_state.ph, label_visibility="collapsed")
    cols = st.columns(4)
    for c, (label, q) in zip(cols, SAMPLES):
        c.button(label, key=f"chip_{label}", on_click=pick, args=(q,))
    b1, b2, b3 = st.columns([1, 2, 2])
    clicked = b1.button("Ask the crew  →", type="primary")
    compare = b2.toggle("Race it against the fixed pipeline", value=True)
    bud = b3.select_slider("Compute budget", options=["Tight", "Balanced", "Generous"], value="Balanced")

    go = st.session_state.pop("go", False)
    if (clicked or go) and st.session_state.q.strip():
        try:
            with st.spinner("The Dispatcher is reading your question…"):
                r = run(st.session_state.q.strip(), budget_scale={"Tight": 0.15, "Balanced": 1.0, "Generous": 1.5}[bud])
                f = run(st.session_state.q.strip(), mode="fixed") if compare else None
            st.session_state.last = (r, f)
            st.session_state.hist.insert(0, (r, f))
        except Exception as e:
            H(f'<div class="card nr" style="border-left:6px solid #E60023"><b>Oops, the crew hit a snag</b>'
              f'<div class="snip">{esc(str(e)[:600])}</div></div>')

    last = st.session_state.last
    if last:
        r, f = last
        mood, line = headline(r)
        H(f'<div class="headline nr"><div class="mood">{mood}</div><div><h2 class="serif">{esc(line)}</h2>'
          f'<div class="muted">Path: <b>{esc(r["route"])}</b> · {r["latency"]}s · {r["cost"]} units</div></div></div>')
        answers = (f'<div class="sticky"><div class="tag">NeuroRoute says…</div><div class="ans">{esc(r["answer"])}</div></div>')
        if f:
            answers += (f'<div class="plain"><div class="tag">The always-Professor pipeline says…</div>'
                        f'<div class="ans">{esc(f["answer"])}</div></div>')
        H(f'<div class="grid2 nr">{answers}</div>')
        H(f'<div class="grid2 nr">{journey_card(r)}{jar_card(r, f)}</div>')
        H(f'<div class="card nr"><div class="sec" style="margin:0 0 4px;font-size:20px">Behind the scenes</div>'
          f'<div class="muted">What each helper said while working on your question</div>{story(r)}</div>')
        with st.expander("🔬 Nerd view · full execution trace"):
            H(steps_card(r))
    else:
        crew = ""
        for k in ("router", "retrieval", "tool", "small", "large", "verify"):
            name, emo, bg, fg, role = CREW[k]
            model = (f'<span class="model">{esc(MODELS[BACKEND]["small"])}</span>' if k == "small" else
                     f'<span class="model">{esc(MODELS[BACKEND]["large"])}</span>' if k in ("large", "verify") else "")
            crew += (f'<div class="card crew"><div class="av" style="background:{bg}">{emo}</div>'
                     f'<h4>{name}</h4><p>{role}</p>{model}</div>')
        H(f'<div class="sec nr">Meet the crew</div><div class="grid5 nr">{crew}</div>'
          f'<div class="nr hand" style="font-size:24px;color:#B0102D;text-align:center;margin-top:8px">'
          f'psst… tap an idea above and watch them work 👆</div>')

    hist = st.session_state.hist
    if hist:
        rc, fc = sum(h[0]["cost"] for h in hist), sum(h[1]["cost"] for h in hist if h[1])
        saved = pct_saved(rc, fc) if fc else None
        H('<div class="sec nr">Your session so far</div>')
        ks = [kpi("Questions asked", len(hist), "k3"), kpi("Budget spent", round(rc, 2), "k4")]
        if fc:
            ks += [kpi("Fixed pipeline would spend", round(fc, 2), "k2"), kpi("Kept in the jar", f"{saved}%", "k1" if saved >= 0 else "k5")]
        H(f'<div class="kpis nr">{"".join(ks)}</div>')
        items = ""
        for r, f in hist:
            mood, line = headline(r)
            snippet = r["answer"][:150] + ("…" if len(r["answer"]) > 150 else "")
            items += (f'<div class="card"><div style="font-size:28px">{mood}</div><div class="qtext">{esc(r["query"])}</div>'
                      f'<div class="muted"><i>{esc(line)}</i></div><div class="snip">{esc(snippet)}</div>'
                      f'<div class="muted"><b>{r["latency"]}s</b> · <b>{r["cost"]}</b> units</div></div>')
        H(f'<div class="masonry nr">{items}</div>')

# ------------------------------------------------------------------ report card
with tab_bench:
    path = os.path.join(HERE, "results.json")
    if not os.path.exists(path):
        H('<div class="card nr"><b>No report card yet.</b><div class="snip">Run option 1 in <code>run.bat</code> '
          '(or <code>python benchmark.py</code>), then refresh this page.</div></div>')
    else:
        data = json.load(open(path, encoding="utf-8"))
        s, rows = data["summary"], data["rows"]
        rr = [x for x in rows if x["mode"] == "router"]
        n = len(rr)
        rok, fok = sum(x["ok"] for x in rr), sum(x["ok"] for x in rows if x["mode"] == "fixed")
        H(f'<div class="headline nr"><div class="mood">📊</div><div><h2 class="serif">Across {n} questions, NeuroRoute kept '
          f'{s["savings"]["cost_pct"]}% of the budget.</h2><div class="muted">It answered {rok} correctly; the always-Professor pipeline '
          f'answered {fok}. Cost is a proxy based on model size.</div></div></div>')
        ks = [kpi("Accuracy · NeuroRoute", f'{s["router"]["accuracy"]}%', "k3"), kpi("Accuracy · Fixed", f'{s["fixed"]["accuracy"]}%', "k4"),
              kpi("Budget saved", f'{s["savings"]["cost_pct"]}%', "k1"), kpi("Time saved", f'{s["savings"]["latency_pct"]}%', "k2"),
              kpi("Needed backup", f'{s["escalation_rate_pct"]}%', "k5")]
        H(f'<div class="kpis nr">{"".join(ks)}</div>')
        bars = (vs_bar("Accuracy", s["router"]["accuracy"], s["fixed"]["accuracy"], "%") +
                vs_bar("Total cost (units)", s["router"]["total_cost"], s["fixed"]["total_cost"]) +
                vs_bar("Average latency", s["router"]["avg_latency"], s["fixed"]["avg_latency"], "s"))
        cats = "".join(f'<div class="vrow" style="grid-template-columns:90px 1fr 1fr"><b>{esc(c)}</b><span>router {v["router"]}%</span>'
                       f'<span>fixed {v["fixed"]}%</span></div>' for c, v in s["by_category"].items())
        H(f'<div class="grid2 nr"><div class="card"><div class="sec" style="margin:0 0 8px;font-size:20px">Head to head</div>{bars}</div>'
          f'<div class="card"><div class="sec" style="margin:0 0 8px;font-size:20px">Accuracy by question type</div>{cats}</div></div>')

        parts = [set(x["route"].split("→")) for x in rr]
        work = {"router": n, "retrieval": sum("rag" in p for p in parts), "tool": sum("tool" in p for p in parts), "small": sum(bool(p & {"small", "rag"}) for p in parts),
                "large": sum("large" in p for p in parts), "verify": sum("verify" in p for p in parts)}
        crew = ""
        for k in ("router", "retrieval", "tool", "small", "large", "verify"):
            name, emo, bg, fg, _ = CREW[k]
            crew += (f'<div class="card crew"><div class="av" style="background:{bg}">{emo}</div><h4>{name}</h4>'
                     f'<p><b style="font-size:26px;font-family:var(--serif)">{work[k]}</b> of {n} questions</p></div>')
        H(f'<div class="sec nr">Who did the work</div><div class="grid5 nr">{crew}</div>')

        H('<div class="sec nr">Every question</div>')
        grouped = {}
        for row in rows:
            grouped.setdefault(row["q"], {"cat": row["cat"]})[row["mode"]] = row
        catcol = {"easy": ("#D9F2E6", "#0e5a3a"), "doc": ("#DCEBFF", "#154f9c"), "hard": ("#FFE8D6", "#8f3d06")}
        items = ""
        for q, g in grouped.items():
            bg, fg = catcol.get(g["cat"], ("#EEE", "#444"))
            lines = ""
            for mode, name in (("router", "NeuroRoute"), ("fixed", "Fixed")):
                x = g.get(mode)
                if x:
                    lines += (f'<div class="muted" style="margin-top:6px"><b>{"✅" if x["ok"] else "❌"} {name}</b> · {esc(x["route"])} · '
                              f'{x["cost"]} units · {x["latency"]}s</div>')
            items += (f'<div class="card"><span class="badge" style="background:{bg};color:{fg}">{esc(g["cat"])}</span>'
                      f'<div class="qtext">{esc(q)}</div>{lines}</div>')
        H(f'<div class="masonry nr">{items}</div>')
        img = os.path.join(HERE, "results.png")
        if os.path.exists(img):
            with st.expander("Chart image"):
                st.image(img)
