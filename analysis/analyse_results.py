#!/usr/bin/env python3
"""Aggregate PanoCaps A/B study submissions.

Inputs:
    - A directory of per-participant JSON files (the download fallback), OR
    - A CSV exported from the Apps Script Google Sheet (column `response_json`).

Outputs:
    Per criterion, for each (anchor=PANORAMA, opponent=Sa2VA-orig/Sa2VA-ft) bucket:
      - n_trials, n_participants
      - win rate (ties = 0.5) for the anchor
      - 95% cluster bootstrap CI (resampling whole participants)
      - Fleiss' κ on {anchor_wins, opponent_wins, tie} for items where ≥2 participants
        rated the same (image, opponent, criterion) — and raw agreement %.
"""
import argparse
import csv
import json
import math
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

ANCHOR = "panorama"
OPPONENTS = ["sa2va_orig", "sa2va_ft"]
CRITERIA = ["accuracy", "completeness", "overall"]


# ---------- IO ----------
def load_submissions(path):
    if path.is_dir():
        subs = []
        for jp in sorted(path.glob("*.json")):
            try:
                subs.append(json.loads(jp.read_text()))
            except Exception as e:
                print(f"WARN: skipping {jp}: {e}", file=sys.stderr)
        return subs
    if path.is_file() and path.suffix.lower() == ".csv":
        subs = []
        with path.open(newline="") as f:
            for row in csv.DictReader(f):
                blob = row.get("response_json") or row.get("data") or ""
                if not blob:
                    continue
                try:
                    subs.append(json.loads(blob))
                except Exception as e:
                    print(f"WARN: bad JSON in row {row.get('participant_id')}: {e}", file=sys.stderr)
        return subs
    raise SystemExit(f"Unsupported input: {path}")


# ---------- Per-trial flattening ----------
def flatten(submissions):
    """Yield one record per (participant, trial, criterion)."""
    out = []
    for s in submissions:
        pid = s.get("participant_id") or "<unknown>"
        for r in s.get("responses", []):
            anchor_on_left = r["left_model"] == ANCHOR
            opponent = r["right_model"] if anchor_on_left else r["left_model"]
            if opponent == ANCHOR:
                continue
            choices = r.get("choices") or {}
            for c in CRITERIA:
                ch = choices.get(c)
                if ch not in {"left", "right", "tie"}:
                    continue
                if ch == "tie":
                    win = 0.5
                else:
                    anchor_chose = (ch == "left" and anchor_on_left) or (ch == "right" and not anchor_on_left)
                    win = 1.0 if anchor_chose else 0.0
                out.append({
                    "participant_id": pid,
                    "image_id": r["image_id"],
                    "criterion": c,
                    "opponent": opponent,
                    "win": win,
                    "outcome": "tie" if ch == "tie" else ("anchor" if win == 1.0 else "opponent"),
                })
    return out


# ---------- Win rate + cluster bootstrap ----------
def win_rate(trials):
    vals = [t["win"] for t in trials]
    return sum(vals) / len(vals) if vals else None


def cluster_bootstrap_ci(trials, n_iter=10000, alpha=0.05, seed=0):
    by_pid = defaultdict(list)
    for t in trials:
        by_pid[t["participant_id"]].append(t["win"])
    pids = list(by_pid)
    if len(pids) < 2:
        return None
    rng = random.Random(seed)
    samples = []
    for _ in range(n_iter):
        picked_sum = picked_n = 0
        for _ in pids:
            wins = by_pid[rng.choice(pids)]
            picked_sum += sum(wins)
            picked_n += len(wins)
        if picked_n:
            samples.append(picked_sum / picked_n)
    samples.sort()
    lo = samples[int(math.floor((alpha / 2) * len(samples)))]
    hi = samples[int(math.ceil((1 - alpha / 2) * len(samples))) - 1]
    return lo, hi


