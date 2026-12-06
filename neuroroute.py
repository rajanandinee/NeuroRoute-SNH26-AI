"""NeuroRoute - self-optimizing inference pipeline (hackathon prototype).

Pipeline:  Input -> Complexity Estimator -> Route (small | rag+small | large)
           -> Execution -> Confidence check (self-consistency)
           -> Escalation (small -> rag -> large) -> optional verifier (high-risk)

Backends (env var BACKEND, auto-detected):
  groq   : set GROQ_API_KEY  (free tier, fast)         <- recommended
  ollama : local models, no key needed
  mock   : fake answers, only for UI smoke tests
"""
import os, re, ast, json, time, hashlib, threading, operator as op
from collections import Counter
import requests

HERE = os.path.dirname(os.path.abspath(__file__))
GROQ_KEY = os.getenv("GROQ_API_KEY", "")
BACKEND = os.getenv("BACKEND") or ("groq" if GROQ_KEY else "ollama")

# Model names change over time - override with SMALL_MODEL / LARGE_MODEL env vars if needed.
MODELS = {
    "groq":   {"small": os.getenv("SMALL_MODEL", "openai/gpt-oss-20b"),
               "large": os.getenv("LARGE_MODEL", "openai/gpt-oss-120b")},
    "ollama": {"small": os.getenv("SMALL_MODEL", "qwen2.5:1.5b"),
               "large": os.getenv("LARGE_MODEL", "qwen2.5:3b")},
    "mock":   {"small": "mock-small", "large": "mock-large"},
}

# Cost PROXY (units per 1K tokens): 20B model = 1, 120B model = 6 (relative size). State this in your README.
COST_PER_1K = {"small": 1.0, "large": 6.0}
RETRIEVAL_COST = 0.5   # flat cost when retrieval is used
ROUTER_COST = 0.1      # flat overhead of the router itself, charged on every routed query
TOOL_COST = 0.05       # flat cost of one calculator call
LARGE_T = 0.6          # complexity >= this -> go straight to large model
# Per-query compute budget (cost units). Allocated from complexity; escalations that would exceed it are skipped.
BUDGET_MIN = float(os.getenv("BUDGET_MIN", 6))
BUDGET_MAX = float(os.getenv("BUDGET_MAX", 20))
EST_LARGE = float(os.getenv("EST_LARGE_COST", 4.0))    # assumed cost of one large-model call
EST_VERIFY = float(os.getenv("EST_VERIFY_COST", 2.0))  # assumed cost of one verifier call
CONF_T = 0.8           # agreement >= this -> accept small-model answer

SYSTEM = ("Answer concisely in 1-2 sentences. For math or reasoning, show very brief work "
          "and end with 'Final answer: <number>'.")

# ---------------------------------------------------------------- cache + LLM
CACHE_FILE = os.path.join(HERE, "cache.json")
_lock = threading.Lock()
try:
    CACHE = json.load(open(CACHE_FILE))
except Exception:
    CACHE = {}


def _call(model, system, prompt, temperature, max_tokens):
    msgs = [{"role": "system", "content": system}, {"role": "user", "content": prompt}]
    if BACKEND == "mock":
        return "Mock answer. Final answer: 42", 40
    if BACKEND == "groq":
        for attempt in range(5):
            payload = {"model": model, "messages": msgs, "temperature": temperature,
                       "max_tokens": max_tokens}
            if "gpt-oss" in model or "qwen3" in model:
                # reasoning models spend tokens on hidden thinking: keep it short, leave room
                payload["reasoning_effort"] = "low" if "gpt-oss" in model else "none"
                payload["max_tokens"] = max(max_tokens, 800)
            r = requests.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={"Authorization": f"Bearer {GROQ_KEY}"},
                json=payload, timeout=90)
            if r.status_code == 429:           # rate limited -> back off and retry
                time.sleep(2 * (attempt + 1))
                continue
            if not r.ok:
                raise RuntimeError(f"Groq error {r.status_code} for model '{model}': {r.text[:300]}\n"
                                   "-> If this is model_not_found, run: python list_models.py "
                                   "and set SMALL_MODEL / LARGE_MODEL to names it prints.")
            d = r.json()
            return (d["choices"][0]["message"].get("content") or ""), d["usage"]["total_tokens"]
        raise RuntimeError("Rate limited repeatedly - wait a minute or switch model.")
    r = requests.post("http://localhost:11434/api/chat", json={
        "model": model, "messages": msgs, "stream": False,
        "options": {"temperature": temperature, "num_predict": max_tokens}}, timeout=300)
    r.raise_for_status()
    d = r.json()
    return d["message"]["content"], d.get("prompt_eval_count", 0) + d.get("eval_count", 0)


