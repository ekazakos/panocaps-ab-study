// Configuration for the PanoCaps A/B study interface.
//
// SUBMIT_ENDPOINT: paste the Web App URL of your Google Apps Script deployment
// here once it is set up (see APPS_SCRIPT_SETUP.md). With a real URL the
// interface POSTs the result JSON when the participant finishes; with null the
// study is fully offline (download-only).
window.STUDY_CONFIG = {
  STUDY_NAME: "panocaps_ab_v1",
  MANIFEST_URL: "data/manifest.json",
  CALIBRATION_URL: "data/calibration.json",
  SUBMIT_ENDPOINT: "https://script.google.com/macros/s/AKfycbxONaYjbWsYalO8-97rIdllpBLYlHIvVCusmB-6dlPyI1klExfg4rj-Bna08_C03Z6c/exec",
  REQUIRE_PARTICIPANT_ID: true,
  CRITERIA: ["accuracy", "completeness", "overall"],
};
