(() => {
  const CFG = window.STUDY_CONFIG || {};
  const STORAGE_PREFIX = `panocaps_ab::${CFG.STUDY_NAME || "study"}::`;
  const CRITERIA = CFG.CRITERIA || ["accuracy", "completeness", "overall"];

  const $ = (sel) => document.querySelector(sel);
  const els = {
    welcome: $("#welcome"),
    calibration: $("#calibration"),
    trial: $("#trial"),
    done: $("#done"),
    participant: $("#participant"),
    startBtn: $("#start-btn"),
    resumeBtn: $("#resume-btn"),
    welcomeMeta: $("#welcome-meta"),
    progress: $("#progress"),
    progressLabel: $("#progress-label"),
    progressNow: $("#progress-now"),
    progressTotal: $("#progress-total"),
    progressFill: $("#progress-fill"),
    calTitle: $("#cal-title"),
    calImage: $("#cal-image"),
    calCapA: $("#cal-cap-a"),
    calCapB: $("#cal-cap-b"),
    calVAcc: $("#cal-v-acc"),
    calVCom: $("#cal-v-com"),
    calVOvr: $("#cal-v-ovr"),
    calTake: $("#cal-take"),
    calNextBtn: $("#cal-next-btn"),
    img: $("#trial-image"),
    capLeft: $("#caption-left"),
    capRight: $("#caption-right"),
    nextBtn: $("#next-btn"),
    doneSummary: $("#done-summary"),
    downloadBtn: $("#download-btn"),
    copyBtn: $("#copy-btn"),
    submitMeta: $("#submit-meta"),
    resetBtn: $("#reset-btn"),
  };

  let manifest = null;
  let calibration = null;
  let session = null;
  let trialShownAt = 0;
  let pendingVotes = {};
  let calibrationIndex = 0;

  // ---------- Utilities ----------
  function shuffleInPlace(arr, rng = Math.random) {
    for (let i = arr.length - 1; i > 0; i--) {
      const j = Math.floor(rng() * (i + 1));
      [arr[i], arr[j]] = [arr[j], arr[i]];
    }
    return arr;
  }
  function pid() { return (els.participant.value || "").trim(); }
  function storageKey(participantId) { return STORAGE_PREFIX + participantId.toLowerCase(); }
  function loadSession(participantId) {
    try {
      const raw = localStorage.getItem(storageKey(participantId));
      return raw ? JSON.parse(raw) : null;
    } catch { return null; }
  }
  function saveSession() {
    if (!session) return;
    try { localStorage.setItem(storageKey(session.participant_id), JSON.stringify(session)); }
    catch (e) { console.warn("Failed to persist session:", e); }
  }
  function nowIso() { return new Date().toISOString(); }

  // ---------- Schedule ----------
  function buildSchedule(items, anchor, opponents) {
    const trials = items.map((it, idx) => {
      const opp = opponents[Math.floor(Math.random() * opponents.length)];
      const anchorOnLeft = Math.random() < 0.5;
      return {
        item_index: idx,
        image_id: it.image_id,
        image_file: it.image_file,
        left_model: anchorOnLeft ? anchor : opp,
        right_model: anchorOnLeft ? opp : anchor,
        left_caption: it.captions[anchorOnLeft ? anchor : opp],
        right_caption: it.captions[anchorOnLeft ? opp : anchor],
      };
    });
    shuffleInPlace(trials);
    return trials;
  }

  // ---------- View switching ----------
  function show(view) {
    for (const el of [els.welcome, els.calibration, els.trial, els.done]) el.hidden = true;
    view.hidden = false;
  }

  function setProgress(label, now, total) {
    els.progress.hidden = false;
    els.progressLabel.textContent = label;
    els.progressNow.textContent = String(now);
    els.progressTotal.textContent = String(total);
    els.progressFill.style.width = `${total ? (now / total) * 100 : 0}%`;
  }

  // ---------- Calibration ----------
  function renderCalibration() {
    const ex = calibration.examples[calibrationIndex];
    setProgress("Calibration", calibrationIndex + 1, calibration.examples.length);
    els.calTitle.textContent = ex.title;
    els.calImage.src = ex.image_file;
    els.calImage.alt = `Calibration ${ex.image_id}`;
    els.calCapA.textContent = ex.caption_a;
    els.calCapB.textContent = ex.caption_b;
    els.calVAcc.textContent = ex.verdict.accuracy;
    els.calVCom.textContent = ex.verdict.completeness;
    els.calVOvr.textContent = ex.verdict.overall;
    els.calTake.textContent = ex.take_away;
    els.calNextBtn.textContent = (calibrationIndex < calibration.examples.length - 1) ? "Next" : "Start the study";
    show(els.calibration);
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  function advanceCalibration() {
    calibrationIndex += 1;
    if (calibrationIndex >= calibration.examples.length) {
      session.calibration_seen = true;
      saveSession();
      renderTrial();
    } else {
      session.calibration_index = calibrationIndex;
      saveSession();
      renderCalibration();
    }
  }

  // ---------- Trial ----------
  function renderProgressBar() {
    setProgress("Image", session.responses.length + 1, session.schedule.length);
  }

  function refreshNextBtn() {
    const ready = CRITERIA.every((c) => pendingVotes[c]);
    els.nextBtn.disabled = !ready;
  }

  function clearVotes() {
    pendingVotes = {};
    document.querySelectorAll(".vote.selected").forEach((b) => b.classList.remove("selected"));
    refreshNextBtn();
  }

  function selectVote(criterion, choice) {
    pendingVotes[criterion] = choice;
    document.querySelectorAll(`.vote[data-criterion="${criterion}"]`).forEach((b) => {
      b.classList.toggle("selected", b.dataset.choice === choice);
    });
    refreshNextBtn();
  }

  function renderTrial() {
    if (session.responses.length >= session.schedule.length) {
      finish();
      return;
    }
    const t = session.schedule[session.responses.length];
    els.img.src = t.image_file;
    els.img.alt = `Image ${t.image_id}`;
    els.capLeft.textContent = t.left_caption;
    els.capRight.textContent = t.right_caption;
    clearVotes();
    renderProgressBar();
    show(els.trial);
    trialShownAt = performance.now();
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  function commitTrial() {
    if (!CRITERIA.every((c) => pendingVotes[c])) return;
    const t = session.schedule[session.responses.length];
    const rt_ms = Math.max(0, Math.round(performance.now() - trialShownAt));
    const choices = { ...pendingVotes };
    const chosen_models = {};
    for (const c of CRITERIA) {
      const ch = choices[c];
      chosen_models[c] = ch === "left" ? t.left_model : ch === "right" ? t.right_model : "tie";
    }
    session.responses.push({
      trial_index: session.responses.length,
      image_id: t.image_id,
      left_model: t.left_model,
      right_model: t.right_model,
      choices,
      chosen_models,
      shown_at: new Date(Date.now() - rt_ms).toISOString(),
      answered_at: nowIso(),
      rt_ms,
    });
    saveSession();
    renderTrial();
  }

  // ---------- Finish + submit ----------
  function buildResultPayload() {
    return {
      study_name: CFG.STUDY_NAME || "study",
      version: 2,
      manifest_version: manifest.version,
      criteria: CRITERIA,
      participant_id: session.participant_id,
      started_at: session.started_at,
      completed_at: session.completed_at || nowIso(),
      n_trials: session.schedule.length,
      n_responses: session.responses.length,
      responses: session.responses,
    };
  }

  async function maybeSubmit(payload) {
    if (!CFG.SUBMIT_ENDPOINT) {
      els.submitMeta.textContent = "No remote endpoint configured — please send the downloaded JSON to the study organiser.";
      return;
    }
    els.submitMeta.textContent = "Submitting…";
    try {
      const resp = await fetch(CFG.SUBMIT_ENDPOINT, {
        method: "POST",
        headers: { "Content-Type": "text/plain;charset=utf-8" },
        body: JSON.stringify(payload),
        redirect: "follow",
      });
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      let body = {};
      try { body = await resp.json(); } catch {}
      if (body.ok === false) throw new Error(body.error || "server reported failure");
      session.submitted_at = nowIso();
      saveSession();
      els.submitMeta.textContent = "Responses submitted successfully. Thank you!";
    } catch (e) {
      els.submitMeta.textContent = `Could not submit automatically (${e.message}). Please download the JSON and send it to the study organiser.`;
    }
  }

  function finish() {
    session.completed_at = session.completed_at || nowIso();
    saveSession();
    const payload = buildResultPayload();
    els.doneSummary.textContent = `You judged ${payload.n_responses} pairs across ${CRITERIA.length} criteria. Your file contains the per-trial choices and timings.`;
    els.progress.hidden = true;
    show(els.done);
    if (!session.submitted_at) maybeSubmit(payload);
    else els.submitMeta.textContent = "Responses already submitted. Download below if you need a copy.";
  }

  function downloadJson() {
    const payload = buildResultPayload();
    const blob = new Blob([JSON.stringify(payload, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    const safeId = (session.participant_id || "anon").replace(/[^a-z0-9_-]+/gi, "_");
    a.href = url;
    a.download = `${CFG.STUDY_NAME || "study"}_${safeId}_${session.started_at.replace(/[:.]/g, "-")}.json`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  }

  async function copyJson() {
    const payload = buildResultPayload();
    try {
      await navigator.clipboard.writeText(JSON.stringify(payload, null, 2));
      els.copyBtn.textContent = "Copied!";
      setTimeout(() => (els.copyBtn.textContent = "Copy results to clipboard"), 1500);
    } catch (e) {
      alert("Could not access the clipboard. Please use the Download button instead.");
    }
  }

  // ---------- Session lifecycle ----------
  function startNewSession(participantId) {
    const schedule = buildSchedule(manifest.items, manifest.anchor_model, manifest.opponent_models);
    session = {
      participant_id: participantId,
      study_name: CFG.STUDY_NAME || "study",
      manifest_version: manifest.version,
      started_at: nowIso(),
      completed_at: null,
      submitted_at: null,
      calibration_seen: false,
      calibration_index: 0,
      schedule,
      responses: [],
    };
    calibrationIndex = 0;
    saveSession();
    renderCalibration();
  }

  function resumeSession(saved) {
    session = saved;
    if (session.responses.length >= session.schedule.length) {
      finish();
    } else if (!session.calibration_seen) {
      calibrationIndex = session.calibration_index || 0;
      renderCalibration();
    } else {
      renderTrial();
    }
  }

  function refreshWelcomeMeta() {
    const id = pid();
    if (!id) {
      els.resumeBtn.hidden = true;
      els.welcomeMeta.textContent = "";
      return;
    }
    const saved = loadSession(id);
    if (!saved) {
      els.resumeBtn.hidden = true;
      els.welcomeMeta.textContent = "";
      return;
    }
    if (saved.responses.length < saved.schedule.length) {
      els.resumeBtn.hidden = false;
      const stage = saved.calibration_seen ? "study" : "calibration";
      els.welcomeMeta.textContent = `Saved progress found (${stage}): ${saved.responses.length} / ${saved.schedule.length} pairs answered. Click Resume to continue.`;
    } else if (!saved.submitted_at) {
      els.resumeBtn.hidden = false;
      els.welcomeMeta.textContent = "Saved session is complete but not yet submitted. Click Resume to submit (or download).";
    } else {
      els.resumeBtn.hidden = false;
      els.welcomeMeta.textContent = "Saved session already submitted. Click Resume to download a copy, or Start to redo from scratch.";
    }
  }

  // ---------- Wiring ----------
  document.querySelectorAll(".vote").forEach((btn) => {
    btn.addEventListener("click", (e) => {
      e.preventDefault();
      selectVote(btn.dataset.criterion, btn.dataset.choice);
    });
  });

  els.nextBtn.addEventListener("click", (e) => { e.preventDefault(); commitTrial(); });
  els.calNextBtn.addEventListener("click", (e) => { e.preventDefault(); advanceCalibration(); });

  document.addEventListener("keydown", (e) => {
    if (e.target && (e.target.tagName === "INPUT" || e.target.tagName === "TEXTAREA")) return;
    if (!els.trial.hidden) {
      if (e.key === "Enter" && !els.nextBtn.disabled) { e.preventDefault(); commitTrial(); }
    } else if (!els.calibration.hidden) {
      if (e.key === "Enter") { e.preventDefault(); advanceCalibration(); }
    }
  });

  els.participant.addEventListener("input", refreshWelcomeMeta);

  els.startBtn.addEventListener("click", () => {
    const id = pid();
    if (CFG.REQUIRE_PARTICIPANT_ID && !id) {
      els.participant.focus();
      els.welcomeMeta.textContent = "Please enter a participant ID to begin.";
      return;
    }
    const participantId = id || `anon-${Math.random().toString(36).slice(2, 8)}`;
    const saved = loadSession(participantId);
    if (saved && (saved.responses.length > 0 || saved.calibration_index > 0) && saved.responses.length < saved.schedule.length) {
      const ok = confirm(`A saved session for "${participantId}" exists.\n\nOK to start over (saved progress will be lost), Cancel to resume.`);
      if (!ok) { resumeSession(saved); return; }
    }
    startNewSession(participantId);
  });

  els.resumeBtn.addEventListener("click", () => {
    const id = pid();
    if (!id) return;
    const saved = loadSession(id);
    if (!saved) { refreshWelcomeMeta(); return; }
    resumeSession(saved);
  });

  els.downloadBtn.addEventListener("click", downloadJson);
  els.copyBtn.addEventListener("click", copyJson);
  els.resetBtn.addEventListener("click", () => {
    if (!session) return;
    if (!confirm("Delete saved progress for this participant on this browser?")) return;
    localStorage.removeItem(storageKey(session.participant_id));
    location.reload();
  });

  // ---------- Bootstrap ----------
  Promise.all([
    fetch(CFG.MANIFEST_URL, { cache: "no-store" }).then((r) => {
      if (!r.ok) throw new Error(`manifest HTTP ${r.status}`);
      return r.json();
    }),
    fetch(CFG.CALIBRATION_URL, { cache: "no-store" }).then((r) => {
      if (!r.ok) throw new Error(`calibration HTTP ${r.status}`);
      return r.json();
    }),
  ]).then(([m, c]) => {
    manifest = m;
    calibration = c;
    // If the URL carries ?pid=..., pre-fill and lock the participant field so
    // each person has a personalised link they cannot accidentally edit.
    const urlPid = (new URLSearchParams(location.search).get("pid") || "").trim();
    if (urlPid) {
      els.participant.value = urlPid;
      els.participant.readOnly = true;
      els.participant.title = "Participant ID set from your personalised link.";
    }
    refreshWelcomeMeta();
  }).catch((e) => {
    els.welcomeMeta.textContent = `Error loading study data: ${e.message}`;
  });
})();