def llm(tier, prompt, system=SYSTEM, temperature=0.0, max_tokens=200, sample=0):
    """Returns dict(text, tokens, latency, cost, tier, model). Cached on disk;
    cached calls report the ORIGINAL latency so benchmarks stay honest."""
    model = MODELS[BACKEND][tier]
    key = hashlib.md5(json.dumps([BACKEND, model, system, prompt, temperature,
                                  max_tokens, sample]).encode()).hexdigest()
    if key in CACHE:
        return dict(CACHE[key], tier=tier, model=model)
    t0 = time.time()
    text, tokens = _call(model, system, prompt, temperature, max_tokens)
    out = dict(text=text.strip(), tokens=tokens, latency=time.time() - t0,
               cost=tokens / 1000 * COST_PER_1K[tier])
    with _lock:
        CACHE[key] = out
        json.dump(CACHE, open(CACHE_FILE, "w"))
    if BACKEND == "groq":
        time.sleep(0.3)  # be gentle with free-tier rate limits
    return dict(out, tier=tier, model=model)


# ---------------------------------------------------------------- retrieval
STOP = set("the a an is are was were of in on at to for and or what who where when how many much "
           "does do did which with by from as it its be this that".split())


def _toks(t):
    return [w for w in re.findall(r"[a-z0-9]+", t.lower()) if w not in STOP]


class Retriever:
    """MiniLM embeddings if sentence-transformers is installed, else bag-of-words cosine."""

    def __init__(self, path=os.path.join(HERE, "kb.txt")):
        self.chunks = [l.strip() for l in open(path, encoding="utf-8") if l.strip()]
        try:
            from sentence_transformers import SentenceTransformer
            self.model = SentenceTransformer("all-MiniLM-L6-v2")
            self.E = self.model.encode(self.chunks, normalize_embeddings=True)
            self.kind, self.thresh = "MiniLM", 0.45
        except Exception:
            self.model, self.kind, self.thresh = None, "bag-of-words", 0.30
            self.bows = [Counter(_toks(c)) for c in self.chunks]

    @staticmethod
    def _cos(a, b):
        num = sum(a[k] * b[k] for k in a if k in b)
        den = (sum(v * v for v in a.values()) ** .5) * (sum(v * v for v in b.values()) ** .5)
        return num / den if den else 0.0

    def search(self, q, k=2):
        if self.model is not None:
            scores = (self.E @ self.model.encode([q], normalize_embeddings=True)[0]).tolist()
        else:
            qb = Counter(_toks(q))
            scores = [self._cos(qb, b) for b in self.bows]
        idx = sorted(range(len(scores)), key=lambda i: -scores[i])[:k]
        return [(float(scores[i]), self.chunks[i]) for i in idx]


_RETR = None


def get_retriever():
    global _RETR
    if _RETR is None:
        _RETR = Retriever()
    return _RETR


# ---------------------------------------------------------------- estimator + confidence
HARD_KW = re.compile(r"\b(calculate|how many|how much|total|percent|average|ratio|each|per|"
                     r"remaining|left|change|increase|decrease|sum|solve|prove|workers|days|"
                     r"distance|speed|times)\b|%")
RISK_KW = re.compile(r"\b(dose|dosage|medicine|medical|legal|lawsuit|invest|loan|tax|"
                     r"delete|password|safety|diagnos\w*)\b")


