"""VerifiableBench runner.

Runs the generated task set (tasks.py) against the SAME model -
Muse Spark Open - served by TWO providers (Baseten and Fireworks),
with an identical workload on both sides: same prompts, same
temperature (0.2), same token budget. Every reply is scored by the
tasks' deterministic programmatic checkers. No LLM judge anywhere.

Credentials: partner API keys are never read by this code. Requests
carry a dynamic-credential surrogate added by
``dynamic_credentials.add_surrogate_to_request`` (provider ids
``custom.baseten`` / ``custom.fireworks``); the Muse runtime swaps
the surrogate for the real key on egress to the registered host.

Outputs:
  results/receipt.json - full raw evidence (prompts, replies,
      latencies, token usage, checker verdicts, errors)
  results/tasks.json   - the generated task set with ground truths
  results/REPORT.md    - measured summary (generated from the receipt)

Usage: python3 run_bench.py [--max-tasks N] [--reps 2]
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
import dynamic_credentials  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
import tasks as taskmod  # noqa: E402

PROVIDERS = {
    "baseten": {
        "url": "https://inference.baseten.co/v1/chat/completions",
        "model": "meta-models/muse-spark-open-1026",
        "credential": "custom.baseten",
        "allowed_hosts": ["inference.baseten.co"],
    },
    "fireworks": {
        "url": "https://api.fireworks.ai/inference/v1/chat/completions",
        "model": "accounts/fireworks/models/muse-spark-open",
        "credential": "custom.fireworks",
        "allowed_hosts": ["api.fireworks.ai"],
    },
}

TEMPERATURE = 0.2
MAX_TOKENS = 1200
MAX_TOKENS_RETRY = 1500  # one bounded retry on an empty reply
TIMEOUT_S = 240

ROOT = Path(__file__).parent
RESULTS = ROOT / "results"


def call_provider(provider: str, prompt: str) -> dict:
    """One chat completion; returns a record dict (never raises)."""
    cfg = PROVIDERS[provider]
    rec: dict = {"provider": provider, "model": cfg["model"]}
    budgets = [MAX_TOKENS, MAX_TOKENS_RETRY]
    for attempt, budget in enumerate(budgets):
        payload = {
            "model": cfg["model"],
            "messages": [{"role": "user", "content": prompt}],
            "temperature": TEMPERATURE,
            "max_tokens": budget,
        }
        req = urllib.request.Request(
            cfg["url"], data=json.dumps(payload).encode("utf-8"),
            method="POST")
        req.add_header("Content-Type", "application/json")
        dynamic_credentials.add_surrogate_to_request(
            req, cfg["credential"], allowed_hosts=cfg["allowed_hosts"])
        started = time.monotonic()
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT_S) as resp:
                raw = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            rec.update(latency_s=round(time.monotonic() - started, 3),
                       error=f"HTTP {exc.code}: "
                             f"{exc.read().decode('utf-8', 'replace')[:300]}")
            return rec
        except Exception as exc:
            rec.update(latency_s=round(time.monotonic() - started, 3),
                       error=f"{type(exc).__name__}: {exc}")
            return rec
        latency = round(time.monotonic() - started, 3)
        usage = raw.get("usage") or {}
        try:
            text = raw["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError):
            text = None
        rec.update(latency_s=latency, request_id=raw.get("id"),
                   prompt_tokens=usage.get("prompt_tokens"),
                   completion_tokens=usage.get("completion_tokens"),
                   max_tokens_used=budget)
        if text:
            rec["reply"] = text
            if attempt > 0:
                rec["empty_first_attempt"] = True
            return rec
        # Empty reply: the model's reasoning consumed the budget
        # (observed on this model in prior work). One bounded retry.
    rec["error"] = "empty reply on both attempts"
    return rec


def summarize(calls: list[dict], task_list: list[dict]) -> dict:
    summary: dict = {"providers": {}, "families": {}}
    scored = [c for c in calls if "verdict" in c]
    for prov in PROVIDERS:
        pc = [c for c in calls if c["provider"] == prov]
        ps = [c for c in scored if c["provider"] == prov]
        passes = sum(1 for c in ps if c["verdict"]["passed"])
        lats = [c["latency_s"] for c in ps if c.get("latency_s") is not None]
        ctoks = [c["completion_tokens"] for c in ps
                 if c.get("completion_tokens") is not None]
        summary["providers"][prov] = {
            "calls": len(pc),
            "errors": len(pc) - len(ps),
            "scored": len(ps),
            "passes": passes,
            "pass_rate": round(passes / len(ps), 4) if ps else None,
            "mean_latency_s": round(statistics.mean(lats), 2) if lats else None,
            "mean_completion_tokens": round(statistics.mean(ctoks), 1)
                                      if ctoks else None,
            "total_tokens": sum((c.get("prompt_tokens") or 0) +
                                (c.get("completion_tokens") or 0) for c in ps),
        }
        # self-consistency: rep-vs-rep canonical agreement per task
        by_task: dict[str, list[dict]] = {}
        for c in ps:
            by_task.setdefault(c["task_id"], []).append(c)
        agree = total = 0
        for tid, reps in by_task.items():
            if len(reps) >= 2:
                total += 1
                if reps[0]["verdict"]["canonical"] == reps[1]["verdict"]["canonical"]:
                    agree += 1
        summary["providers"][prov]["self_consistency"] = (
            round(agree / total, 4) if total else None)
        summary["providers"][prov]["self_consistency_n"] = total
    # per-family pass rates
    fams = sorted({t["family"] for t in task_list})
    for fam in fams:
        summary["families"][fam] = {}
        for prov in PROVIDERS:
            fs = [c for c in scored if c["provider"] == prov
                  and c["family"] == fam]
            if fs:
                summary["families"][fam][prov] = round(
                    sum(1 for c in fs if c["verdict"]["passed"]) / len(fs), 4)
    # cross-provider agreement
    by_key: dict[tuple, dict] = {}
    for c in scored:
        by_key.setdefault((c["task_id"], c["rep"]), {})[c["provider"]] = c
    ans_agree = ans_total = verd_agree = verd_total = 0
    for pair in by_key.values():
        if len(pair) == 2:
            b, f = pair["baseten"], pair["fireworks"]
            ans_total += 1
            verd_total += 1
            if b["verdict"]["canonical"] == f["verdict"]["canonical"]:
                ans_agree += 1
            if b["verdict"]["passed"] == f["verdict"]["passed"]:
                verd_agree += 1
    summary["cross_provider"] = {
        "answer_agreement": round(ans_agree / ans_total, 4) if ans_total else None,
        "answer_agreement_n": ans_total,
        "verdict_agreement": round(verd_agree / verd_total, 4) if verd_total else None,
        "verdict_agreement_n": verd_total,
    }
    return summary


def write_report(receipt: dict) -> None:
    s = receipt["summary"]
    lines = [
        "# VerifiableBench — measured results",
        "",
        f"Run: {receipt['started_at']} → {receipt['finished_at']}  ",
        f"Tasks: {receipt['n_tasks']} generated tasks "
        f"({receipt['task_ids']}), seed {taskmod.SEED}, ground truth by "
        "construction. Model: Muse Spark Open on both providers. "
        f"Temperature {TEMPERATURE}, max_tokens {MAX_TOKENS} "
        f"(one retry at {MAX_TOKENS_RETRY} on an empty reply). "
        f"Repetitions per provider per task: {receipt['reps']}. "
        "Scoring: deterministic programmatic checkers only — no LLM judge.",
        "",
        "## Headline numbers",
        "",
        "| Metric | Baseten | Fireworks |",
        "|---|---|---|",
    ]
    pb, pf = s["providers"]["baseten"], s["providers"]["fireworks"]
    def fmt(v, suffix=""):
        return "n/a" if v is None else f"{v}{suffix}"
    lines += [
        f"| Calls made | {pb['calls']} | {pf['calls']} |",
        f"| Call errors | {pb['errors']} | {pf['errors']} |",
        f"| Pass rate (of scored calls) | {fmt(pb['pass_rate'])} | {fmt(pf['pass_rate'])} |",
        f"| Passes | {pb['passes']}/{pb['scored']} | {pf['passes']}/{pf['scored']} |",
        f"| Mean latency (s) | {fmt(pb['mean_latency_s'])} | {fmt(pf['mean_latency_s'])} |",
        f"| Mean completion tokens | {fmt(pb['mean_completion_tokens'])} | {fmt(pf['mean_completion_tokens'])} |",
        f"| Total tokens (scored calls) | {pb['total_tokens']} | {pf['total_tokens']} |",
        f"| Self-consistency (rep agreement, n={pb['self_consistency_n']}/{pf['self_consistency_n']}) | {fmt(pb['self_consistency'])} | {fmt(pf['self_consistency'])} |",
        "",
        "## Cross-provider agreement (same task, same rep)",
        "",
        f"- Identical extracted answer: {fmt(s['cross_provider']['answer_agreement'])} "
        f"(n={s['cross_provider']['answer_agreement_n']} task-rep pairs)",
        f"- Same pass/fail verdict: {fmt(s['cross_provider']['verdict_agreement'])} "
        f"(n={s['cross_provider']['verdict_agreement_n']} task-rep pairs)",
        "",
        "## Pass rate by task family",
        "",
        "| Family | Baseten | Fireworks |",
        "|---|---|---|",
    ]
    for fam, rates in s["families"].items():
        lines.append(f"| {fam} | {fmt(rates.get('baseten'))} | "
                     f"{fmt(rates.get('fireworks'))} |")
    fails = [c for c in receipt["calls"] if c.get("error")]
    lines += ["", "## Failures", ""]
    if fails:
        for c in fails:
            lines.append(f"- {c['task_id']} / {c['provider']} / rep {c['rep']}: "
                         f"{c['error']}")
    else:
        lines.append("- None. Every call returned and was scored.")
    lines += ["", "Full raw evidence (prompts, replies, latencies, token "
              "usage, checker verdicts): `receipt.json`. Task set with "
              "ground truths: `tasks.json`.", ""]
    (RESULTS / "REPORT.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-tasks", type=int, default=16)
    ap.add_argument("--reps", type=int, default=2)
    args = ap.parse_args()

    all_tasks = taskmod.generate_tasks()
    task_list = all_tasks[: args.max_tasks]
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "tasks.json").write_text(json.dumps(
        [{"id": t["id"], "family": t["family"], "prompt": t["prompt"],
          "ground_truth": t["ground_truth"]} for t in task_list],
        indent=2), encoding="utf-8")

    receipt: dict = {
        "started_at": datetime.now(timezone.utc).isoformat(),
        "n_tasks": len(task_list),
        "task_ids": [t["id"] for t in task_list],
        "reps": args.reps,
        "temperature": TEMPERATURE,
        "calls": [],
    }
    total = len(task_list) * len(PROVIDERS) * args.reps
    done = 0
    for t in task_list:
        for prov in PROVIDERS:
            for rep in range(1, args.reps + 1):
                done += 1
                print(f"[{done}/{total}] {t['id']} {prov} rep{rep} ...",
                      flush=True)
                rec = call_provider(prov, t["prompt"])
                rec.update(task_id=t["id"], family=t["family"], rep=rep)
                if "reply" in rec:
                    verdict = t["checker"](rec["reply"])
                    rec["verdict"] = {"passed": verdict["passed"],
                                      "detail": verdict["detail"],
                                      "canonical": verdict["canonical"][:500]}
                    print(f"    -> {'PASS' if verdict['passed'] else 'FAIL'} "
                          f"({rec.get('latency_s')}s) {verdict['detail'][:80]}",
                          flush=True)
                else:
                    print(f"    -> ERROR {rec.get('error')}", flush=True)
                receipt["calls"].append(rec)
                # persist incrementally: partial evidence survives a crash
                (RESULTS / "receipt.json").write_text(
                    json.dumps(receipt, indent=2), encoding="utf-8")
    receipt["finished_at"] = datetime.now(timezone.utc).isoformat()
    receipt["summary"] = summarize(receipt["calls"], task_list)
    (RESULTS / "receipt.json").write_text(
        json.dumps(receipt, indent=2), encoding="utf-8")
    write_report(receipt)
    print(json.dumps(receipt["summary"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
