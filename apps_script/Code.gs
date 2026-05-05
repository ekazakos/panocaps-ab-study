/**
 * PanoCaps A/B Study — submission receiver.
 *
 * Deployment:
 *   1. Create a new Google Sheet. Note its ID from the URL
 *      (https://docs.google.com/spreadsheets/d/<SHEET_ID>/edit).
 *   2. Extensions → Apps Script. Replace the default code with this file.
 *   3. Set SHEET_ID below.
 *   4. Deploy → New deployment → Type "Web app".
 *      Execute as: Me   |   Who has access: Anyone
 *      (Apps Script will prompt you to authorise the first time.)
 *   5. Copy the Web app URL and paste it as SUBMIT_ENDPOINT in js/config.js.
 *
 * Each submission appends ONE row to the "submissions" sheet, with the full
 * response JSON in the last column. Analysis happens offline in Python.
 */

const SHEET_ID = "1colq7LksRR5jfXMVcLs4kzD2z9oIcNJ1Eg76YgVrfEg";
const SHEET_NAME = "submissions";
const HEADERS = [
  "received_at",
  "study_name",
  "participant_id",
  "started_at",
  "completed_at",
  "n_responses",
  "response_json",
];

function ensureSheet_() {
  const ss = SpreadsheetApp.openById(SHEET_ID);
  let sh = ss.getSheetByName(SHEET_NAME);
  if (!sh) {
    sh = ss.insertSheet(SHEET_NAME);
    sh.appendRow(HEADERS);
    sh.setFrozenRows(1);
  }
  if (sh.getLastRow() === 0) {
    sh.appendRow(HEADERS);
    sh.setFrozenRows(1);
  }
  return sh;
}

function jsonResponse_(obj) {
  return ContentService
    .createTextOutput(JSON.stringify(obj))
    .setMimeType(ContentService.MimeType.JSON);
}

function doPost(e) {
  try {
    if (!e || !e.postData || !e.postData.contents) {
      return jsonResponse_({ ok: false, error: "no body" });
    }
    const data = JSON.parse(e.postData.contents);
    if (!data.participant_id || !Array.isArray(data.responses)) {
      return jsonResponse_({ ok: false, error: "missing participant_id or responses" });
    }
    const sh = ensureSheet_();
    sh.appendRow([
      new Date().toISOString(),
      data.study_name || "",
      data.participant_id,
      data.started_at || "",
      data.completed_at || "",
      data.n_responses || (data.responses ? data.responses.length : 0),
      JSON.stringify(data),
    ]);
    return jsonResponse_({ ok: true });
  } catch (err) {
    return jsonResponse_({ ok: false, error: String(err) });
  }
}

function doGet() {
  return ContentService
    .createTextOutput("PanoCaps A/B study endpoint is alive. Use POST to submit.")
    .setMimeType(ContentService.MimeType.TEXT);
}