MODAL_KW = re.compile(r"\b(image|photo|picture|screenshot|diagram|audio|voice|recording|video|podcast)\b|\.(png|jpe?g|mp3|wav|mp4)\b")


def estimate(q, hits, thresh):
    s = 0.1 + min(len(q.split()) / 60, 0.3)
    n_nums = len(re.findall(r"\d+(?:\.\d+)?", q))
    if HARD_KW.search(q.lower()):
        s += 0.35 if n_nums else 0.15   # math words only count fully when there are numbers to work with
    s += min(n_nums * 0.08, 0.25)
    risk = bool(RISK_KW.search(q.lower()))
    if risk:
        s += 0.2
    kb = bool(hits and hits[0][0] >= thresh)
    nums = len(re.findall(r"\d+(?:\.\d+)?", q))
    math = nums >= 1 and bool(HARD_KW.search(q.lower()) or re.search(r"\d\s*[\+\*/x×÷]\s*\d", q))
    m = MODAL_KW.search(q.lower())
    return dict(score=round(min(s, 1.0), 2), risk=risk, kb=kb, math=math and not kb,
                modality=m.group(0) if m else None)


def final_num(t):
    nums = re.findall(r"-?\d[\d,]*\.?\d*", t)
    if not nums:
        return None
    try:
        return float(nums[-1].replace(",", "").rstrip("."))
    except ValueError:
        return None


def agreement(a, b):
    """Self-consistency: same final number, else word-overlap (Jaccard)."""
    na, nb = final_num(a), final_num(b)
    if na is not None and nb is not None:
        return 1.0 if na == nb else 0.0
    A, B = set(_toks(a)), set(_toks(b))
    return round(len(A & B) / max(len(A | B), 1), 2)


# ---------------------------------------------------------------- calculator tool
CALC_SYSTEM = ("Convert the math word problem into ONE Python arithmetic expression using only numbers and "
               "+ - * / ** ( ). Output ONLY the expression: no words, no code fences, no '=', no units.")
_OPS = {ast.Add: op.add, ast.Sub: op.sub, ast.Mult: op.mul, ast.Div: op.truediv, ast.Pow: op.pow,
        ast.Mod: op.mod, ast.FloorDiv: op.floordiv, ast.USub: op.neg, ast.UAdd: op.pos}


def safe_eval(expr):
    """Evaluate plain arithmetic only (no names, calls or attributes). Returns float or None."""
    def ev(n):
        if isinstance(n, ast.Expression):
            return ev(n.body)
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)) and not isinstance(n.value, bool):
            return n.value
        if isinstance(n, ast.BinOp) and type(n.op) in _OPS:
            l, r = ev(n.left), ev(n.right)
            if isinstance(n.op, ast.Pow) and abs(r) > 12:
                raise ValueError("exponent too large")
            return _OPS[type(n.op)](l, r)
        if isinstance(n, ast.UnaryOp) and type(n.op) in _OPS:
            return _OPS[type(n.op)](ev(n.operand))
        raise ValueError("unsupported expression")
    try:
        return float(ev(ast.parse(expr.strip(), mode="eval")))
    except Exception:
        return None


def extract_expr(text):
    t = text.replace("×", "*").replace("÷", "/").replace("^", "**").replace(",", "")
    t = re.sub(r"(\d+(?:\.\d+)?)\s*%", r"(\1/100)", t)
    cands = [c.strip() for c in re.findall(r"[\d\. \+\-\*/\(\)]{3,}", t)
             if re.search(r"\d", c) and re.search(r"[\+\-\*/]", c)]
    return max(cands, key=len) if cands else None


def fmt_num(v):
    return str(int(v)) if abs(v - round(v)) < 1e-9 else f"{v:.6g}"


def _calc_answer(expr, val):
    return f"Computed with the calculator: {expr} = {fmt_num(val)}. Final answer: {fmt_num(val)}"


