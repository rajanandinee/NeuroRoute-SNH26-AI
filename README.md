# NeuroRoute: self-optimizing AI inference (SNH-AI-02)

Instead of Input → Model → Output, NeuroRoute designs a computational pathway for every query:

```
Input → Complexity Estimator → Plan (graph) → Execution → Confidence Check → Escalation / Termination
```

## What it decides for each query
| Decision from the brief | How NeuroRoute handles it |
|---|---|
| Which model runs | Small model (Scout), large model (Professor) |
| Whether retrieval is needed | Knowledge-base match via embeddings (Librarian) |
| Whether a tool is invoked | Maths detected → small model writes an arithmetic expression, a safe calculator (AST-based, no `eval`) computes it (Abacus) |
| Whether another model verifies | Risky topics get a second opinion from the large model (Auditor) |
| How much compute budget | Budget allocated from difficulty and risk; escalations/verification that would exceed it are skipped (budget guard). Adjustable in the UI |
| When to stop reasoning | Two independent small-model answers agree → stop. Otherwise escalate: small → retrieval → large |
| Whether vision/audio is needed | Detected and reported by the router; this build has no vision/audio component, so it answers from text only |

The router draws up the plan (main path + fallbacks) **before** executing, then logs what actually ran, with latency, tokens and cost per step.

## Components
Router · Retrieval (MiniLM or bag-of-words fallback) · Small LLM · Large LLM · Calculator tool · Verifier.

**Confidence:** self-consistency (greedy + sampled answer, agreement score; for maths, whether both expressions evaluate to the same number).
**Baseline:** fixed pipeline = retrieval + large model on every query.
**Cost:** a proxy in units per 1K tokens (small = 1, large = 6, retrieval = 0.5, calculator = 0.05, router = 0.1), not a billed amount.

## Setup
```
pip install -r requirements.txt
set GROQ_API_KEY=your_key        (never commit it)
python benchmark.py              # fixed vs NeuroRoute -> results.json, results.png
streamlit run app.py             # live demo + report card
```
Or just double-click `run.bat`. Models default to `openai/gpt-oss-20b` (small) and `openai/gpt-oss-120b` (large); override with `SMALL_MODEL` / `LARGE_MODEL`. `python list_models.py` shows what your key can use. All model calls are cached in `cache.json`.

## Honest limitations
- Cost is a proxy; the benchmark is small (indicative, not statistically strong). Extend `bench_questions.json`.
- Self-consistency can be confidently wrong; the verifier only runs on risky queries.
- Risk, maths and modality detection are keyword/pattern based.
- No real vision/audio processing; the router only detects the need.
- Related work: RouteLLM, FrugalGPT (model cascades). NeuroRoute adds retrieval and tool decisions, budget control and per-step tracking in one pipeline.
