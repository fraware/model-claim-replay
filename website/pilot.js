"use strict";

const byId = id => document.getElementById(id);
let startTime;
let date;
let elapsed;
let interval;

function tick() {
  const seconds = Math.floor((performance.now() - startTime) / 1000);
  const two = n => String(n).padStart(2, "0");
  byId("clock").textContent = two(Math.floor(seconds / 60)) + ":" + two(seconds % 60);
  if (seconds >= 600 && !byId("notice").textContent) {
    byId("notice").textContent = "Ten minutes have passed. Please stop and report the last step reached.";
  }
  return seconds;
}

byId("start").onclick = () => {
  if (startTime !== undefined) return;
  date = new Date().toISOString().slice(0, 10);
  startTime = performance.now();
  byId("intro").hidden = true;
  byId("attempt").hidden = false;
  interval = setInterval(tick, 1000);
  document.querySelector("#attempt a").focus();
};
byId("start").disabled = false;

byId("stop").onclick = () => {
  if (startTime === undefined || elapsed !== undefined) return;
  clearInterval(interval);
  elapsed = tick();
  byId("stop").disabled = true;
  byId("notice").textContent = "Timer stopped. You can finish your notes above the review section.";
  byId("duration").textContent = "Elapsed time " + byId("clock").textContent;
  byId("review").hidden = false;
  byId("heading").focus();
};

byId("save").onclick = () => {
  if (elapsed === undefined) return;
  const stage = byId("stage").value;
  if (!stage) {
    byId("message").textContent = "Choose the last step reached, even if you stopped early.";
    byId("stage").focus();
    return;
  }
  // An explicit allowlist keeps unrelated page state and browser identifiers out.
  const notes = {};
  for (const id of ["comparison", "original", "edited", "barrier", "environment", "context", "use"]) {
    notes[id] = byId(id).value;
  }
  const report = {schema: "browser-pilot-v1", self_reported: true, date_utc: date,
    elapsed_seconds: elapsed, stage, notes};
  const link = document.createElement("a");
  link.href = URL.createObjectURL(new Blob([JSON.stringify(report, null, 2)], {type: "application/json"}));
  link.download = "replay-session.json";
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 30000);
  byId("message").textContent = "Download requested. No report was submitted.";
};