# ---------- Fleiss' κ ----------
def fleiss_kappa(item_counts):
    """Fleiss' κ on items with EQUAL n raters. Items with <2 raters are dropped;
    if rater counts vary, restrict to the modal n (and report how many were used).
    Returns (kappa, n_items_used, raters_per_item) or (None, ...)."""
    valid = [c for c in item_counts if sum(c.values()) >= 2]
    if not valid:
        return None, 0, 0
    ns = [sum(c.values()) for c in valid]
    n_common = Counter(ns).most_common(1)[0][0]
    items = [c for c, n in zip(valid, ns) if n == n_common]
    if not items:
        return None, 0, 0
    cats = sorted({k for c in items for k in c})
    N, n = len(items), n_common
    P_i = []
    marg = {k: 0 for k in cats}
    for c in items:
        s = sum(c.get(k, 0) ** 2 for k in cats)
        P_i.append((s - n) / (n * (n - 1)))
        for k in cats:
            marg[k] += c.get(k, 0)
    P_bar = sum(P_i) / N
    total = N * n
    P_e = sum((v / total) ** 2 for v in marg.values())
    if P_e >= 1.0:
        return None, N, n
    return (P_bar - P_e) / (1 - P_e), N, n


def raw_agreement(item_counts):
    """Mean per-item probability that two random raters agree."""
    valid = [c for c in item_counts if sum(c.values()) >= 2]
    if not valid:
        return None
    probs = []
    for c in valid:
        n = sum(c.values())
        s = sum(v * (v - 1) for v in c.values())
        probs.append(s / (n * (n - 1)))
    return sum(probs) / len(probs)


# ---------- Reporting ----------
def fmt_pct(x):
    return "—" if x is None else f"{100 * x:.1f}%"


def report(records, submissions):
    n_subs = len(submissions)
    pids = sorted({r["participant_id"] for r in records})

    print(f"Submissions: {n_subs}  |  unique participants: {len(pids)}")
    if len(pids) < n_subs:
        dupes = Counter(s["participant_id"] for s in submissions)
        for p, k in dupes.items():
            if k > 1:
                print(f"  WARNING: participant '{p}' submitted {k} times — using all rows. De-duplicate upstream if unintended.", file=sys.stderr)
    print()

    print(f"{'Criterion':<14}{'Opponent':<14}{'N trials':>9}{'N raters':>10}{'Win rate':>11}{'  95% CI':>16}{'  Fleiss κ':>14}{'  Raw agr.':>11}")
    print("-" * 100)
    for c in CRITERIA:
        for opp in OPPONENTS:
            bucket = [r for r in records if r["criterion"] == c and r["opponent"] == opp]
            if not bucket:
                print(f"{c:<14}{opp:<14}{'0':>9}{'0':>10}{'—':>11}{'—':>16}{'—':>14}{'—':>11}")
                continue
            wr = win_rate(bucket)
            ci = cluster_bootstrap_ci(bucket)
            ci_str = f"[{fmt_pct(ci[0])}, {fmt_pct(ci[1])}]" if ci else "—"
            n_pids = len({t["participant_id"] for t in bucket})
            counts_per_item = defaultdict(lambda: Counter())
            for t in bucket:
                counts_per_item[t["image_id"]][t["outcome"]] += 1
            kappa, ni, ri = fleiss_kappa(list(counts_per_item.values()))
            raw = raw_agreement(list(counts_per_item.values()))
            kstr = f"{kappa:.3f} (n={ni},r={ri})" if kappa is not None else "—"
            print(f"{c:<14}{opp:<14}{len(bucket):>9}{n_pids:>10}{fmt_pct(wr):>11}{ci_str:>16}{kstr:>14}{fmt_pct(raw):>11}")
    print()
    print("Notes: ties count as 0.5 wins. CI is a participant-clustered bootstrap (10,000 resamples).")
    print("Fleiss' κ is computed on items rated by ≥2 participants under the same opponent (n=items used, r=raters per item).")


# ---------- Entry point ----------
def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("source", type=Path, help="JSON dir or Apps-Script CSV")
    args = ap.parse_args()
    subs = load_submissions(args.source)
    if not subs:
        print("No submissions found.", file=sys.stderr)
        sys.exit(1)
    records = flatten(subs)
    report(records, subs)


if __name__ == "__main__":
    main()
