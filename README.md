# PanoCaps Caption A/B Study

A static, GitHub-Pages-friendly site for A/B-testing image captions. For each of 100 sampled test-set images, the participant rates two captions on three criteria — accuracy, completeness, and overall preference.

- **PANORAMA** is the anchor (always one of the two captions).
- The opponent is randomly drawn from `Sa2VA-8B_original` and `Sa2VA-8B_finetuned`.
- Left/right side and trial order are randomized per session.
- Model identities are hidden from the participant.
- Three calibration screens introduce the criteria before the real study begins.

The full study design is in [`study_design.docx`](study_design.docx).

## Layout

```
├── index.html
├── css/styles.css
├── js/{config.js, app.js}        # study UI (no JS dependencies)
├── data/
│   ├── manifest.json             # 100 study items × image + 3 captions
│   └── calibration.json          # 3 calibration examples (text + verdicts)
├── images/                       # 100 study images (~11 MB)
├── calibration_images/           # 3 calibration images (~110 KB)
├── apps_script/Code.gs           # Google Apps Script receiver (paste into editor)
├── analysis/
│   ├── analyse_results.py        # win-rate + bootstrap CI + Fleiss' κ
│   └── synth_smoke.py            # synthetic-data pipeline test
├── build_manifest.py             # rebuild manifest + copy images from /scratch
├── build_docx.py                 # rebuild study_design.docx
├── study_design.docx             # plan + calibration examples (for the team)
├── APPS_SCRIPT_SETUP.md          # one-time submission-endpoint setup guide
└── README.md
```

## Local preview

```bash
python3 -m http.server 8000
# open http://127.0.0.1:8000/
```

## Deploy to GitHub Pages

1. Push this folder to a GitHub repo's default branch.
2. **Settings → Pages → Source: Deploy from a branch → `main` / `/ (root)`**.
3. After a minute the site is at `https://<user>.github.io/<repo>/`.

## Participant IDs

The interface reads `?pid=...` from the URL and locks it into the participant field, so each person gets a personalised link with no typing and no typos:

```
https://ekazakos.github.io/panocaps-ab-study/?pid=P07
```

Recommended workflow:

1. Decide on opaque IDs (`P01`..`P15`).
2. Keep a private mapping from name/email → ID in a file you control (do **not** commit it). Example:
   ```
   alice  P01
   bob    P02
   ```
3. Send each participant their unique URL.

To generate the URLs in bulk:
```bash
seq -f "P%02g" 1 15 | awk '{print "https://ekazakos.github.io/panocaps-ab-study/?pid="$1}'
```

If someone visits the bare URL (no `?pid=`), they can still type an ID manually — handy for testing.

## Collect responses

Two options. The interface always offers a **Download JSON** button as a backup; the question is whether to also auto-POST.

- **Recommended — Apps Script + Google Sheet**: see [`APPS_SCRIPT_SETUP.md`](APPS_SCRIPT_SETUP.md). 10-minute setup; submissions land as one row per participant in a sheet you control.
- **Download-only**: leave `SUBMIT_ENDPOINT` as `null` in `js/config.js`. Each participant emails / uploads the JSON they download.

Local progress is persisted to `localStorage`, so participants can close the tab and resume on the same browser.

## Result file format

```json
{
  "study_name": "panocaps_ab_v1",
  "version": 2,
  "manifest_version": 1,
  "criteria": ["accuracy", "completeness", "overall"],
  "participant_id": "alice",
  "started_at": "2026-05-05T12:34:56.789Z",
  "completed_at": "2026-05-05T12:55:01.123Z",
  "n_trials": 100,
  "n_responses": 100,
  "responses": [
    {
      "trial_index": 0,
      "image_id": "ADE20K_pan__ADE_val_00000034",
      "left_model": "panorama",
      "right_model": "sa2va_orig",
      "choices":        { "accuracy": "left", "completeness": "left", "overall": "left" },
      "chosen_models":  { "accuracy": "panorama", "completeness": "panorama", "overall": "panorama" },
      "shown_at": "...", "answered_at": "...", "rt_ms": 4234
    }
  ]
}
```

`choices` values are `"left"`, `"right"`, or `"tie"`. `chosen_models` resolves the side so analysis can ignore left/right.

## Analyse responses

```bash
# From a directory of per-participant JSONs (download fallback):
python3 analysis/analyse_results.py path/to/jsons/

# Or from the Apps-Script-exported CSV:
python3 analysis/analyse_results.py path/to/submissions.csv
```

Output: per-criterion table with `n_trials`, `n_raters`, win rate (ties = 0.5), 95% cluster-bootstrap CI, Fleiss' κ, raw agreement %.

To smoke-test the pipeline before any real data is in:
```bash
python3 analysis/synth_smoke.py
```
This generates 8 fake submissions with a known PANORAMA-favouring distribution and runs the analyser end-to-end.

## Re-generating

`data/manifest.json` and the `images/` directory are committed, so deployers don't need access to the prediction store. To regenerate (e.g. change `N_SAMPLES` or seed):

```bash
python3 build_manifest.py
```

To regenerate the docx after editing `build_docx.py`:

```bash
pip install python-docx
python3 build_docx.py
```
