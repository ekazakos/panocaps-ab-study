#!/usr/bin/env python3
"""Surface candidate calibration examples from test images NOT in the 100-sample manifest.

Heuristics — we want examples that *teach* a criterion clearly:
  (A) Big completeness gap: one caption ~3x longer with extra concrete nouns.
  (B) Likely-hallucination cases: caption mentions a noun that doesn't appear
      in the manifest's ground-truth label list (proxy: dataset-supplied 'labels').
  (C) Tradeoff cases: long caption with a likely hallucination vs short accurate one.

The script just *surfaces candidates*; the human picks the final 3.
"""
import json
import random
from pathlib import Path

PRED_ROOT = Path("/scratch/project_465002896/PanoCaps_predictions")
ANN_PATH = Path("/scratch/project_465002896/PanoCaps/annotations/test_caption.json")
MANIFEST = Path("/users/kazakose/human_study_interface/data/manifest.json")

MODELS = {
    "panorama": "Panorama-8B_finetuned",
    "sa2va_orig": "Sa2VA-8B_original",
    "sa2va_ft": "Sa2VA-8B_finetuned",
}


def load_caps(iid):
    return {k: json.load(open(PRED_ROOT / m / f"{iid}.json"))["caption"].strip() for k, m in MODELS.items()}


def main():
    test = json.load(open(ANN_PATH))
    used = {it["image_id"] for it in json.load(open(MANIFEST))["items"]}
    # Map id -> ground-truth labels (from caption annotation)
    labels = {ann["image_id"]: set(l.lower() for l in ann.get("labels", [])) for ann in test["annotations"]}

    candidates = [im["id"] for im in test["images"] if im["id"] not in used]
    random.seed(7)
    random.shuffle(candidates)

    # Bucket A: big length gap (Sa2VA-orig much shorter than panorama)
    big_gap = []
    for iid in candidates:
        caps = load_caps(iid)
        l_p, l_o, l_f = len(caps["panorama"]), len(caps["sa2va_orig"]), len(caps["sa2va_ft"])
        if l_p > 250 and l_o < 100 and l_f > 250:
            big_gap.append((iid, l_p, l_o, l_f, caps))
        if len(big_gap) >= 5:
            break

    # Bucket B: hallucination candidates — find tokens in panorama / sa2va_ft
    # that don't appear in any GT label and are concrete-ish nouns.
    HALLUC_HINTS = {"man", "woman", "child", "dog", "cat", "horse", "person",
                     "car", "truck", "bicycle", "motorcycle", "bird", "boat",
                     "umbrella", "hat", "glasses", "phone", "laptop"}
    halluc_candidates = []
    for iid in candidates[:300]:
        caps = load_caps(iid)
        gt = labels.get(iid, set())
        joined_gt = " ".join(gt)
        for model in ("panorama", "sa2va_ft"):
            tokens = set(w.lower().strip(".,!?;:'\"") for w in caps[model].split())
            suspicious = (tokens & HALLUC_HINTS) - set(joined_gt.split())
            # Only keep if the suspicious word also doesn't appear in any GT label string
            real_suspicious = {w for w in suspicious if not any(w in lab for lab in gt)}
            if real_suspicious:
                halluc_candidates.append((iid, model, real_suspicious, caps))
                break
        if len(halluc_candidates) >= 8:
            break

    out = {
        "big_gap": [
            {"image_id": iid, "len_panorama": lp, "len_sa2va_orig": lo, "len_sa2va_ft": lf, "captions": caps}
            for iid, lp, lo, lf, caps in big_gap
        ],
        "hallucination_candidates": [
            {"image_id": iid, "model": m, "suspicious_tokens": sorted(toks), "captions": caps}
            for iid, m, toks, caps in halluc_candidates
        ],
    }
    out_path = Path("/users/kazakose/human_study_interface/calibration_candidates.json")
    out_path.write_text(json.dumps(out, indent=2, ensure_ascii=False))
    print(f"Wrote {out_path}")
    print(f"  big_gap: {len(out['big_gap'])} candidates")
    print(f"  hallucination_candidates: {len(out['hallucination_candidates'])} candidates")


if __name__ == "__main__":
    main()
