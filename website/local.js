"use strict";
const el = id => document.getElementById(id);
let sequence = 0, records = [], page = 0;

function clear() {
  sequence++;
  records = [];
  page = 0;
  el("report").hidden = true;
  el("message").textContent = "";
  el("rows").replaceChildren();
  el("filter").value = "all";
  if (el("export").href) URL.revokeObjectURL(el("export").href);
  el("export").removeAttribute("href");
  el("score").disabled = false;
}

async function read(id) {
  const file = el(id).files[0];
  if (!file || file.size > 5*1024*1024) throw Error(id+": select a file up to 5 MiB.");
  const data = await file.arrayBuffer();
  const lines = new TextDecoder("utf-8",{fatal:true}).decode(data).split(/\r?\n/);
  if (lines.at(-1)==="") lines.pop();
  if (lines.length>10000 || (!lines.length && id==="key")) throw Error(id+": invalid row count.");
  const map = new Map();
  lines.forEach((line,i) => {
    const where = id+" line "+(i+1);
    let pair;
    try { pair = JSON.parse(line); } catch { throw Error(where+": invalid JSON."); }
    if (!Array.isArray(pair) || pair.length!==2 ||
        !pair.every(s=>typeof s==="string" && !/[\uD800-\uDFFF]/u.test(s)) || !pair[0].trim()) {
      throw Error(where+": expected [nonempty ID, answer] as two strings.");
    }
    if (map.has(pair[0])) throw Error(where+": duplicate ID.");
    map.set(pair[0],pair[1]);
  });
  const digest = new Uint8Array(await crypto.subtle.digest("SHA-256",data));
  return {map, hash:Array.from(digest,x=>x.toString(16).padStart(2,"0")).join("")};
}

function display() {
  const state = el("filter").value;
  const rows = records.filter(r=>state==="all" || r[3]===state);
  const start = page*25;
  el("rows").replaceChildren();
  for (const row of rows.slice(start,start+25)) {
    const tr = el("rows").insertRow();
    for (const value of row) {
      const cell = tr.insertCell().appendChild(document.createElement("div"));
      cell.textContent = value===undefined ? "—" : value==="" ? '""' : value;
    }
  }
  el("prev").disabled = !page;
  el("next").disabled = start+25>=rows.length;
  el("page").textContent = rows.length ? (start+1)+"–"+Math.min(start+25,rows.length)+" of "+rows.length : "No rows";
}

async function score() {
  clear();
  const current = sequence;
  el("score").disabled = true;
  try {
    const [key,answers] = await Promise.all([read("key"),read("responses")]);
    if (current!==sequence) return;
    for (const id of answers.map.keys()) {
      if (!key.map.has(id)) throw Error("Response ID absent from the reference file.");
    }
    records = Array.from(key.map,([id,ref])=>{
      const answer = answers.map.get(id);
      return [id,ref,answer,answer===undefined ? "missing" : answer===ref ? "correct" : "incorrect"];
    });
    const correct = records.filter(r=>r[3]==="correct").length;
    const graded = answers.map.size, selected = records.length;
    const result = {schema:"exact-match-v1", references_sha256:key.hash, responses_sha256:answers.hash,
      selected, graded, correct, incorrect:graded-correct, missing:selected-graded,
      graded_accuracy:graded ? correct/graded : null, full_accuracy:graded===selected ? correct/selected : null};
    el("summary").textContent = graded ? correct+" / "+graded+" graded answers correct" : "No graded answers";
    el("coverage").textContent = graded+" of "+selected+" graded · "+result.missing+" missing · "+
        (graded===selected ? "Full accuracy "+(result.full_accuracy*100).toFixed(2)+"%" : "Full accuracy unavailable");
    el("export").href = URL.createObjectURL(new Blob([JSON.stringify(result,null,2)+"\n"],{type:"application/json"}));
    display();
    el("report").hidden = false;
    el("message").textContent = "Replay complete. Input authenticity is unverified.";
  } catch (error) {
    if (current===sequence) el("message").textContent = "Replay stopped. "+error.message;
  } finally {
    if (current===sequence) el("score").disabled = false;
  }
}
for (const id of ["key","responses"]) el(id).onchange = clear;
el("score").onclick = score;
el("reset").onclick = () => { clear(); el("key").value = el("responses").value = ""; };
el("filter").onchange = () => { page=0; display(); };
el("prev").onclick = () => { page--; display(); };
el("next").onclick = () => { page++; display(); };
