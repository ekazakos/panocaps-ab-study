#!/usr/bin/env python3
"""Generate fake submissions and run analyse_results to confirm the pipeline.

Models a small population: PANORAMA wins 65% on accuracy vs sa2va_orig and 55% vs
sa2va_ft, with rater noise. Tests the end-to-end aggregation."""
import json
import random
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = json.load(open(ROOT / "data" / "manifest.json"))
ITEMS = MANIFEST["items"]

random.seed(42)
N_PARTICIPANTS = 8

# True per-criterion, per-opponent anchor preference probabilities (P(anchor | not tie))
# and tie probability.
TRUTH = {
    ("accuracy", "sa2va_orig"):    {"p_anchor_nontie": 0.78, "p_tie": 0.10},
    ("accuracy", "sa2va_ft"):      {"p_anchor_nontie": 0.55, "p_tie": 0.18},
    ("completeness", "sa2va_orig"):{"p_anchor_nontie": 0.85, "p_tie": 0.05},
    ("completeness", "sa2va_ft"):  {"p_anchor_nontie": 0.50, "p_tie": 0.20},
    ("overall", "sa2va_orig"):     {"p_anchor_nontie": 0.80, "p_tie": 0.08},
    ("overall", "sa2va_ft"):       {"p_anchor_nontie": 0.55, "p_tie": 0.15},
}


def gen_choice(criterion, opponent, anchor_on_left):
    t = TRUTH[(criterion, opponent)]
    # rater noise: shift p_anchor by ±0.1
    p = max(0.05, min(0.95, t["p_anchor_nontie"] + random.uniform(-0.05, 0.05)))
    p_tie = t["p_tie"]
    r = random.random()
    if r < p_tie: return "tie"
    r2 = random.random()
    anchor_wins = r2 < p
    if anchor_wins:
        return "left" if anchor_on_left else "right"
    return "right" if anchor_on_left else "left"


def main():
    out_dir = ROOT / "analysis" / "_synth_results"
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True)

    OPPONENTS = ["sa2va_orig", "sa2va_ft"]
    for p_idx in range(N_PARTICIPANTS):
        responses = []
        for ti, item in enumerate(ITEMS):
            opp = random.choice(OPPONENTS)
            anchor_on_left = random.random() < 0.5
            left_model = "panorama" if anchor_on_left else opp
            right_model = opp if anchor_on_left else "panorama"
            choices = {c: gen_choice(c, opp, anchor_on_left) for c in ["accuracy", "completeness", "overall"]}
            chosen_models = {}
            for c, ch in choices.items():
                chosen_models[c] = "tie" if ch == "tie" else (left_model if ch == "left" else right_model)
            responses.append({
                "trial_index": ti,
                "image_id": item["image_id"],
                "left_model": left_model,
                "right_model": right_model,
                "choices": choices,
                "chosen_models": chosen_models,
                "shown_at": "2026-05-05T12:00:00Z",
                "answered_at": "2026-05-05T12:00:05Z",
                "rt_ms": 5000,
            })
        sub = {
            "study_name": "panocaps_ab_v1",
            "version": 2,
            "manifest_version": MANIFEST["version"],
            "criteria": ["accuracy", "completeness", "overall"],
            "participant_id": f"synth_{p_idx:02d}",
            "started_at": "2026-05-05T12:00:00Z",
            "completed_at": "2026-05-05T13:00:00Z",
            "n_trials": len(ITEMS),
            "n_responses": len(responses),
            "responses": responses,
        }
        (out_dir / f"synth_{p_idx:02d}.json").write_text(json.dumps(sub))

    print(f"Wrote {N_PARTICIPANTS} synthetic submissions to {out_dir}")
    print("Running analyse_results.py:\n")
    subprocess.run([sys.executable, str(ROOT / "analysis" / "analyse_results.py"), str(out_dir)], check=True)


if __name__ == "__main__":
    main()
