# Setting up automatic submissions to a Google Sheet

The interface can POST each participant's results to a Google Apps Script Web App, which appends a row to a Google Sheet you control. This is the recommended way to collect responses; the JSON download remains as a backup.

It is a one-time, ~10-minute setup. You do not need to write any code — just paste the script in this folder.

## 1. Create a destination Google Sheet

1. Visit <https://sheets.new>.
2. Rename it to something like "PanoCaps A/B responses".
3. Copy the sheet ID from the URL — the long string between `/d/` and `/edit`:
   ```
   https://docs.google.com/spreadsheets/d/AbCd1234…XYZ/edit
                                          ^^^^^^^^^^^^^^^^
   ```

## 2. Add the Apps Script

1. In the sheet, click **Extensions → Apps Script**. A new editor tab opens.
2. Delete the boilerplate `function myFunction() { … }`.
3. Open `apps_script/Code.gs` from this repo and paste its full contents into the editor.
4. Replace `PASTE_SHEET_ID_HERE` (top of the file) with the sheet ID you copied.
5. Click the **Save** icon (Ctrl/Cmd+S) and give the project a name.

## 3. Deploy as a Web App

1. Click **Deploy → New deployment**.
2. In the gear icon next to "Select type", choose **Web app**.
3. Fill in:
   - Description: anything (e.g. `panocaps-ab-v1`)
   - Execute as: **Me (your-email)**
   - Who has access: **Anyone**
4. Click **Deploy**. Apps Script will ask you to authorise — accept.
5. Copy the **Web app URL** that appears. It looks like:
   ```
   https://script.google.com/macros/s/AKfy……/exec
   ```

## 4. Plug the URL into the site

Open `js/config.js` and replace `null` with the URL, in quotes:

```js
SUBMIT_ENDPOINT: "https://script.google.com/macros/s/AKfy……/exec",
```

Commit + push. The site will now POST submissions automatically.

## 5. Test it end-to-end

- Open the site.
- Run through the calibration screens.
- Skip through a few trials (it's fine to leave the rest blank — you will reset the test session afterwards).
- To shortcut to the end during testing: open DevTools → Console and paste:
  ```js
  // Auto-fill the rest of the trials with random choices.
  const s = JSON.parse(localStorage.getItem(Object.keys(localStorage).find(k => k.startsWith("panocaps_ab"))));
  while (s.responses.length < s.schedule.length) {
    const t = s.schedule[s.responses.length];
    const opts = ["left","right","tie"];
    const pick = () => opts[Math.floor(Math.random()*3)];
    const choices = { accuracy: pick(), completeness: pick(), overall: pick() };
    s.responses.push({
      trial_index: s.responses.length, image_id: t.image_id,
      left_model: t.left_model, right_model: t.right_model,
      choices,
      chosen_models: Object.fromEntries(Object.entries(choices).map(([k,v]) =>
        [k, v === "left" ? t.left_model : v === "right" ? t.right_model : "tie"])),
      shown_at: new Date().toISOString(), answered_at: new Date().toISOString(), rt_ms: 1000
    });
  }
  localStorage.setItem(Object.keys(localStorage).find(k => k.startsWith("panocaps_ab")), JSON.stringify(s));
  location.reload();
  ```
- The done page should say *"Responses submitted successfully."*
- Check the sheet — there should be a new row with the participant ID and the response JSON.

## 6. After the study, run the analysis

Export the `submissions` sheet as CSV (**File → Download → CSV**) and run:

```bash
python3 analyse_results.py path/to/submissions.csv
```

This prints win-rate tables with cluster-bootstrap CIs and Fleiss' κ per criterion.

## Re-deploying after edits

If you change the script:

- **Deploy → Manage deployments → pencil icon → Version: New version → Deploy.**
  This is important: editing code without re-deploying does NOT update the live URL.

## Troubleshooting

- **"Could not submit automatically (HTTP 0)"** in the UI → the deployment is private. Re-deploy with **Who has access: Anyone**.
- **"server reported failure: missing participant_id or responses"** → submitter version mismatch. Make sure `js/app.js` is the latest from this repo.
- **Empty sheet** → check the script is referencing the right `SHEET_ID` and that you re-deployed after editing.
- **CORS errors in the browser console** → already worked around: the client posts as `Content-Type: text/plain` to skip the preflight. If you change `app.js` to send `application/json`, Apps Script will reject the preflight.