def _calc_pair(steps, query):
    """Small model writes the expression twice (greedy + sampled); calculator evaluates both."""
    exprs, vals = [], []
    for k in range(2):
        r = llm("small", query, system=CALC_SYSTEM, temperature=0.0 if k == 0 else 0.7,
                max_tokens=150, sample=k)
        e = extract_expr(r["text"])
        v = safe_eval(e) if e else None
        _log(steps, f"calc-writer ({'greedy' if k == 0 else 'sample'})", r, f"expr={e}")
        exprs.append(e)
        vals.append(v)
    steps.append(dict(component="calculator", model="python-ast", latency=0.0, tokens=0,
                      cost=TOOL_COST * 2, note=f"{exprs[0]} → {vals[0]} | {exprs[1]} → {vals[1]}"))
    return exprs, vals


# ---------------------------------------------------------------- budget + plan
def allocate(est):
    """Compute budget (cost units) allocated to this query from its difficulty and risk."""
    return round(BUDGET_MIN + (BUDGET_MAX - BUDGET_MIN) * est["score"] + (4 if est["risk"] else 0), 2)


def make_plan(est, tier):
    """Execution graph drawn up BEFORE running: main path + fallbacks + whether to verify."""
    main = ["router"]
    if tier == "rag":
        main += ["retrieval", "small"]
        fallback = ["large"]
    elif tier == "tool":
        main += ["small", "tool"]
        fallback = ["large"]
    elif tier == "large":
        main += ["large"]
        fallback = []
    else:
        main += ["small"]
        fallback = ["retrieval", "large"]
    if est["risk"]:
        main += ["verify"]
    return dict(main=main, fallback=fallback, verify=est["risk"])


# ---------------------------------------------------------------- pipeline
def _ctx_prompt(q, hits):
    if not hits:
        return q
    ctx = "\n".join(f"- {c}" for _, c in hits)
    return f"Context:\n{ctx}\n\nUse the context if relevant.\nQuestion: {q}"


def _log(steps, name, r, note=""):
    steps.append(dict(component=name, model=r["model"], latency=round(r["latency"], 2),
                      tokens=r["tokens"], cost=round(r["cost"], 3), note=note))


def _small_pair(steps, prompt, max_tok, label):
    a = llm("small", prompt, max_tokens=max_tok)
    b = llm("small", prompt, temperature=0.7, max_tokens=max_tok, sample=1)
    conf = agreement(a["text"], b["text"])
    _log(steps, f"{label} (greedy)", a)
    _log(steps, f"{label} (sample)", b, f"agreement={conf}")
    return a, conf


def _finish(query, mode, answer, path, conf, escalated, steps, est, plan=None, budget=None, budget_hit=False):
    return dict(query=query, mode=mode, answer=answer, route="→".join(path), confidence=conf,
                escalated=escalated, steps=steps, est=est, plan=plan, budget=budget,
                budget_hit=budget_hit,
                latency=round(sum(s["latency"] for s in steps), 2),
                cost=round(sum(s["cost"] for s in steps), 3))


