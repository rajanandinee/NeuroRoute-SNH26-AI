"""Run every question through the FIXED pipeline and the NeuroRoute router, then compare.
Usage:  python benchmark.py        (results cached, safe to re-run)
Outputs: results.json, results.png
"""
import os, json, collections
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from neuroroute import run, final_num, BACKEND, MODELS

HERE = os.path.dirname(os.path.abspath(__file__))


def is_correct(answer, expected):
    for e in expected:
        if isinstance(e, (int, float)):
            if final_num(answer) == float(e):
                return True
        elif str(e).lower() in answer.lower():
            return True
    return False


def main():
    qs = json.load(open(os.path.join(HERE, "bench_questions.json"), encoding="utf-8"))
    rows = []
    for i, item in enumerate(qs, 1):
        for mode in ("fixed", "router"):
            r = run(item["q"], mode=mode)
            ok = is_correct(r["answer"], item["a"])
            rows.append(dict(cat=item["cat"], mode=mode, ok=ok, cost=r["cost"],
                             latency=r["latency"], route=r["route"],
                             conf=r["confidence"], escalated=r["escalated"], q=item["q"],
                             budget_hit=r.get("budget_hit", False)))
            print(f"[{i:02d}/{len(qs)}] {mode:6s} {'OK ' if ok else 'ERR'} "
                  f"cost={r['cost']:<7} lat={r['latency']:<5}s route={r['route']}")

    summary = {}
    for mode in ("fixed", "router"):
        rs = [r for r in rows if r["mode"] == mode]
        summary[mode] = dict(
            accuracy=round(100 * sum(r["ok"] for r in rs) / len(rs), 1),
            total_cost=round(sum(r["cost"] for r in rs), 2),
            avg_latency=round(sum(r["latency"] for r in rs) / len(rs), 2))
    f, r_ = summary["fixed"], summary["router"]
    summary["savings"] = dict(
        cost_pct=round(100 * (1 - r_["total_cost"] / f["total_cost"]), 1),
        latency_pct=round(100 * (1 - r_["avg_latency"] / f["avg_latency"]), 1))

    rr = [r for r in rows if r["mode"] == "router"]
    summary["routes"] = dict(collections.Counter(r["route"] for r in rr))
    summary["escalation_rate_pct"] = round(100 * sum(r["escalated"] for r in rr) / len(rr), 1)
    for name, sel in (("small_not_escalated", [r for r in rr if r["route"].startswith(("small", "rag", "tool")) and not r["escalated"]]),
                      ("escalated", [r for r in rr if r["escalated"]])):
        summary[f"accuracy_{name}"] = (round(100 * sum(r["ok"] for r in sel) / len(sel), 1)
                                       if sel else None)
    summary["budget_guard_hits"] = sum(1 for r in rr if r.get("budget_hit"))
    summary["by_category"] = {
        c: {m: round(100 * sum(r["ok"] for r in rows if r["cat"] == c and r["mode"] == m) /
                     max(1, sum(1 for r in rows if r["cat"] == c and r["mode"] == m)), 1)
            for m in ("fixed", "router")} for c in sorted({r["cat"] for r in rows})}
    summary["setup"] = dict(backend=BACKEND, models=MODELS[BACKEND], n_questions=len(qs))

    json.dump(dict(summary=summary, rows=rows), open(os.path.join(HERE, "results.json"), "w"), indent=2)
    print("\n" + json.dumps(summary, indent=2))

    fig, ax = plt.subplots(1, 4, figsize=(16, 3.8))
    for a, key, title in zip(ax[:3], ["accuracy", "total_cost", "avg_latency"],
                             ["Accuracy (%)", "Total cost (units)", "Avg latency (s)"]):
        vals = [summary["fixed"][key], summary["router"][key]]
        bars = a.bar(["Fixed\n(RAG+large)", "NeuroRoute"], vals, color=["#9aa0a6", "#1a73e8"])
        a.set_title(title)
        a.bar_label(bars)
    rc = summary["routes"]
    ax[3].barh(list(rc.keys()), list(rc.values()), color="#1a73e8")
    ax[3].set_title("Route distribution")
    plt.tight_layout()
    plt.savefig(os.path.join(HERE, "results.png"), dpi=140)
    print("Saved results.json and results.png")


if __name__ == "__main__":
    main()
