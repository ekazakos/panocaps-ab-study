#!/usr/bin/env python3
"""Sample 100 test images, gather predictions from all 3 models, copy images, write manifest.json."""
import json
import random
import shutil
from pathlib import Path

SEED = 42
N_SAMPLES = 100

PRED_ROOT = Path("/scratch/project_465002896/PanoCaps_predictions")
IMG_ROOT = Path("/scratch/project_465002896/PanoCaps/images/test_val")
ANN_PATH = Path("/scratch/project_465002896/PanoCaps/annotations/test_caption.json")

OUT_ROOT = Path(__file__).resolve().parent
OUT_IMG_DIR = OUT_ROOT / "images"
OUT_MANIFEST = OUT_ROOT / "data" / "manifest.json"

MODELS = {
    "panorama": "Panorama-8B_finetuned",
    "sa2va_orig": "Sa2VA-8B_original",
    "sa2va_ft": "Sa2VA-8B_finetuned",
}


def main():
    random.seed(SEED)
    OUT_IMG_DIR.mkdir(parents=True, exist_ok=True)
    OUT_MANIFEST.parent.mkdir(parents=True, exist_ok=True)

    test_anns = json.load(open(ANN_PATH))
    image_ids = [im["id"] for im in test_anns["images"]]
    print(f"Test set images: {len(image_ids)}")

    # Filter to ids that have predictions in all 3 models AND a file on disk
    eligible = []
    for iid in image_ids:
        if not (IMG_ROOT / f"{iid}.jpg").exists():
            continue
        if not all((PRED_ROOT / m / f"{iid}.json").exists() for m in MODELS.values()):
            continue
        eligible.append(iid)
    print(f"Eligible (all preds + image present): {len(eligible)}")

    sample = random.sample(eligible, N_SAMPLES)
    sample.sort()  # deterministic order; UI will randomise per session

    items = []
    for iid in sample:
        captions = {}
        for key, mdir in MODELS.items():
            d = json.load(open(PRED_ROOT / mdir / f"{iid}.json"))
            captions[key] = (d.get("caption") or "").strip()
        # Copy image
        src = IMG_ROOT / f"{iid}.jpg"
        dst = OUT_IMG_DIR / f"{iid}.jpg"
        if not dst.exists():
            shutil.copy2(src, dst)
        items.append({
            "image_id": iid,
            "image_file": f"images/{iid}.jpg",
            "captions": captions,
        })

    manifest = {
        "version": 1,
        "seed": SEED,
        "n_samples": N_SAMPLES,
        "models": list(MODELS.keys()),
        "anchor_model": "panorama",
        "opponent_models": ["sa2va_orig", "sa2va_ft"],
        "items": items,
    }
    with open(OUT_MANIFEST, "w") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)
    print(f"Wrote {OUT_MANIFEST} with {len(items)} items")
    print(f"Copied images to {OUT_IMG_DIR}")


if __name__ == "__main__":
    main()