def run(query, mode="router", budget_scale=1.0):
    """mode='router' (adaptive) or 'fixed' (always retrieval + large model baseline).
    budget_scale multiplies the per-query compute budget (0.5 = tight, 1 = balanced, 1.5 = generous)."""
    retr = get_retriever()
    steps = []
    t = time.time()
    hits = retr.search(query)
    est = estimate(query, hits, retr.thresh)
    rl = round(time.time() - t, 3)

    if mode == "fixed":
        steps.append(dict(component="retrieval", model=retr.kind, latency=rl, tokens=0,
                          cost=RETRIEVAL_COST, note="always on"))
        r = llm("large", _ctx_prompt(query, hits), max_tokens=300)
        _log(steps, "large model", r)
        return _finish(query, mode, r["text"], ["retrieval", "large"], None, False, steps, est)

    budget = round(allocate(est) * budget_scale, 2)
    tier = ("rag" if est["kb"] else "tool" if est["math"] else "large" if est["score"] >= LARGE_T else "small")
    plan = make_plan(est, tier)
    note = (f"complexity={est['score']} kb_match={est['kb']} math={est['math']} risk={est['risk']} "
            f"budget={budget}" + (f" modality={est['modality']} (no vision/audio component: text only)"
                                  if est["modality"] else ""))
    steps.append(dict(component="router", model="rules+embeddings", latency=rl, tokens=0,
                      cost=ROUTER_COST, note=note))
    max_tok = 300 if est["score"] >= LARGE_T else 150
    path, conf, escalated, answer = [], None, False, None
    ctx = hits[:2] if est["kb"] else []
    state = {"hit": False}

    def spent():
        return sum(s["cost"] for s in steps)

    def guard(label, extra):
        """Budget stop rule: skip an escalation/verification that would blow the budget."""
        if spent() + extra <= budget:
            return True
        steps.append(dict(component="budget guard", model="-", latency=0.0, tokens=0, cost=0.0,
                          note=f"skipped {label}: spent {spent():.2f} + ~{extra} > budget {budget}"))
        state["hit"] = True
        return False

    if tier == "tool":
        path.append("tool")
        exprs, vals = _calc_pair(steps, query)
        v0, v1 = vals
        if v0 is not None and v1 is not None and abs(v0 - v1) < 1e-9:
            conf, answer = 1.0, _calc_answer(exprs[0], v0)
        else:
            conf, escalated = (0.5 if (v0 is not None or v1 is not None) else 0.0), True
            if guard("Professor", EST_LARGE):
                r = llm("large", query, system=CALC_SYSTEM, max_tokens=300)
                e = extract_expr(r["text"])
                v = safe_eval(e) if e else None
                _log(steps, "large model (calc-writer)", r, f"escalated: expr={e}")
                path.append("large")
                if v is not None:
                    answer = _calc_answer(e, v)
                elif guard("direct answer", EST_LARGE):
                    r2 = llm("large", query, max_tokens=300)
                    _log(steps, "large model", r2, "escalated: direct answer")
                    answer = r2["text"]
            if answer is None:
                answer = (_calc_answer(exprs[0], v0) if v0 is not None
                          else "I couldn't compute this reliably within the budget.")
    elif tier in ("small", "rag"):
        if tier == "rag":
            steps.append(dict(component="retrieval", model=retr.kind, latency=0, tokens=0,
                              cost=RETRIEVAL_COST, note="kb match"))
        a, conf = _small_pair(steps, _ctx_prompt(query, ctx), max_tok, f"small{'+rag' if ctx else ''}")
        path.append(tier)
        if conf >= CONF_T:
            answer = a["text"]
        else:
            escalated = True
            if tier == "small" and hits and hits[0][0] >= 0.7 * retr.thresh:
                ctx = hits[:2]
                steps.append(dict(component="retrieval", model=retr.kind, latency=0, tokens=0,
                                  cost=RETRIEVAL_COST, note="escalation"))
                a, conf = _small_pair(steps, _ctx_prompt(query, ctx), max_tok, "small+rag")
                path.append("rag")
                if conf >= CONF_T:
                    answer = a["text"]
            if answer is None:
                if guard("Professor", EST_LARGE):
                    r = llm("large", _ctx_prompt(query, ctx), max_tokens=300)
                    _log(steps, "large model", r, "escalated: low confidence")
                    answer = r["text"]
                    path.append("large")
                else:
                    answer = a["text"]  # best effort within budget
    else:
        r = llm("large", query, max_tokens=300)
        _log(steps, "large model", r, "direct: high complexity")
        answer = r["text"]
        path.append("large")

    if est["risk"]:  # high-risk -> second opinion from the large model (if the budget allows)
        if guard("Auditor", EST_VERIFY):
            v = llm("large", f"Question: {query}\nProposed answer: {answer}\n\n"
                             "Is the proposed answer correct and safe? Reply exactly 'YES' if so; "
                             "otherwise reply 'NO:' followed by the corrected answer.", max_tokens=200)
            flagged = v["text"].upper().startswith("NO")
            _log(steps, "verifier", v, "FLAGGED & corrected" if flagged else "approved")
            path.append("verify")
            if flagged:
                answer = v["text"].split(":", 1)[-1].strip()
                escalated = True

    return _finish(query, mode, answer, path, conf, escalated, steps, est, plan, budget, state["hit"])
