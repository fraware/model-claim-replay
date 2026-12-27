"use strict";
const el = id => document.getElementById(id);
const hash = "308cb0ab7bcf06c52c7fef3577fbeea1f92b1c1b9bd2db64008ff234f17d6a87";
const colors = ["#19544f","#234f86","#935016","#626873"];
const names = ["Both correct","First only","Second only","Both wrong"];
const label = n => n ? "Yes" : "No";
const pct = n => (100*n).toFixed(2)+"%";

function download(id, rows) {
  const link = el(id);
  if (link.href) URL.revokeObjectURL(link.href);
  const bytes = rows.map((v,i) => JSON.stringify([String(i),label(v)])+"\n");
  link.href = URL.createObjectURL(new Blob(bytes,{type:"application/x-ndjson"}));
}

function initialize(data) {
  const {answers, prompts, runs} = data;
  for (const run of runs) {
    run.picks = run.scores.map(([yes,no]) => {
      if (yes===no) throw Error("Tied score outside this archive");
      return Number(yes>no);
    });
    run.hits = run.picks.filter((v,i) => v===answers[i]).length;
    if (run.hits/answers.length!==run.published) throw Error("Published score mismatch");
    const tr = el("runs").insertRow();
    const link = document.createElement("a");
    link.textContent = run.size;
    link.href = "https://github.com/google/BIG-bench/blob/"+data.revision+
        "/bigbench/benchmark_tasks/causal_judgment/results/scores_BIG-G_"+run.size+"_T=0.json";
    tr.insertCell().append(link);
    for (const value of [run.picks.filter(Boolean).length, run.hits, pct(run.published), pct(run.hits/answers.length)]) {
      tr.insertCell().textContent = value;
    }
    for (const side of ["left","right"]) el(side).add(new Option("BIG-G "+run.size,run.size));
  }
  download("key",answers);
  const params = new URLSearchParams(location.search);
  const valid = value => runs.some(r=>r.size===value);
  el("left").value = valid(params.get("a")) ? params.get("a") : "422m";
  el("right").value = valid(params.get("b")) ? params.get("b") : "2b";

  function render() {
    const [a,b] = ["left","right"].map(side => runs.find(r=>r.size===el(side).value));
    const groups = answers.map((v,i) => 2*Number(a.picks[i]!==v)+Number(b.picks[i]!==v));
    const counts = colors.map((_,g) => groups.filter(v=>v===g).length);
    const diff = counts[1]+counts[2];
    el("headline").textContent = (a.hits===b.hits ? "Same score, " : "")+diff+" different answers";
    el("totals").textContent = [a,b].map(r => "BIG-G "+r.size+" scored "+r.hits+"/190 and chose Yes "+r.picks.filter(Boolean).length+" times.").join(" ");
    el("share").href = "?a="+a.size+"&b="+b.size;
    download("pred",a.picks);
    function inspect(i) {
      const match = prompts.findIndex((p,j)=>j!==i && p===prompts[i]);
      el("row").textContent = "Row "+i+" · Key "+label(answers[i])+(match<0 ? "" : " · Opposite key on identical row "+match);
      el("values").replaceChildren();
      for (const r of [a,b]) {
        const line = document.createElement("div");
        const [yes,no] = r.scores[i];
        line.textContent = r.size+" → "+label(r.picks[i])+" · log P(Yes) "+yes.toFixed(6)+" · log P(No) "+no.toFixed(6);
        el("values").append(line);
      }
      el("prompt").textContent = "Prompt SHA-256 "+prompts[i];
      for (const button of el("grid").children) button.setAttribute("aria-pressed",Number(button.textContent)===i);
    }
    function filter(g, index) {
      for (const [j,button] of Array.from(el("groups").children).entries()) button.setAttribute("aria-pressed",j===g);
      for (const [i,button] of Array.from(el("grid").children).entries()) button.hidden = g<4 && groups[i]!==g;
      inspect(index ?? (g===4 ? 0 : groups.indexOf(g)));
    }
    el("groups").replaceChildren();
    [...names,"All"].forEach((name,g) => {
      const button = document.createElement("button");
      button.textContent = name+" "+(counts[g] ?? answers.length);
      button.style.setProperty("--group",colors[g] || "#15191e");
      button.disabled = counts[g]===0;
      button.onclick = () => filter(g);
      el("groups").append(button);
    });
    el("grid").replaceChildren();
    groups.forEach((g,i) => {
      const button = document.createElement("button");
      button.textContent = i;
      button.setAttribute("aria-label","Row "+i+" · "+names[g]);
      button.style.setProperty("--group",colors[g]);
      button.onclick = () => inspect(i);
      el("grid").append(button);
    });
    for (const button of document.querySelectorAll("[data-jump]")) {
      button.onclick = () => { filter(4,Number(button.dataset.jump)); el("inspection").scrollIntoView({block:"center"}); };
    }
    filter(4);
  }
  el("left").onchange = el("right").onchange = render;
  render();
  el("comparison").hidden = false;
  el("status").textContent = "12 published scores matched. Select a model pair, then inspect any numbered row.";
}
async function start() {
  const response = await fetch("./causal.json");
  if (!response.ok) throw Error("Evidence unavailable");
  const raw = await response.arrayBuffer();
  const bytes = new Uint8Array(await crypto.subtle.digest("SHA-256",raw));
  if (Array.from(bytes,x=>x.toString(16).padStart(2,"0")).join("")!==hash) throw Error("File digest mismatch");
  initialize(JSON.parse(new TextDecoder().decode(raw)));
}
start().catch(e=>{ el("status").textContent = "Replay stopped. "+e.message; });
